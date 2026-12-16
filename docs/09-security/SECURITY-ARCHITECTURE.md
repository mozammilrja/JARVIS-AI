# Security Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Establish defense-in-depth security controls for JARVIS AI across desktop execution, LLM orchestration, computer control, memory privacy, credentials, and incident stop (`SEC-001`–`SEC-015`, `ADR-006`).

## 2. Core Security Principles

1. **Zero Root Execution (`SEC-001`):** Process startup immediately exits if `geteuid() == 0`.
2. **No Unrestricted Shell (`SEC-003`):** LLMs never construct bash strings. All computer actions pass through `ToolRegistry` -> Pydantic validation -> `PathGuard`/`ExecutableAllowlist` -> `PolicyEngine` -> `ApprovalEngine`.
3. **Consent-First OS Portals (`SEC-013`):** Respect GNOME Wayland XDG Desktop Portals, PipeWire mic permissions, and visible recording indicators (`VOICE-015`).
4. **Data Isolation (`SEC-007`):** External web pages, RSS items, PDFs, emails, and MCP tool responses are tagged untrusted and stripped of privilege-escalation capacity.
5. **Immediate Human Override (`SEC-011`):** Global Emergency Stop (`Ctrl+Shift+Escape` / HUD / Tray) cancels all active tasks, workflows, and audio streams within milliseconds.

## 3. Defense-in-Depth Flow

```mermaid
flowchart TB
    Input["User Prompt / Voice / Untrusted Data"] --> Auth["Localhost + Per-Boot Token Auth (SEC-008)"]
    Auth --> Orch["Orchestrator + Injection Isolator (SEC-007)"]
    Orch --> Reg["Typed ToolRegistry + Strict Schema (SEC-002)"]
    Reg --> Guard["PathGuard & Allowlist Check (SEC-003, SEC-004)"]
    Guard --> Policy["PolicyEngine: Low / Medium / High / Critical (SEC-015)"]
    Policy -->|"Require Approval"| Approval["ApprovalEngine (SCR-090 / SCR-078) (SEC-005)"]
    Policy -->|"Allow / In-Scope"| Exec["Sandboxed Executor + Timeout (SEC-009)"]
    Approval -->|"Approved"| Exec
    Exec --> Audit["Secret-Redacted AuditLog (SEC-012)"]
    EStop(["Emergency Stop Ctrl+Shift+Escape (SEC-011)"]) -.->|"Preempts All"| Exec
```

## 4. Related Documents

- [THREAT-MODEL.md](THREAT-MODEL.md) | [PERMISSION-MATRIX.md](PERMISSION-MATRIX.md) | [APPROVAL-ENGINE.md](APPROVAL-ENGINE.md) | [EMERGENCY-STOP.md](EMERGENCY-STOP.md)
