"""Canonical error types mapped to docs/07-api/API-ERROR-CATALOG.md."""

from __future__ import annotations

from typing import Any


class JarvisError(Exception):
    code = "ERR_INTERNAL"
    status = 500
    recoverable = False

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


def _make(name: str, code: str, status: int, recoverable: bool) -> type[JarvisError]:
    return type(name, (JarvisError,), {"code": code, "status": status, "recoverable": recoverable})


ValidationFailed = _make("ValidationFailed", "ERR_VAL_INVALID_INPUT", 422, True)
Unauthorized = _make("Unauthorized", "ERR_AUTH_UNAUTHORIZED", 401, True)
OriginDenied = _make("OriginDenied", "ERR_AUTH_ORIGIN_DENIED", 403, False)
ApprovalRequired = _make("ApprovalRequired", "ERR_SEC_APPROVAL_REQUIRED", 403, True)
PolicyDenied = _make("PolicyDenied", "ERR_SEC_POLICY_DENIED", 403, False)
PathOutsideRoot = _make("PathOutsideRoot", "ERR_SEC_PATH_OUTSIDE_ROOT", 403, True)
EmergencyStopActive = _make("EmergencyStopActive", "ERR_SEC_EMERGENCY_STOP_ACTIVE", 409, True)
ProviderOffline = _make("ProviderOffline", "ERR_AI_PROVIDER_OFFLINE", 503, True)
ContextOverflow = _make("ContextOverflow", "ERR_AI_CONTEXT_OVERFLOW", 400, True)
CapabilityUnsupported = _make("CapabilityUnsupported", "ERR_OS_CAPABILITY_UNSUPPORTED", 501, True)
NotFound = _make("NotFound", "ERR_RES_NOT_FOUND", 404, True)
RateLimited = _make("RateLimited", "ERR_API_RATE_LIMITED", 429, True)
ToolFailed = _make("ToolFailed", "ERR_TOOL_EXECUTION_FAILED", 500, True)
ToolTimeout = _make("ToolTimeout", "ERR_TOOL_TIMEOUT", 504, True)
