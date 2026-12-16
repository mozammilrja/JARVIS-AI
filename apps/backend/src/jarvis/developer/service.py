"""Developer assistant services (DEV-001..014).

Security model (PERMISSION-MATRIX POL-02/06/07, SEC-003/004):
* Every path is confined to a registered, approved ``dev_workspaces`` root via PathGuard.
* Every process goes through SafeExecutor with *fixed argv templates* — the LLM never
  supplies an executable or free-form command line.
* Git runs with hooks and fsmonitor disabled (repo-controlled config cannot execute
  code on ``git status``) and without interactive prompts.
* Repository content is untrusted (it may contain prompt-injection text).
"""

from __future__ import annotations

import ast
import asyncio
import json
import os
import re
import sqlite3
import tomllib
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from jarvis.db.database import Database
from jarvis.errors import CapabilityUnsupported, NotFound, PolicyDenied, ValidationFailed
from jarvis.events.bus import EventBus
from jarvis.memory.retrieval import find_sensitive
from jarvis.security import safe_exec
from jarvis.security.path_guard import SENSITIVE_NAMES, PathGuard
from jarvis.util import new_id, now_iso

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".next", ".turbo"}
LANG_BY_EXT = {
    ".py": "Python", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript",
    ".rs": "Rust", ".go": "Go", ".java": "Java", ".kt": "Kotlin", ".c": "C", ".h": "C", ".cpp": "C++",
    ".cs": "C#", ".rb": "Ruby", ".php": "PHP", ".sh": "Shell", ".css": "CSS", ".html": "HTML", ".sql": "SQL",
    ".md": "Markdown",
}  # fmt: skip
MAX_SCAN_FILES = 20000
GIT_SAFE = ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", "-c", "color.ui=never"]
GIT_ENV = {"GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"}
BRANCH_RE = re.compile(r"^(?!-)(?!.*\.\.)[A-Za-z0-9._/-]{1,100}(?<!\.lock)$")
ADAPTERS = {
    "claude_code": ("Claude Code", "claude"),
    "codex_cli": ("Codex CLI", "codex"),
    "cursor": ("Cursor", "cursor"),
    "vscode": ("VS Code", "code"),
    "antigravity": ("Antigravity", "antigravity"),
    "antigravity_agy": ("Antigravity (agy)", "agy"),
    "git": ("Git", "git"),
    "docker": ("Docker", "docker"),
}
RUNNERS = ("pytest", "vitest", "cargo")
BUILDERS = ("npm_build", "cargo_build")


def _blocked_root(p: Path) -> bool:
    home = Path.home().resolve()
    return p in (Path("/"), home) or any(p == Path(x) or p.is_relative_to(x) for x in ("/etc", "/proc", "/sys", "/dev"))


