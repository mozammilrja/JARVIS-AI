# Use Cases — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Detail concrete end-to-end operational scenarios, preconditions, actor flows, approval boundaries, and failure recoveries.

## 2. Core Use Cases

### UC-001: Voice-Activated Debugging with Vision & Developer Agent
- **Actor:** Aarav (Developer) | **Modules:** Voice, Vision, Developer, Security
- **Preconditions:** JARVIS running on Ubuntu 24.04 GNOME; Ollama + Faster Whisper loaded; project workspace approved.
- **Main Flow:**
  1. User presses Push-to-Talk (`Ctrl+Space`) or says "Hey JARVIS, why is my Docker build failing on screen?"
  2. `VoiceAgent` records speech via PipeWire + Silero VAD, transcribes with Faster Whisper, emits `voice.transcript.final`.
  3. `SupervisorAgent` invokes `VisionAgent` (requests Wayland ScreenCast/Screenshot portal consent if not granted; checks sensitive app exclusion list).
  4. `VisionAgent` extracts error trace via OCR / local vision model and passes context to `DeveloperAgent`.
  5. `DeveloperAgent` inspects `Dockerfile` and `docker compose logs` via read-only tools (`Low` risk, `Allow`), identifies missing dependency, and proposes a patch + `docker compose build` command.
  6. Applying the file patch or running build requests user confirmation via `ApprovalEngine` (`Medium`/`High` risk).
- **Failure / Edge Cases:** Portal permission denied -> falls back to asking user to paste log or attach image manually; excluded app focused -> capture blocked with privacy notice.

### UC-002: Automated Morning Tech & Personal Briefing
- **Actor:** Maya / Rohan | **Modules:** Automation, Tech Intelligence, Productivity, Voice
- **Preconditions:** `APScheduler` morning trigger at `08:30` local time; RSS/official sources configured.
- **Main Flow:**
  1. Scheduler fires `workflow_run` for Morning Briefing template.
  2. `TechIntelAgent` fetches updated RSS/GitHub/CVE feeds (respecting rate limits & ETags), deduplicates, and summarizes top items.
  3. `PersonalAgent` reads today's local tasks, reminders, and optional calendar events.
  4. `SystemAgent` adds overnight resource/disk health alerts.
  5. Briefing renders in Dashboard (`SCR-008`) and optionally speaks concise summary via Piper/Kokoro TTS.
- **Failure / Edge Cases:** Offline state -> skips network feed fetch, clearly marks briefing `"Offline — cached intelligence + local tasks only"`.

### UC-003: Destructive File Cleanup with Approval & Emergency Stop
- **Actor:** User | **Modules:** File Agent, Approval Engine, Audit Log, Emergency Stop
- **Flow:**
  1. User asks JARVIS to clean build artifacts older than 30 days inside `/home/user/projects`.
  2. `FileAgent` validates root boundary (`SEC-004`), checks symlinks, lists matched directories (`Low` risk read).
  3. Deletion request enters `ApprovalEngine` (`High` risk) presenting exact file count, size, and paths in `SCR-090` / `SCR-078`.
  4. User clicks Approve (or triggers `Ctrl+Shift+Escape` Emergency Stop to abort immediately).
  5. Execution logs immutable audit entry (`SEC-012`) without leaking unrelated path secrets.

### UC-004: Cloud LLM Escalation with Sensitive Data Guard
- **Actor:** Aarav | **Modules:** AI Engine, Security, Privacy
- **Flow:**
  1. User selects a complex architecture refactor and requests Claude/OpenAI reasoning.
  2. `SecurityAgent` scans outbound payload for `.env` keys, tokens, and excluded sensitive memories.
  3. Because payload leaves localhost, `ApprovalEngine` prompts user consent (`SCR-090`) showing provider, redacted preview, and estimated token cost (`SEC-005`).
  4. User approves once or for session; response streams back and logs token usage (`AI-016`).

```mermaid
sequenceDiagram
    participant U as User
    participant UI as Tauri UI
    participant Orch as Supervisor / Agents
    participant Sec as Policy & Approval Engine
    participant Tool as Typed Tool Registry
    U->>UI: "Clean old Docker images & summarize errors"
    UI->>Orch: POST /api/v1/chat/messages
    Orch->>Sec: Evaluate tool docker_prune (Risk: HIGH)
    Sec-->>UI: WS approval.requested (SCR-090)
    U->>UI: Click Approve
    UI->>Sec: POST /api/v1/approvals/{id}/decision
    Sec->>Tool: Execute validated docker_prune
    Tool-->>Orch: Structured result
    Orch-->>UI: Streamed final answer + audit record
```

## 3. Related Documents

- [PRD.md](PRD.md) | [USER-STORIES.md](USER-STORIES.md) | [USER-FLOWS.md](../08-ui-ux/USER-FLOWS.md) | [APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md)
