"""Standard-library-only MCP stdio server for signed JARVIS plugins."""

from __future__ import annotations

import json
import math
import re
import sys
from collections.abc import Callable
from typing import Any

PROTOCOL = "2025-06-18"
MAX_MESSAGE = 60_000
TYPES = {"string": (str,), "integer": (int,), "number": (int, float), "boolean": (bool,)}
Handler = Callable[..., str]


class Plugin:
    def __init__(self, name: str, version: str) -> None:
        self.info = {"name": name, "version": version}
        self._catalog: dict[str, dict[str, Any]] = {}
        self._handlers: dict[str, Handler] = {}

    def tool(self, name: str, description: str, fields: dict[str, str]) -> Callable[[Handler], Handler]:
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", name) or len(description) > 200:
            raise ValueError("Invalid tool name or description")
        if len(fields) > 40 or any(
            not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,63}", k) or t not in TYPES for k, t in fields.items()
        ):
            raise ValueError("Invalid field name or unsupported JSON type")
        schema = {
            "type": "object",
            "properties": {k: {"type": t} for k, t in fields.items()},
            "required": list(fields),
            "additionalProperties": False,
        }

        def register(handler: Handler) -> Handler:
            if name in self._handlers or len(self._handlers) >= 32:
                raise ValueError("Duplicate or excessive tools")
            self._catalog[name] = {"name": name, "description": description, "inputSchema": schema}
            self._handlers[name] = handler
            return handler

        return register

    def _call(self, params: dict[str, Any]) -> dict[str, Any]:
        name = params.get("name")
        args = params.get("arguments", {})
        if not isinstance(name, str) or name not in self._handlers or not isinstance(args, dict):
            raise ValueError
        props = self._catalog[name]["inputSchema"]["properties"]
        if args.keys() != props.keys():
            raise ValueError
        for key, value in args.items():
            if type(value) not in TYPES[props[key]["type"]] or (isinstance(value, float) and not math.isfinite(value)):
                raise ValueError
        try:
            text = self._handlers[name](**args)
            if not isinstance(text, str):
                raise TypeError
        except Exception:
            return {"isError": True, "content": [{"type": "text", "text": "Tool failed"}]}
        return {"content": [{"type": "text", "text": text}]}

    def respond(self, request: object) -> dict[str, Any] | None:
        if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
            return error(None, -32600, "Invalid request")
        if "id" not in request:
            return None  # MCP notifications must never invoke handlers or receive replies.
        rid, method = request["id"], request.get("method")
        if type(rid) not in (str, int) or not isinstance(method, str):
            return error(None, -32600, "Invalid request")
        params = request.get("params", {})
        if not isinstance(params, dict):
            return error(rid, -32602, "Invalid parameters")
        result: dict[str, Any]
        if method == "initialize":
            result = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}}, "serverInfo": self.info}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": list(self._catalog.values())}
        elif method == "tools/call":
            try:
                result = self._call(params)
            except ValueError:
                return error(rid, -32602, "Invalid tool or arguments")
        else:
            return error(rid, -32601, "Unknown method")
        return {"jsonrpc": "2.0", "id": rid, "result": result}

    def serve(self) -> None:
        stream = sys.stdin.buffer
        while line := stream.readline(MAX_MESSAGE + 1):
            if len(line) > MAX_MESSAGE:
                while line and not line.endswith(b"\n"):
                    line = stream.readline(MAX_MESSAGE + 1)
                response = error(None, -32600, "Request too large")
            else:
                try:
                    response = self.respond(json.loads(line))
                except (ValueError, RecursionError):
                    response = error(None, -32700, "Invalid JSON")
            if response is not None:
                payload = json.dumps(response)
                if len(payload) > MAX_MESSAGE:
                    payload = json.dumps(
                        error(response["id"] if type(response["id"]) is int else None, -32603, "Response too large")
                    )
                print(payload, flush=True)


def error(rid: int | str | None, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}