class DeveloperService:
    def __init__(self, db: Database, bus: EventBus, path_guard: PathGuard) -> None:
        self.db = db
        self.bus = bus
        self.global_guard = path_guard

    # ------------------------------------------------------------ workspaces
    async def list_workspaces(self) -> list[dict[str, Any]]:
        rows = await self.db.fetchall("SELECT * FROM dev_workspaces ORDER BY name")
        return [r | {"is_approved": bool(r["is_approved"])} for r in rows]

    async def get_workspace(self, wid: str) -> dict[str, Any]:
        row = await self.db.fetchone("SELECT * FROM dev_workspaces WHERE id = ?", (wid,))
        if not row:
            raise NotFound("Workspace not found.", details={"workspace_id": wid})
        if not row["is_approved"]:
            raise PolicyDenied("Workspace is not approved.", details={"workspace_id": wid})
        return row

    async def register(self, root: str, name: str | None = None) -> dict[str, Any]:
        raw = Path(root)
        if not raw.is_absolute() or ".." in raw.parts:
            raise ValidationFailed("Workspace root must be an absolute path without '..'.")
        resolved = await asyncio.to_thread(lambda: raw.resolve(strict=True))
        if not resolved.is_dir() or _blocked_root(resolved) or any(p in SENSITIVE_NAMES for p in resolved.parts):
            raise PolicyDenied("This folder cannot be a developer workspace.", details={"root": str(resolved)})
        if await self.db.fetchone("SELECT id FROM dev_workspaces WHERE root_path = ?", (str(resolved),)):
            raise ValidationFailed("Workspace already registered.", details={"root": str(resolved)})
        scan = await asyncio.to_thread(self._languages, resolved)
        primary = scan.most_common(1)[0][0] if scan else None
        remote = await self._git_remote(resolved)
        wid = new_id()
        await self.db.execute(
            "INSERT INTO dev_workspaces(id, name, root_path, primary_language, git_remote_url, is_approved,"
            " last_scanned_at, created_at) VALUES (?,?,?,?,?,1,?,?)",
            (wid, name or resolved.name, str(resolved), primary, remote, now_iso(), now_iso()),
        )
        return await self.get_workspace(wid)

    async def remove(self, wid: str) -> None:
        await self.get_workspace(wid)
        await self.db.execute("DELETE FROM dev_workspaces WHERE id = ?", (wid,))

    async def guard_for(self, wid: str) -> tuple[Path, PathGuard]:
        ws = await self.get_workspace(wid)
        root = Path(ws["root_path"])
        return root, PathGuard([root])

    async def _git_remote(self, root: Path) -> str | None:
        if not (root / ".git").exists():
            return None
        try:
            res = await safe_exec.run([*GIT_SAFE, "remote", "get-url", "origin"], cwd=root, env=GIT_ENV, limit_s=5)
        except (CapabilityUnsupported, PolicyDenied):
            return None
        url = res.stdout.strip()
        # Strip embedded credentials (https://user:token@host/...) before storing.
        return re.sub(r"//[^/@]+@", "//", url) or None

    # ------------------------------------------------------------ repository scan
    @staticmethod
    def _walk(root: Path) -> list[Path]:
        files: list[Path] = []
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and d not in SENSITIVE_NAMES)
            for f in sorted(filenames):
                if f not in SENSITIVE_NAMES:
                    files.append(Path(dirpath) / f)
                    if len(files) >= MAX_SCAN_FILES:
                        return files
        return files

    def _languages(self, root: Path) -> Counter[str]:
        c: Counter[str] = Counter()
        for p in self._walk(root):
            lang = LANG_BY_EXT.get(p.suffix.lower())
            if lang and lang != "Markdown":
                try:
                    c[lang] += p.stat().st_size
                except OSError:
                    continue
        return c

    @staticmethod
    def _symbols(path: Path, text: str) -> list[str]:
        if path.suffix == ".py":
            try:
                tree = ast.parse(text)
            except SyntaxError:
                return []
            return [
                f"{'class' if isinstance(n, ast.ClassDef) else 'def'} {n.name}"
                for n in tree.body
                if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
            ]
        if path.suffix in (".ts", ".tsx", ".js", ".jsx"):
            return re.findall(r"^export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|interface|type)\s+(\w+)",
                              text, re.M)  # fmt: skip
        if path.suffix == ".rs":
            return re.findall(r"^\s*pub\s+(?:async\s+)?(?:fn|struct|enum|trait)\s+(\w+)", text, re.M)
        return []

    def _scan(self, root: Path) -> dict[str, Any]:
        files = self._walk(root)
        langs: Counter[str] = Counter()
        symbols: dict[str, list[str]] = {}
        tree: list[str] = []
        for p in files:
            rel = str(p.relative_to(root))
            if len(tree) < 400:
                tree.append(rel)
            lang = LANG_BY_EXT.get(p.suffix.lower())
            if not lang:
                continue
            try:
                size = p.stat().st_size
            except OSError:
                continue
            langs[lang] += size
            if lang != "Markdown" and size < 300_000 and len(symbols) < 300:
                syms = self._symbols(p, p.read_text(encoding="utf-8", errors="replace"))
                if syms:
                    symbols[rel] = syms[:40]
        total = sum(langs.values()) or 1
        return {
            "file_count": len(files),
            "truncated": len(files) >= MAX_SCAN_FILES,
            "languages": [{"language": k, "bytes": v, "percent": round(100 * v / total, 1)} for k, v in
                          langs.most_common()],
            "tree_sample": tree,
            "symbols": symbols,
            "dependencies": self._dependencies(root),
        }  # fmt: skip

    async def scan(self, wid: str) -> dict[str, Any]:
        root, _ = await self.guard_for(wid)
        result = await asyncio.to_thread(self._scan, root)
        langs = result["languages"]
        await self.db.execute(
            "UPDATE dev_workspaces SET last_scanned_at = ?, primary_language = ? WHERE id = ?",
            (now_iso(), next((x["language"] for x in langs if x["language"] != "Markdown"), None), wid),
        )
        return result

    @staticmethod
    def _dependencies(root: Path) -> list[dict[str, Any]]:
        deps: list[dict[str, Any]] = []
        pkg = root / "package.json"
        if pkg.is_file():
            try:
                data = json.loads(pkg.read_text())
                for section in ("dependencies", "devDependencies"):
                    for name, ver in (data.get(section) or {}).items():
                        deps.append(
                            {"ecosystem": "npm", "name": name, "spec": str(ver), "dev": section != "dependencies"}
                        )
            except (json.JSONDecodeError, OSError):
                pass
        for pyp in (root / "pyproject.toml", *root.glob("apps/*/pyproject.toml")):
            if pyp.is_file():
                try:
                    proj = tomllib.loads(pyp.read_text()).get("project", {})
                except (tomllib.TOMLDecodeError, OSError):
                    continue
                for spec in proj.get("dependencies", []):
                    name = re.split(r"[<>=!~\[;\s]", spec, maxsplit=1)[0]
                    deps.append({"ecosystem": "PyPI", "name": name, "spec": spec, "dev": False})
        req = root / "requirements.txt"
        if req.is_file():
            for line in req.read_text(errors="replace").splitlines():
                line = line.split("#")[0].strip()
                if line and not line.startswith("-"):
                    deps.append({"ecosystem": "PyPI", "name": re.split(r"[<>=!~\[;\s]", line, maxsplit=1)[0],
                                 "spec": line, "dev": False})  # fmt: skip
        cargo = root / "Cargo.toml"
        for ct in (cargo, *root.glob("apps/*/src-tauri/Cargo.toml")):
            if ct.is_file():
                try:
                    data = tomllib.loads(ct.read_text())
                except (tomllib.TOMLDecodeError, OSError):
                    continue
                for name, v in (data.get("dependencies") or {}).items():
                    ver = v if isinstance(v, str) else v.get("version", "*")
                    deps.append({"ecosystem": "crates.io", "name": name, "spec": ver, "dev": False})
        return deps

    async def check_vulnerabilities(self, wid: str) -> dict[str, Any]:
        """Online OSV.dev lookup for pinned versions. Sends only package names + versions (user-triggered)."""
        root, _ = await self.guard_for(wid)
        deps = await asyncio.to_thread(self._dependencies, root)
        queries = []
        for d in deps:
            m = re.search(r"(\d+\.\d+(?:\.\d+)?)", d["spec"])
            if m:
                queries.append({"package": {"name": d["name"], "ecosystem": d["ecosystem"]}, "version": m.group(1)})
        if not queries:
            return {"checked": 0, "vulnerable": []}
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post("https://api.osv.dev/v1/querybatch", json={"queries": queries[:500]})
            r.raise_for_status()
        vulnerable = []
        for q, res in zip(queries, r.json().get("results", []), strict=False):
            ids = [v["id"] for v in res.get("vulns", [])]
            if ids:
                vulnerable.append({"name": q["package"]["name"], "version": q["version"], "advisories": ids[:10]})
        return {"checked": len(queries), "vulnerable": vulnerable}

    # ------------------------------------------------------------ file access
    async def read_file(self, wid: str, rel_path: str, max_bytes: int = 200_000) -> dict[str, Any]:
        root, guard = await self.guard_for(wid)
        path = guard.resolve(str(root / rel_path))
        if not path.is_file():
            raise NotFound("File not found.", details={"path": rel_path})
        data = await asyncio.to_thread(lambda: path.read_bytes()[: max_bytes + 1])
        return {
            "path": str(path.relative_to(root)),
            "content": data[:max_bytes].decode("utf-8", errors="replace"),
            "truncated": len(data) > max_bytes,
        }

    async def write_patch(
        self, wid: str, rel_path: str, new_content: str, expected_sha256: str | None
    ) -> dict[str, Any]:
        """Write one file inside the workspace (POL-06). Returns a unified diff for the UI preview."""
        import difflib
        import hashlib

        root, guard = await self.guard_for(wid)
        path = guard.resolve(str(root / rel_path))
        old = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        if expected_sha256 and hashlib.sha256(old.encode()).hexdigest() != expected_sha256:
            raise ValidationFailed("File changed since it was read; re-read before patching.")
        diff = "".join(
            difflib.unified_diff(old.splitlines(True), new_content.splitlines(True), f"a/{rel_path}", f"b/{rel_path}")
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(path.write_text, new_content, "utf-8")
        return {"path": rel_path, "diff": diff[:100_000], "bytes": len(new_content.encode())}

    # ------------------------------------------------------------ git
    async def git(self, wid: str, *args: str, limit_s: float = 20) -> safe_exec.ExecResult:
        root, _ = await self.guard_for(wid)
        if not (root / ".git").exists():
            raise CapabilityUnsupported("Workspace is not a git repository.")
        return await safe_exec.run([*GIT_SAFE, *args], cwd=root, env=GIT_ENV, limit_s=limit_s)

    async def git_read(self, wid: str, what: str, ref: str | None = None) -> dict[str, Any]:
        if ref is not None and not BRANCH_RE.match(ref):
            raise ValidationFailed("Invalid ref.")
        argv = {
            "status": ["status", "--porcelain=v1", "--branch"],
            "diff": ["diff", "--stat", "--patch", "--no-ext-diff", *([ref] if ref else [])],
            "diff_staged": ["diff", "--cached", "--patch", "--no-ext-diff"],
            "log": ["log", "--oneline", "--decorate", "-n", "30", *([ref] if ref else [])],
            "branches": ["branch", "--list", "--all", "--no-color"],
        }.get(what)
        if argv is None:
            raise ValidationFailed("Unknown git read operation.", details={"what": what})
        res = await self.git(wid, *argv)
        return {
            "operation": what,
            "output": res.stdout[:200_000],
            "truncated": res.truncated,
            "ok": res.returncode == 0,
        }

    async def git_branch(self, wid: str, name: str, create: bool) -> dict[str, Any]:
        if not BRANCH_RE.match(name):
            raise ValidationFailed("Invalid branch name.")
        res = await self.git(wid, "switch", *(["-c", name] if create else [name]))
        if res.returncode != 0:
            raise ValidationFailed("git switch failed.", details={"stderr": res.stderr[-2000:]})
        return {"branch": name, "created": create}

    async def git_commit(self, wid: str, message: str, paths: list[str], push: bool) -> dict[str, Any]:
        root, guard = await self.guard_for(wid)
        rels = [str(guard.resolve(str(root / p)).relative_to(root)) for p in paths] if paths else []
        if rels:
            add = await self.git(wid, "add", "--", *rels)
        else:
            add = await self.git(wid, "add", "--update")
        if add.returncode != 0:
            raise ValidationFailed("git add failed.", details={"stderr": add.stderr[-2000:]})
        res = await self.git(wid, "commit", "--no-verify", "-m", message)
        if res.returncode != 0:
            raise ValidationFailed("git commit failed.", details={"stderr": (res.stderr or res.stdout)[-2000:]})
        out = {"committed": True, "output": res.stdout[-4000:]}
        if push:
            p = await self.git(wid, "push", limit_s=120)
            out["pushed"] = p.returncode == 0
            out["push_output"] = (p.stderr or p.stdout)[-4000:]
        return out

    # ------------------------------------------------------------ tests & builds
    @staticmethod
    def detect_runners(root: Path) -> list[str]:
        found = []
        if (root / "pyproject.toml").is_file() or (root / "pytest.ini").is_file() or (root / "tests").is_dir():
            found.append("pytest")
        pkg = root / "package.json"
        if pkg.is_file() and "vitest" in pkg.read_text(errors="replace"):
            found.append("vitest")
        if (root / "Cargo.toml").is_file():
            found.append("cargo")
        return found

    async def run_template(self, wid: str, template: str, limit_s: float = 300) -> dict[str, Any]:
        root, _ = await self.guard_for(wid)
        venv_py = root / ".venv" / "bin" / "python"
        venv_env = {"PATH": f"{venv_py.parent}{os.pathsep}{os.environ.get('PATH', '')}"} if venv_py.exists() else {}
        templates: dict[str, tuple[list[str], frozenset[str], dict[str, str]]] = {
            "pytest": (["python3", "-m", "pytest", "-q", "--color=no", "-p", "no:cacheprovider"],
                       frozenset({"python3"}), venv_env),
            "vitest": (["npx", "--no-install", "vitest", "run", "--reporter=default"], frozenset({"npx"}), {"CI": "1"}),
            "cargo": (["cargo", "test", "--color", "never"], frozenset({"cargo"}), {}),
            "npm_build": (["npm", "run", "build", "--if-present"], frozenset({"npm"}), {"CI": "1"}),
            "cargo_build": (["cargo", "build", "--color", "never"], frozenset({"cargo"}), {}),
            "ruff": (["ruff", "check", "--output-format", "concise", "."], frozenset({"ruff"}), {}),
            "eslint": (["npx", "--no-install", "eslint", "."], frozenset({"npx"}), {}),
        }  # fmt: skip
        if template not in templates:
            raise ValidationFailed("Unknown command template.", details={"template": template})
        argv, allowed, env = templates[template]
        if template == "pytest" and venv_py.exists():
            argv = ["python", *argv[1:]]
            allowed = frozenset({"python"})
        self.bus.publish("developer.run.started", {"workspace_id": wid, "template": template})
        res = await safe_exec.run(argv, cwd=root, env=env, limit_s=limit_s, allowed=allowed, output_cap=2_000_000)
        output = res.stdout + ("\n" + res.stderr if res.stderr else "")
        summary = parse_test_summary(template, output)
        result = {
            "template": template,
            "exit_code": res.returncode,
            "ok": res.returncode == 0,
            "duration_ms": res.duration_ms,
            "summary": summary,
            "errors": extract_errors(output),
            "output_tail": output[-20_000:],
        }
        self.bus.publish("developer.run.finished", {"workspace_id": wid} | {k: result[k] for k in ("template", "ok")})
        return result

    # ------------------------------------------------------------ security scan
    def _secret_scan(self, root: Path) -> list[dict[str, Any]]:
        findings = []
        for p in self._walk(root):
            if p.suffix.lower() in (".png", ".jpg", ".gif", ".pdf", ".zip", ".lock", ".woff", ".woff2", ".ico"):
                continue
            try:
                if p.stat().st_size > 1_000_000:
                    continue
                lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            for i, line in enumerate(lines, 1):
                kinds = find_sensitive(line)
                if kinds:
                    findings.append({"path": str(p.relative_to(root)), "line": i, "kinds": kinds})
                    if len(findings) >= 500:
                        return findings
        return findings

    async def secret_scan(self, wid: str) -> dict[str, Any]:
        root, _ = await self.guard_for(wid)
        findings = await asyncio.to_thread(self._secret_scan, root)
        return {"findings": findings, "count": len(findings)}

    # ------------------------------------------------------------ sqlite explorer
    async def sqlite_explore(self, wid: str, rel_path: str, query: str | None) -> dict[str, Any]:
        root, guard = await self.guard_for(wid)
        path = guard.resolve(str(root / rel_path))

        def run() -> dict[str, Any]:
            con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            try:
                con.execute("PRAGMA query_only = ON")
                tables = con.execute(
                    "SELECT name, type, sql FROM sqlite_master WHERE type IN ('table','view') ORDER BY name"
                ).fetchall()
                out: dict[str, Any] = {"objects": [{"name": t[0], "type": t[1], "sql": t[2]} for t in tables]}
                if query:
                    q = query.strip().rstrip(";")
                    if not re.match(r"(?is)^(select|with|pragma\s+table_info)\b", q) or ";" in q:
                        raise PolicyDenied("Only a single read-only SELECT is allowed.")
                    cur = con.execute(q)
                    cols = [d[0] for d in cur.description or []]
                    out["columns"] = cols
                    out["rows"] = [list(r) for r in cur.fetchmany(200)]
                return out
            finally:
                con.close()

        try:
            return await asyncio.to_thread(run)
        except sqlite3.Error as exc:
            raise ValidationFailed(f"SQLite error: {exc}") from exc

    # ------------------------------------------------------------ local http tester
    async def http_test(
        self, method: str, url: str, headers: dict[str, str], body: str | None, transport: Any = None
    ) -> dict[str, Any]:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or parts.hostname not in ("127.0.0.1", "localhost", "::1"):
            raise PolicyDenied("Only localhost URLs may be tested (DEV-008).", details={"url": url})
        import time

        started = time.monotonic()
        async with httpx.AsyncClient(timeout=15, follow_redirects=False, transport=transport) as client:
            r = await client.request(method, url, headers=headers, content=body.encode() if body else None)
        elapsed_ms = int((time.monotonic() - started) * 1000)
        return {
            "status": r.status_code,
            "headers": dict(r.headers),
            "body": r.text[:100_000],
            "elapsed_ms": elapsed_ms,
        }

    # ------------------------------------------------------------ docker
    async def docker(self, *args: str, limit_s: float = 20) -> safe_exec.ExecResult:
        return await safe_exec.run(["docker", *args], limit_s=limit_s)

    async def docker_containers(self) -> list[dict[str, Any]]:
        res = await self.docker("ps", "--all", "--no-trunc", "--format", "{{json .}}")
        if res.returncode != 0:
            raise CapabilityUnsupported("Docker is not reachable.", details={"stderr": res.stderr[-500:]})
        return [json.loads(line) for line in res.stdout.splitlines() if line.strip()]

    async def docker_logs(self, container: str, tail: int = 200) -> dict[str, Any]:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", container):
            raise ValidationFailed("Invalid container reference.")
        res = await self.docker("logs", "--tail", str(tail), "--", container)
        return {"container": container, "logs": (res.stdout + res.stderr)[-100_000:], "ok": res.returncode == 0}

    async def docker_action(self, container: str, action: str) -> dict[str, Any]:
        if action not in ("start", "stop", "restart"):
            raise ValidationFailed("Invalid docker action.")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", container):
            raise ValidationFailed("Invalid container reference.")
        res = await self.docker(action, "--", container, limit_s=60)
        return {"container": container, "action": action, "ok": res.returncode == 0, "output": res.stderr[-1000:]}

    async def docker_prune(self) -> dict[str, Any]:
        res = await self.docker("system", "prune", "--force", limit_s=120)
        return {"ok": res.returncode == 0, "output": res.stdout[-4000:]}

    # ------------------------------------------------------------ external tool adapters
    async def probe_adapters(self) -> list[dict[str, Any]]:
        out = []
        for key, (display, exe) in ADAPTERS.items():
            detected, version, path = False, None, None
            try:
                res = await safe_exec.run([exe, "--version"], limit_s=8)
                detected = res.returncode == 0
                version = (res.stdout or res.stderr).strip().splitlines()[0][:120] if detected else None
                import shutil

                path = shutil.which(exe)
            except Exception:  # missing / timed out / denied → not detected
                detected = False
            mode = "cli" if detected else "fallback_only"
            caps = {"version": version, "open_path": exe in ("code", "cursor", "antigravity", "agy")}
            await self.db.execute(
                "INSERT INTO dev_tool_adapters(id, adapter_key, display_name, integration_mode, is_detected,"
                " executable_path, capabilities_json, last_probed_at) VALUES (?,?,?,?,?,?,?,?)"
                " ON CONFLICT(adapter_key) DO UPDATE SET integration_mode = excluded.integration_mode,"
                " is_detected = excluded.is_detected, executable_path = excluded.executable_path,"
                " capabilities_json = excluded.capabilities_json, last_probed_at = excluded.last_probed_at",
                (new_id(), key, display, mode, int(detected), path, json.dumps(caps), now_iso()),
            )
            out.append({"adapter_key": key, "display_name": display, "integration_mode": mode,
                        "is_detected": detected, "executable_path": path, "capabilities": caps})  # fmt: skip
        return out

    async def open_in_editor(self, wid: str, editor: str, rel_path: str | None) -> dict[str, Any]:
        if editor not in ("code", "cursor", "antigravity", "agy"):
            raise ValidationFailed("Unsupported editor.")
        root, guard = await self.guard_for(wid)
        target = guard.resolve(str(root / rel_path)) if rel_path else root
        res = await safe_exec.run([editor, "--", str(target)], limit_s=15)
        return {"opened": str(target), "ok": res.returncode == 0}


_PYTEST_RE = re.compile(r"(\d+) (passed|failed|error|errors|skipped|xfailed|xpassed)")
_CARGO_RE = re.compile(r"test result: \w+\. (\d+) passed; (\d+) failed; (\d+) ignored")
_VITEST_RE = re.compile(r"Tests\s+(?:(\d+) failed \| )?(\d+) passed")


def parse_test_summary(template: str, output: str) -> dict[str, int]:
    s: dict[str, int] = {}
    if template == "pytest":
        line = next((ln for ln in reversed(output.splitlines()) if _PYTEST_RE.search(ln) and " in " in ln), "")
        for n, kind in _PYTEST_RE.findall(line):
            s["error" if kind == "errors" else kind] = int(n)
    elif template == "cargo":
        for p, f, i in _CARGO_RE.findall(output):
            s["passed"] = s.get("passed", 0) + int(p)
            s["failed"] = s.get("failed", 0) + int(f)
            s["ignored"] = s.get("ignored", 0) + int(i)
    elif template == "vitest":
        m = _VITEST_RE.search(output)
        if m:
            s = {"passed": int(m.group(2)), "failed": int(m.group(1) or 0)}
    return s


def extract_errors(output: str, limit: int = 30) -> list[str]:
    pats = re.compile(
        r"(^E\s+.+|^error(\[\w+\])?:.+|^FAILED .+|Error: .+|^\s*\u00d7.+|^.+:\d+:\d+: (error|E\d+).+)", re.M
    )
    return [m.group(0).strip()[:300] for m in pats.finditer(output)][:limit]
