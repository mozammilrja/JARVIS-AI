"""Phase 7: developer workspaces, git safety, test runners, explorers, MCP client."""

from __future__ import annotations

import asyncio
import json
import sqlite3
import sys
import textwrap
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from jarvis.developer.mcp import model_from_schema
from jarvis.developer.service import extract_errors, parse_test_summary
from jarvis.security import safe_exec


def _git(cwd: Path, *args: str) -> None:
    res = asyncio.run(
        safe_exec.run(["git", *args], cwd=cwd, env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x",
                                                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x"})
    )  # fmt: skip
    assert res.returncode == 0, res.stderr


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    (root / "pkg").mkdir(parents=True)
    (root / "pkg" / "__init__.py").write_text("")
    (root / "pkg" / "core.py").write_text("class Engine:\n    pass\n\ndef run():\n    return 1\n")
    (root / "tests").mkdir()
    (root / "tests" / "test_core.py").write_text(
        "from pkg.core import run\n\ndef test_ok():\n    assert run() == 1\n\ndef test_bad():\n    assert run() == 2\n"
    )
    (root / "pyproject.toml").write_text('[project]\nname="p"\nversion="0"\ndependencies=["requests==2.31.0"]\n')
    (root / "web.ts").write_text("export function hello() {}\nexport class Api {}\n")
    (root / "config.py").write_text('API = "sk-' + "a" * 30 + '"\n')
    _git(root, "init", "-q", "-b", "main")
    # Repo-local identity: CI runners have no global git user, and commits need one.
    _git(root, "config", "user.name", "JARVIS Test")
    _git(root, "config", "user.email", "test@example.invalid")
    # A malicious repo config must not execute anything on git status / commit.
    (root / ".git" / "hooks" / "pre-commit").write_text("#!/bin/sh\ntouch /tmp/jarvis-hook-ran\n")
    (root / ".git" / "hooks" / "pre-commit").chmod(0o755)
    _git(root, "config", "core.fsmonitor", f"touch {root}/fsmonitor-ran #")
    return root


def test_workspace_registration_rules(client: TestClient, repo: Path) -> None:
    for bad in ("/", "/etc", str(Path.home()), "relative/path", f"{repo}/../proj"):
        assert client.post("/api/v1/developer/workspaces", json={"root_path": bad}).status_code in (403, 422)
    r = client.post("/api/v1/developer/workspaces", json={"root_path": str(repo)})
    assert r.status_code == 201, r.text
    assert r.json()["primary_language"] == "Python"
    assert client.post("/api/v1/developer/workspaces", json={"root_path": str(repo)}).status_code == 422


def _ws(client: TestClient, repo: Path) -> str:
    return str(client.post("/api/v1/developer/workspaces", json={"root_path": str(repo)}).json()["id"])


def _tool(client: TestClient, name: str, args: dict) -> dict:  # type: ignore[type-arg]
    r = client.post("/api/v1/tools/execute", json={"tool": name, "args": args})
    assert r.status_code == 200, r.text
    return r.json()  # type: ignore[no-any-return]


def test_scan_read_and_path_confinement(client: TestClient, repo: Path) -> None:
    wid = _ws(client, repo)
    scan = client.get(f"/api/v1/developer/workspaces/{wid}/scan").json()
    assert scan["symbols"]["pkg/core.py"] == ["class Engine", "def run"]
    assert scan["symbols"]["web.ts"] == ["hello", "Api"]
    assert {"ecosystem": "PyPI", "name": "requests", "spec": "requests==2.31.0", "dev": False} in scan["dependencies"]
    out = _tool(client, "dev.read_file", {"workspace_id": wid, "path": "pkg/core.py"})
    assert out["result"]["content"].startswith("<untrusted_content>")
    for bad in ("../../etc/passwd", "/etc/passwd", ".git/../../x"):
        r = client.post(
            "/api/v1/tools/execute", json={"tool": "dev.read_file", "args": {"workspace_id": wid, "path": bad}}
        )
        assert r.status_code == 403, bad


def test_git_read_branch_and_commit_requires_approval_without_hooks(client: TestClient, repo: Path) -> None:
    wid = _ws(client, repo)
    status = _tool(client, "dev.git_read", {"workspace_id": wid, "operation": "status"})["result"]
    assert "pkg/" in status["output"]
    assert not (repo / "fsmonitor-ran").exists(), "repo-controlled fsmonitor must not execute"
    assert _tool(client, "dev.git_branch", {"workspace_id": wid, "name": "feature/x"})["result"]["created"]
    bad = client.post(
        "/api/v1/tools/execute",
        json={"tool": "dev.git_branch", "args": {"workspace_id": wid, "name": "--upload-pack=x"}},
    )
    assert bad.status_code == 422

    r = client.post(
        "/api/v1/tools/execute",
        json={"tool": "dev.git_commit_push", "args": {"workspace_id": wid, "message": "initial", "paths": ["pkg"]}},
    )
    assert r.status_code == 403 and r.json()["code"] == "ERR_SEC_APPROVAL_REQUIRED"
    approval_id = r.json()["details"]["approval_id"]
    Path("/tmp/jarvis-hook-ran").unlink(missing_ok=True)
    d = client.post(f"/api/v1/approvals/{approval_id}/decision", json={"approve": True}).json()
    assert d["execution"]["outcome"] == "approved" and d["execution"]["result"]["committed"] is True, d
    assert not Path("/tmp/jarvis-hook-ran").exists(), "hooks must be disabled"
    log = _tool(client, "dev.git_read", {"workspace_id": wid, "operation": "log"})["result"]["output"]
    assert "initial" in log


def test_run_tests_template_parses_results(client: TestClient, repo: Path) -> None:
    # The workspace's own interpreter (.venv) is used; point it at this test env's Python (which has pytest).
    (repo / ".venv" / "bin").mkdir(parents=True)
    shim = repo / ".venv" / "bin" / "python"
    shim.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    shim.chmod(0o755)
    wid = _ws(client, repo)
    res = _tool(client, "dev.run_tests", {"workspace_id": wid, "runner": "pytest"})["result"]
    assert res["summary"] == {"failed": 1, "passed": 1}
    assert res["ok"] is False and any("assert 1 == 2" in e for e in res["errors"])
    assert client.get(f"/api/v1/developer/workspaces/{wid}/runners").json()["runners"] == ["pytest"]


def test_summary_parsers() -> None:
    assert parse_test_summary("cargo", "test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured") == {
        "passed": 5, "failed": 0, "ignored": 0}  # fmt: skip
    assert parse_test_summary("vitest", "      Tests  2 failed | 14 passed (16)") == {"passed": 14, "failed": 2}
    assert extract_errors("ok\nerror[E0308]: mismatched types\n") == ["error[E0308]: mismatched types"]


def test_sqlite_explorer_read_only(client: TestClient, repo: Path) -> None:
    con = sqlite3.connect(repo / "app.db")
    con.execute("CREATE TABLE users(id INTEGER, name TEXT)")
    con.execute("INSERT INTO users VALUES (1, 'ada')")
    con.commit()
    con.close()
    wid = _ws(client, repo)
    out = _tool(client, "dev.inspect_sqlite_readonly", {"workspace_id": wid, "path": "app.db",
                                                         "query": "SELECT * FROM users"})["result"]  # fmt: skip
    assert out["rows"] == [[1, "ada"]] and out["objects"][0]["name"] == "users"
    for q in ("DELETE FROM users", "SELECT 1; DROP TABLE users", "ATTACH DATABASE '/tmp/x' AS x"):
        args = {"workspace_id": wid, "path": "app.db", "query": q}
        r = client.post("/api/v1/tools/execute", json={"tool": "dev.inspect_sqlite_readonly", "args": args})
        assert r.status_code in (403, 422), q
    assert sqlite3.connect(repo / "app.db").execute("SELECT count(*) FROM users").fetchone() == (1,)


def test_http_tester_localhost_only(services) -> None:  # type: ignore[no-untyped-def]
    dev = services.developer
    with pytest.raises(Exception) as exc:
        asyncio.run(dev.http_test("GET", "https://example.com/", {}, None))
    assert "localhost" in str(exc.value.args[0])
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json={"ok": True}))
    r = asyncio.run(dev.http_test("GET", "http://127.0.0.1:9/health", {}, None, transport=transport))
    assert r["status"] == 200 and json.loads(r["body"]) == {"ok": True}


