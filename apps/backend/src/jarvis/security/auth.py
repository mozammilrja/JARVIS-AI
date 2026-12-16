"""Transport security (API-SECURITY.md, SEC-008, API-008).

Pure-ASGI middleware enforcing: loopback Host header (DNS-rebinding defense), Origin
allowlist, per-boot bearer token on every /api route except /api/v1/health, request
body cap, and a sliding-window rate limit on mutating methods.
"""

from __future__ import annotations

import hmac
import json
import re
import time
from collections import deque
from typing import Any

from starlette.types import ASGIApp, Receive, Scope, Send

from jarvis.util import new_id

_HOST_RE = re.compile(r"^(127\.0\.0\.1|localhost|\[::1\])(:\d{1,5})?$")
PUBLIC_PATHS = {"/api/v1/health"}
MUTATING = {"POST", "PUT", "PATCH", "DELETE"}


def token_matches(expected: str, presented: str | None) -> bool:
    return isinstance(presented, str) and hmac.compare_digest(expected.encode(), presented.encode())


class SecurityMiddleware:
    def __init__(
        self, app: ASGIApp, *, token: str, allowed_origins: tuple[str, ...], max_body: int, rate_per_min: int
    ) -> None:
        self.app = app
        self.token = token
        self.allowed_origins = set(allowed_origins)
        self.max_body = max_body
        self.rate_per_min = rate_per_min
        self._hits: deque[float] = deque()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        headers = {k.decode().lower(): v.decode(errors="replace") for k, v in scope.get("headers", [])}
        host = headers.get("host", "")
        if not _HOST_RE.match(host):
            await self._reject(scope, send, 403, "ERR_AUTH_ORIGIN_DENIED", "Host header is not loopback.")
            return
        origin = headers.get("origin")
        if origin and origin not in self.allowed_origins:
            await self._reject(scope, send, 403, "ERR_AUTH_ORIGIN_DENIED", "Origin is not allowed.")
            return
        if scope["type"] == "websocket":  # WS authenticates with the first frame (WEBSOCKET-SPECIFICATION §2)
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "GET")
        if method == "OPTIONS":  # CORS preflight carries no credentials
            await self.app(scope, receive, send)
            return
        if path.startswith("/api/") and path not in PUBLIC_PATHS:
            auth = headers.get("authorization", "")
            presented = auth[7:] if auth.lower().startswith("bearer ") else None
            if not token_matches(self.token, presented):
                await self._reject(scope, send, 401, "ERR_AUTH_UNAUTHORIZED", "Missing or invalid session token.")
                return
        try:
            declared = int(headers.get("content-length", "0"))
        except ValueError:
            declared = 0
        if declared > self.max_body:
            await self._reject(scope, send, 413, "ERR_VAL_INVALID_INPUT", "Request body too large.")
            return
        if method in MUTATING and path.startswith("/api/") and path != "/api/v1/security/emergency-stop":
            now = time.monotonic()
            while self._hits and now - self._hits[0] > 60:
                self._hits.popleft()
            if len(self._hits) >= self.rate_per_min:
                await self._reject(scope, send, 429, "ERR_API_RATE_LIMITED", "Too many mutating requests.")
                return
            self._hits.append(now)

        received = 0

        async def limited_receive() -> dict[str, Any]:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_body:
                    raise _BodyTooLarge
            return message

        try:
            await self.app(scope, limited_receive, send)
        except _BodyTooLarge:
            await self._reject(scope, send, 413, "ERR_VAL_INVALID_INPUT", "Request body too large.")

    @staticmethod
    async def _reject(scope: Scope, send: Send, status: int, code: str, message: str) -> None:
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 4003 if status == 403 else 4001})
            return
        body = json.dumps(
            {"code": code, "message": message, "correlation_id": new_id(), "recoverable": status != 403, "details": {}}
        ).encode()
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())],
            }
        )
        await send({"type": "http.response.body", "body": body})


class _BodyTooLarge(Exception):
    pass
