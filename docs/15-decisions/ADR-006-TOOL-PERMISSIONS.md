# ADR-006: Typed Tool Registry & Risk-Tiered Approval Engine

**Version:** 1.0.0 | **Status:** Accepted | **Date:** 2026-12-16

---

## 1. Context

JARVIS AI bridges natural language LLMs with real desktop actions: file management, application control, Git/Docker commands, GUI automation, email drafts, and workflow execution. Giving an LLM raw shell execution (`bash -c`) exposes the workstation to catastrophic errors and prompt injection attacks.

## 2. Alternatives Considered

- **Unrestricted Shell / Code Interpreter:** Flexible, but impossible to constrain against `rm -rf`, credential theft (`~/.ssh`, `~/.aws`), or indirect prompt injection from web/RSS/PDF content.
- **Binary Allow/Deny Static List:** Safer, but blocks legitimate high-impact tasks (e.g., `git commit`, deleting stale build folders, Docker prune) that users actually want with confirmation.
- **Typed Tool Registry + 4-Tier Risk Classification + Interactive Approval Engine:** Every capability is an explicit Python tool with a Pydantic input schema, path/executable validation, risk tier (`Low`, `Medium`, `High`, `Critical`), and default policy (`Allow`, `Allow within approved scope`, `Require approval`, `Deny`).

## 3. Selected Approach

Mandate **Typed Tool Execution with Risk-Tiered Approval Gates (`ADR-006`)**. Raw shell execution is permanently disabled for LLM agents.

## 4. Rationale

- Neutralizes command injection (`SEC-003`) via parameterized `subprocess.exec` (`shell=False`) and explicit argument schemas.
- Neutralizes indirect prompt injection (`SEC-007`) because untrusted content (web pages, RSS, emails, MCP tool responses) can never elevate a tool's policy or bypass `ApprovalEngine`.
- Provides transparent human-in-the-loop control (`SCR-090` Approval Overlay, `SCR-078` Approvals Queue) plus full auditability (`SEC-012`).

## 5. Trade-offs & Risks

- **Trade-off:** Adding new system capabilities requires authoring a typed tool wrapper rather than letting the LLM improvise arbitrary shell one-liners.
- **Mitigation:** Provide a rich set of composable, well-scoped tools (`TOOL-REGISTRY.md`) plus an explicit "Approved Terminal Command Template" tool for vetted developer workflows (`DEV-014`).

## 6. Future Migration Strategy

Plugin and MCP tools (`MCP-ARCHITECTURE.md`) plug directly into `ToolRegistry` with mandatory JSON-schema inspection and `High` default risk tier until user-trusted.

## 7. Related Documents

- [SECURITY-ARCHITECTURE.md](../09-security/SECURITY-ARCHITECTURE.md) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | [APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md) | [TOOL-REGISTRY.md](../03-ai/TOOL-REGISTRY.md)