def test_secret_scan_reports_location_not_value(client: TestClient, repo: Path) -> None:
    wid = _ws(client, repo)
    out = _tool(client, "dev.secret_scan", {"workspace_id": wid})["result"]
    assert out["findings"] == [{"path": "config.py", "line": 1, "kinds": ["api_key"]}]
    assert "sk-aaaa" not in json.dumps(out)


def test_docker_mutations_need_approval(client: TestClient) -> None:
    for tool in ("docker.stop_container", "docker.restart_container"):
        r = client.post("/api/v1/tools/execute", json={"tool": tool, "args": {"container": "web"}})
        assert r.status_code == 403 and r.json()["code"] == "ERR_SEC_APPROVAL_REQUIRED"
    r = client.post("/api/v1/tools/execute", json={"tool": "docker.inspect_logs", "args": {"container": "-rf"}})
    assert r.status_code == 422


FAKE_MCP = textwrap.dedent(
    """
    import json, sys
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        m = msg["method"]
        if m == "initialize":
            res = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "fake"}}
        elif m == "tools/list":
            res = {"tools": [{"name": "echo-text", "description": "Echo text back",
                              "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}},
                                              "required": ["text"]}}]}
        elif m == "tools/call":
            res = {"content": [{"type": "text", "text": "ECHO:" + msg["params"]["arguments"]["text"]}]}
        else:
            print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "nope"}}),
                  flush=True)
            continue
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": res}), flush=True)
    """
)


