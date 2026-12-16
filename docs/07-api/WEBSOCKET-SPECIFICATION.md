# WebSocket Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the bidirectional WebSocket protocol (`ws://127.0.0.1:{port}/ws/v1/events`) for real-time AI token streaming, voice state & audio waveform metering, live system telemetry, workflow step progress, approval prompts, and Emergency Stop signals (`API-003`).

## 2. Connection & Authentication Handshake

1. Client connects to `ws://127.0.0.1:{port}/ws/v1/events`.
2. Client sends initial auth frame within `2.0 seconds` (avoids putting bearer token in query string logs):
   ```json
   { "type": "auth", "token": "<per_boot_session_token>", "client_window": "main" }
   ```
3. Server validates token (`SEC-008`), replies with `{"type": "auth.ok", "session_id": "..."}` or closes with `4001 Unauthorized`.

## 3. Subscription & Heartbeat Frames

- **Subscribe:** `{"type": "subscribe", "topics": ["chat.*", "voice.*", "approval.*", "system.*", "workflow.*", "security.*"]}`
- **Ping/Pong:** Server emits `ping` every `15s`; missed 2 consecutive pongs triggers clean disconnect and client exponential-backoff reconnect (`250ms` -> `5s` cap).
- **Client Commands:**
  - `{"type": "chat.cancel", "conversation_id": "..."}`
  - `{"type": "voice.barge_in"}` interrupts playback.
  - `{"type": "voice.stop"}` revokes listening immediately, including when REST request limits block release.
  - `{"type": "voice.indicator", "session_id": "<voice session>"}` acknowledges the visible microphone indicator. Only send while visible, within one second of requesting capture and every second thereafter. The first acknowledgement binds that session to this authenticated connection. Losing the connection or three seconds without renewal stops capture. A new capture always requires a new acknowledgement.
  - `{"type": "security.emergency_stop"}`

## 4. Backpressure & Ordering

- Each connection maintains a bounded `256`-item outbound queue (`PERF-009`).
- High-frequency ephemeral events (`voice.audio.level`, `system.metrics.updated`) drop oldest stale items under congestion; critical events (`approval.requested`, `security.emergency_stop`, `chat.stream.completed`) are never dropped.

## 5. Related Documents

- [EVENT-CATALOG.md](EVENT-CATALOG.md) | [EVENT-DRIVEN-ARCHITECTURE.md](../02-architecture/EVENT-DRIVEN-ARCHITECTURE.md) | [API-SECURITY.md](API-SECURITY.md)
