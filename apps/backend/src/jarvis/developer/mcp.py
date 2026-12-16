"""MCP client (PLUG-004, PLUG-005): stdio JSON-RPC 2.0 transport, lifecycle, discovery and
dynamic tool registration as ``mcp.<server>.<tool>``.

* Enabling a server is a user decision (POL-13) recorded in the audit log.
* Discovered tools default to ``HIGH`` (approval required) until the user marks the
  server trusted, which lowers them to ``MEDIUM`` — never lower (TOOL-REGISTRY §3).
* Arguments are validated against a Pydantic model generated from the tool's
  ``inputSchema`` (unknown keys rejected); results are always untrusted output.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, create_model

from jarvis import __version__
from jarvis.ai.prompts import wrap_untrusted
from jarvis.ai.tools.context import ToolContext
from jarvis.ai.tools.registry import RiskTier, ToolRegistry, ToolSpec
from jarvis.db.database import Database
from jarvis.errors import NotFound, ToolFailed, ToolTimeout, ValidationFailed
from jarvis.events.bus import EventBus
from jarvis.security import safe_exec
from jarvis.util import new_id, now_iso

log = logging.getLogger(__name__)
PROTOCOL_VERSION = "2025-06-18"
REQUEST_TIMEOUT_S = 30.0
MAX_TOOLS_PER_SERVER = 64
_JSON_TYPES: dict[str, Any] = {
    "string": str,
    "integer": int,
    "number": float,
    "boolean": bool,
    "array": list,
    "object": dict,
}


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", text.lower()).strip("_")
    if not s or not s[0].isalpha():
        s = f"t_{s}"
    return s[:48]


def model_from_schema(name: str, schema: dict[str, Any]) -> type[BaseModel]:
    props: dict[str, Any] = schema.get("properties") or {}
    required = set(schema.get("required") or [])
    fields: dict[str, Any] = {}
    for key, spec in list(props.items())[:40]:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", key):
            continue
        typ = _JSON_TYPES.get(spec.get("type") if isinstance(spec, dict) else None, Any)
        desc = str(spec.get("description", ""))[:200] if isinstance(spec, dict) else ""
        if key in required:
            fields[key] = (typ, Field(description=desc))
        else:
            fields[key] = (typ | None, Field(default=None, description=desc))
    return create_model(  # type: ignore[no-any-return, call-overload]
        f"MCP_{slug(name)}", __config__=ConfigDict(extra="forbid"), **fields
    )


class MCPConnection:
    def __init__(self, server_id: str, name: str, argv: list[str]) -> None:
        self.server_id = server_id
        self.name = name
        self.argv = argv
        self.proc: safe_exec.ChildProcess | None = None
        self._pending: dict[int, asyncio.Future[dict[str, Any]]] = {}
        self._next_id = 0
        self._reader: asyncio.Task[None] | None = None
        self._stderr: asyncio.Task[None] | None = None
        self._write_lock = asyncio.Lock()
        self.server_info: dict[str, Any] = {}

    async def start(self) -> None:
        self.proc = await safe_exec.spawn_approved(self.argv)
        self._reader = asyncio.create_task(self._read_loop())
        self._stderr = asyncio.create_task(self._drain_stderr())
        init = await self.request(
            "initialize",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "jarvis-ai", "version": __version__},
            },
        )
        self.server_info = init.get("serverInfo", {})
        await self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    async def _drain_stderr(self) -> None:
        assert self.proc and self.proc.stderr
        while line := await self.proc.stderr.readline():
            log.debug("mcp[%s] %s", self.name, line[:500].decode(errors="replace").rstrip())

    async def _read_loop(self) -> None:
        assert self.proc and self.proc.stdout
        try:
            while line := await self.proc.stdout.readline():
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(msg, dict) and isinstance(msg.get("id"), int) and msg["id"] in self._pending:
                    fut = self._pending.pop(msg["id"])
                    if not fut.done():
                        fut.set_result(msg)
        finally:
            for fut in self._pending.values():
                if not fut.done():
                    fut.set_exception(ToolFailed(f"MCP server {self.name!r} exited."))
            self._pending.clear()

    async def _send(self, msg: dict[str, Any]) -> None:
        if not self.proc or not self.proc.stdin or self.proc.returncode is not None:
            raise ToolFailed(f"MCP server {self.name!r} is not running.")
        async with self._write_lock:
            self.proc.stdin.write(json.dumps(msg).encode() + b"\n")
            await self.proc.stdin.drain()

    async def request(self, method: str, params: dict[str, Any], limit_s: float = REQUEST_TIMEOUT_S) -> dict[str, Any]:
        self._next_id += 1
        rid = self._next_id
        fut: asyncio.Future[dict[str, Any]] = asyncio.get_running_loop().create_future()
        self._pending[rid] = fut
        await self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        try:
            msg = await asyncio.wait_for(fut, limit_s)
        except TimeoutError as exc:
            self._pending.pop(rid, None)
            raise ToolTimeout(f"MCP {method} timed out.", details={"server": self.name}) from exc
        if "error" in msg:
            err = msg["error"] or {}
            raise ToolFailed(f"MCP error: {str(err.get('message', 'unknown'))[:300]}", details={"server": self.name})
        return dict(msg.get("result") or {})

    async def close(self) -> None:
        for t in (self._reader, self._stderr):
            if t:
                t.cancel()
        if self.proc:
            if self.proc.stdin:
                with contextlib.suppress(Exception):
                    self.proc.stdin.close()
            await safe_exec.terminate(self.proc)


class MCPManager:
    def __init__(self, db: Database, bus: EventBus, registry: ToolRegistry) -> None:
        self.db = db
        self.bus = bus
        self.registry = registry
        self.connections: dict[str, MCPConnection] = {}
        self._tools: dict[str, list[str]] = {}

    async def list_servers(self) -> list[dict[str, Any]]:
        rows = await self.db.fetchall("SELECT * FROM mcp_servers ORDER BY name")
        out = []
        for r in rows:
            d = dict(r)
            d["args"] = json.loads(d.pop("args_json") or "[]")
            d["is_enabled"] = bool(d["is_enabled"])
            d["connected"] = r["id"] in self.connections
            d["tools"] = self._tools.get(r["id"], [])
            d["trusted"] = await self._trusted(r["id"])
            out.append(d)
        return out

    async def _server(self, sid: str) -> dict[str, Any]:
        row = await self.db.fetchone("SELECT * FROM mcp_servers WHERE id = ?", (sid,))
        if not row:
            raise NotFound("MCP server not found.", details={"server_id": sid})
        return row

    async def _trusted(self, sid: str) -> bool:
        row = await self.db.fetchone("SELECT value_json FROM app_settings WHERE key = ?", (f"mcp.trusted.{sid}",))
        return bool(row and json.loads(row["value_json"]))

    async def add_server(self, name: str, command: str, args: list[str]) -> dict[str, Any]:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 _.-]{0,47}", name):
            raise ValidationFailed("Invalid server name.")
        if await self.db.fetchone("SELECT id FROM mcp_servers WHERE name = ?", (name,)):
            raise ValidationFailed("A server with this name already exists.")
        sid = new_id()
        await self.db.execute(
            "INSERT INTO mcp_servers(id, name, transport, command_or_url, args_json, is_enabled, last_status,"
            " updated_at) VALUES (?,?,?,?,?,0,'disconnected',?)",
            (sid, name, "stdio", command, json.dumps(args), now_iso()),
        )
        return next(s for s in await self.list_servers() if s["id"] == sid)

    async def remove_server(self, sid: str) -> None:
        await self.disable(sid)
        await self.db.execute("DELETE FROM mcp_servers WHERE id = ?", (sid,))

    async def set_trusted(self, sid: str, trusted: bool) -> None:
        await self._server(sid)
        await self.db.execute(
            "INSERT INTO app_settings(key, value_json, category, updated_at) VALUES (?,?,'tool_policy',?)"
            " ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at",
            (f"mcp.trusted.{sid}", json.dumps(trusted), now_iso()),
        )
        if sid in self.connections:
            await self._register_tools(sid)

    async def enable(self, sid: str) -> dict[str, Any]:
        """Start the server and register its tools. Caller has obtained POL-13 consent."""
        row = await self._server(sid)
        if sid in self.connections:
            return next(s for s in await self.list_servers() if s["id"] == sid)
        conn = MCPConnection(sid, row["name"], [row["command_or_url"], *json.loads(row["args_json"] or "[]")])
        try:
            await conn.start()
        except Exception as exc:
            await conn.close()
            await self.db.execute("UPDATE mcp_servers SET last_status = 'error' WHERE id = ?", (sid,))
            raise ToolFailed(f"Could not start MCP server: {exc}", details={"server": row["name"]}) from exc
        self.connections[sid] = conn
        await self.db.execute(
            "UPDATE mcp_servers SET is_enabled = 1, last_status = 'connected', updated_at = ? WHERE id = ?",
            (now_iso(), sid),
        )
        await self._register_tools(sid)
        self.bus.publish("mcp.server.connected", {"server_id": sid, "tools": self._tools.get(sid, [])})
        return next(s for s in await self.list_servers() if s["id"] == sid)

    async def _register_tools(self, sid: str) -> None:
        conn = self.connections[sid]
        for name in self._tools.pop(sid, []):
            self.registry.unregister(name)
        listing = await conn.request("tools/list", {})
        tier = RiskTier.MEDIUM if await self._trusted(sid) else RiskTier.HIGH
        names: list[str] = []
        for tool in (listing.get("tools") or [])[:MAX_TOOLS_PER_SERVER]:
            remote = str(tool.get("name", ""))
            if not remote:
                continue
            full = f"mcp.{slug(conn.name)}.{slug(remote)}"
            if full in self.registry:
                continue
            schema = model_from_schema(full, tool.get("inputSchema") or {})
            desc = f"[MCP:{conn.name}] {tool.get('description', '')!s}"[:290]
            self.registry.register(
                ToolSpec(
                    full,
                    desc,
                    tier,
                    "POL-06",
                    schema,
                    self._handler(sid, remote),
                    produces_untrusted=True,
                    timeout_seconds=REQUEST_TIMEOUT_S + 5,
                )
            )
            names.append(full)
        self._tools[sid] = names

    def _handler(self, sid: str, remote: str) -> Any:
        async def call(args: BaseModel, ctx: ToolContext) -> dict[str, Any]:
            conn = self.connections.get(sid)
            if conn is None:
                raise ToolFailed("MCP server is not connected.")
            result = await conn.request("tools/call", {"name": remote, "arguments": args.model_dump(exclude_none=True)})
            texts = [c.get("text", "") for c in result.get("content", []) if isinstance(c, dict)]
            return {
                "is_error": bool(result.get("isError")),
                "content": wrap_untrusted("\n".join(texts)[:50_000]),
            }

        return call

    async def disable(self, sid: str) -> None:
        conn = self.connections.pop(sid, None)
        for name in self._tools.pop(sid, []):
            self.registry.unregister(name)
        if conn:
            await conn.close()
        await self.db.execute(
            "UPDATE mcp_servers SET is_enabled = 0, last_status = 'disconnected', updated_at = ? WHERE id = ?",
            (now_iso(), sid),
        )

    async def restore(self) -> None:
        """Reconnect servers the user previously enabled."""
        for row in await self.db.fetchall("SELECT id, name FROM mcp_servers WHERE is_enabled = 1"):
            try:
                await self.enable(row["id"])
            except Exception as exc:
                log.warning("MCP server %s failed to start: %s", row["name"], exc)

    async def shutdown(self) -> None:
        for sid in list(self.connections):
            conn = self.connections.pop(sid)
            for name in self._tools.pop(sid, []):
                self.registry.unregister(name)
            await conn.close()