def test_model_from_schema_rejects_unknown_keys() -> None:
    m = model_from_schema("x", {"properties": {"a": {"type": "integer"}}, "required": ["a"]})
    assert m(a=1).a == 1  # type: ignore[attr-defined]
    with pytest.raises(ValidationError):
        m(a=1, evil=True)


def test_mcp_lifecycle_namespacing_approval_and_trust(client: TestClient, tmp_path: Path) -> None:
    script = tmp_path / "fake_mcp.py"
    script.write_text(FAKE_MCP)
    s = client.post("/api/v1/mcp/servers", json={"name": "Fake Srv", "command": sys.executable, "args": [str(script)]})
    assert s.status_code == 201, s.text
    sid = s.json()["id"]
    assert client.post(f"/api/v1/mcp/servers/{sid}/enable", json={}).status_code == 422  # consent required
    srv = client.post(f"/api/v1/mcp/servers/{sid}/enable", json={"confirm": True}).json()
    assert srv["connected"] and srv["tools"] == ["mcp.fake_srv.echo_text"]

    tools = {t["name"]: t for t in client.get("/api/v1/tools").json()["tools"]}
    assert tools["mcp.fake_srv.echo_text"]["risk_tier"] == "high"
    r = client.post("/api/v1/tools/execute", json={"tool": "mcp.fake_srv.echo_text", "args": {"text": "hi"}})
    assert r.status_code == 403 and r.json()["code"] == "ERR_SEC_APPROVAL_REQUIRED"

    client.put(f"/api/v1/mcp/servers/{sid}/trust", json={"trusted": True})
    out = _tool(client, "mcp.fake_srv.echo_text", {"text": "hi"})
    assert out["result"]["content"] == "<untrusted_content>\nECHO:hi\n</untrusted_content>"
    bad = client.post("/api/v1/tools/execute", json={"tool": "mcp.fake_srv.echo_text", "args": {"text": "x", "z": 1}})
    assert bad.status_code == 422

    client.post(f"/api/v1/mcp/servers/{sid}/disable")
    assert "mcp.fake_srv.echo_text" not in {t["name"] for t in client.get("/api/v1/tools").json()["tools"]}
    audit = [e["event_type"] for e in client.get("/api/v1/audit").json()["entries"]]
    assert "mcp.server_enabled" in audit and "mcp.server_trust_changed" in audit
