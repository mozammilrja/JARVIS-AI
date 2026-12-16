"""Developer & Docker tools (TOOL-REGISTRY.md §4.3.5). Fixed command templates only."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from jarvis.ai.prompts import wrap_untrusted
from jarvis.ai.tools.context import ToolContext
from jarvis.ai.tools.registry import RiskTier, ToolRegistry, ToolSpec

Strict = ConfigDict(extra="forbid", strict=True)
Wid = Annotated[str, Field(min_length=1, max_length=64, description="Developer workspace id")]
Rel = Annotated[str, Field(min_length=1, max_length=1000, description="Path relative to the workspace root")]
Container = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")]


class WsArgs(BaseModel):
    model_config = Strict
    workspace_id: Wid


class ReadArgs(BaseModel):
    model_config = Strict
    workspace_id: Wid
    path: Rel


class GitReadArgs(BaseModel):
    model_config = Strict
    workspace_id: Wid
    operation: Literal["status", "diff", "diff_staged", "log", "branches"]
    ref: Annotated[str, Field(max_length=100)] | None = None


class TestArgs(BaseModel):
    model_config = Strict
    workspace_id: Wid
    runner: Literal["pytest", "vitest", "cargo", "ruff", "eslint"]


class BuildArgs(BaseModel):
    model_config = Strict
    workspace_id: Wid
    target: Literal["npm_build", "cargo_build"]


class SqliteArgs(BaseModel):
    model_config = Strict
    workspace_id: Wid
    path: Rel
    query: Annotated[str, Field(max_length=2000)] | None = None


class HttpArgs(BaseModel):
    model_config = Strict
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"] = "GET"
    url: Annotated[str, Field(max_length=2000)]
    headers: dict[str, str] = {}
    body: Annotated[str, Field(max_length=100_000)] | None = None


class PatchArgs(BaseModel):
    model_config = Strict
    workspace_id: Wid
    path: Rel
    new_content: Annotated[str, Field(max_length=500_000)]
    expected_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")] | None = None


class BranchArgs(BaseModel):
    model_config = Strict
    workspace_id: Wid
    name: Annotated[str, Field(max_length=100)]
    create: bool = True


class CommitArgs(BaseModel):
    model_config = Strict
    workspace_id: Wid
    message: Annotated[str, Field(min_length=3, max_length=2000)]
    paths: Annotated[list[Rel], Field(max_length=200)] = []
    push: bool = False


class NoArgs(BaseModel):
    model_config = Strict


class LogsArgs(BaseModel):
    model_config = Strict
    container: Container
    tail: Annotated[int, Field(ge=1, le=2000)] = 200


class ContainerArgs(BaseModel):
    model_config = Strict
    container: Container


def _d(ctx: ToolContext) -> Any:
    return ctx.services.developer


async def _scan(a: WsArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await _d(ctx).scan(a.workspace_id))


async def _read(a: ReadArgs, ctx: ToolContext) -> dict[str, Any]:
    r = await _d(ctx).read_file(a.workspace_id, a.path)
    return r | {"content": wrap_untrusted(r["content"])}


async def _git_read(a: GitReadArgs, ctx: ToolContext) -> dict[str, Any]:
    r = await _d(ctx).git_read(a.workspace_id, a.operation, a.ref)
    return r | {"output": wrap_untrusted(r["output"])}


async def _tests(a: TestArgs, ctx: ToolContext) -> dict[str, Any]:
    r = await _d(ctx).run_template(a.workspace_id, a.runner)
    return r | {"output_tail": wrap_untrusted(r["output_tail"][-8000:])}


async def _build(a: BuildArgs, ctx: ToolContext) -> dict[str, Any]:
    r = await _d(ctx).run_template(a.workspace_id, a.target)
    return r | {"output_tail": wrap_untrusted(r["output_tail"][-8000:])}


async def _deps(a: WsArgs, ctx: ToolContext) -> dict[str, Any]:
    scan = await _d(ctx).scan(a.workspace_id)
    return {"dependencies": scan["dependencies"]}


async def _sqlite(a: SqliteArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await _d(ctx).sqlite_explore(a.workspace_id, a.path, a.query))


async def _http(a: HttpArgs, ctx: ToolContext) -> dict[str, Any]:
    r = await _d(ctx).http_test(a.method, a.url, a.headers, a.body)
    return r | {"body": wrap_untrusted(r["body"][:20000])}


async def _probe(_: NoArgs, ctx: ToolContext) -> dict[str, Any]:
    return {"adapters": await _d(ctx).probe_adapters()}


async def _patch(a: PatchArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await _d(ctx).write_patch(a.workspace_id, a.path, a.new_content, a.expected_sha256))


async def _branch(a: BranchArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await _d(ctx).git_branch(a.workspace_id, a.name, a.create))


async def _commit(a: CommitArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await _d(ctx).git_commit(a.workspace_id, a.message, a.paths, a.push))


async def _secrets(a: WsArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await _d(ctx).secret_scan(a.workspace_id))


async def _containers(_: NoArgs, ctx: ToolContext) -> dict[str, Any]:
    rows = await _d(ctx).docker_containers()
    keep = ("ID", "Names", "Image", "State", "Status", "Ports")
    return {"containers": [{k: r.get(k) for k in keep} for r in rows]}


async def _logs(a: LogsArgs, ctx: ToolContext) -> dict[str, Any]:
    r = await _d(ctx).docker_logs(a.container, a.tail)
    return r | {"logs": wrap_untrusted(r["logs"])}


async def _start(a: ContainerArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await _d(ctx).docker_action(a.container, "start"))


async def _stop(a: ContainerArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await _d(ctx).docker_action(a.container, "stop"))


async def _restart(a: ContainerArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await _d(ctx).docker_action(a.container, "restart"))


async def _prune(_: NoArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await _d(ctx).docker_prune())


def register_developer_tools(reg: ToolRegistry) -> None:
    T = RiskTier
    specs = [
        ToolSpec("dev.scan_repo", "Summarize a workspace: languages, file tree sample, symbols, dependencies.",
                 T.LOW, "POL-02", WsArgs, _scan, is_read_only=True, produces_untrusted=True, timeout_seconds=60),
        ToolSpec("dev.read_file", "Read a text file inside a developer workspace.", T.LOW, "POL-02", ReadArgs, _read,
                 is_read_only=True, produces_untrusted=True),
        ToolSpec("dev.git_read", "Read git status, diff, log or branches of a workspace.", T.LOW, "POL-02",
                 GitReadArgs, _git_read, is_read_only=True, produces_untrusted=True),
        ToolSpec("dev.run_tests", "Run the workspace tests or linter via a fixed template; returns parsed results.",
                 T.LOW, "POL-02", TestArgs, _tests, is_read_only=True, produces_untrusted=True, timeout_seconds=310),
        ToolSpec("dev.run_build", "Run the workspace build via a fixed template and extract errors.", T.LOW, "POL-02",
                 BuildArgs, _build, is_read_only=True, produces_untrusted=True, timeout_seconds=310),
        ToolSpec("dev.inspect_dependencies", "List declared dependencies from package manifests.", T.LOW, "POL-02",
                 WsArgs, _deps, is_read_only=True, timeout_seconds=60),
        ToolSpec("dev.inspect_sqlite_readonly", "Inspect a SQLite file's schema or run one read-only SELECT.",
                 T.LOW, "POL-02", SqliteArgs, _sqlite, is_read_only=True, produces_untrusted=True),
        ToolSpec("dev.http_test_local", "Send an HTTP request to a localhost service and return the response.",
                 T.LOW, "POL-02", HttpArgs, _http, is_read_only=True, produces_untrusted=True),
        ToolSpec("dev.adapter_probe", "Detect installed developer tools (Claude Code, Codex, Cursor, VS Code, ...).",
                 T.LOW, "POL-01", NoArgs, _probe, is_read_only=True, timeout_seconds=90),
        ToolSpec("dev.secret_scan", "Scan a workspace for committed secrets (reports file:line, never values).",
                 T.LOW, "POL-02", WsArgs, _secrets, is_read_only=True, timeout_seconds=120),
        ToolSpec("dev.write_patch", "Write a file inside a workspace; returns the unified diff.", T.MEDIUM, "POL-06",
                 PatchArgs, _patch),
        ToolSpec("dev.git_branch", "Create or switch a git branch in a workspace.", T.MEDIUM, "POL-06", BranchArgs,
                 _branch),
        ToolSpec("dev.git_commit_push", "Commit (and optionally push) changes. Requires approval.", T.HIGH, "POL-07",
                 CommitArgs, _commit, timeout_seconds=150),
        ToolSpec("docker.list_containers", "List Docker containers and their state.", T.LOW, "POL-02", NoArgs,
                 _containers, is_read_only=True, produces_untrusted=True),
        ToolSpec("docker.inspect_logs", "Read recent logs of a Docker container.", T.LOW, "POL-02", LogsArgs, _logs,
                 is_read_only=True, produces_untrusted=True),
        ToolSpec("docker.start_container", "Start a stopped Docker container.", T.MEDIUM, "POL-06", ContainerArgs,
                 _start, timeout_seconds=65),
        ToolSpec("docker.stop_container", "Stop a running Docker container. Requires approval.", T.HIGH, "POL-07",
                 ContainerArgs, _stop, timeout_seconds=65),
        ToolSpec("docker.restart_container", "Restart a Docker container. Requires approval.", T.HIGH, "POL-07",
                 ContainerArgs, _restart, timeout_seconds=65),
        ToolSpec("docker.prune", "Remove unused Docker data. Requires approval.", T.HIGH, "POL-07", NoArgs, _prune,
                 timeout_seconds=125),
    ]  # fmt: skip
    for s in specs:
        reg.register(s)
