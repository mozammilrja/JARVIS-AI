# Event-Driven Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the internal asynchronous `EventBus` and WebSocket event forwarding model decoupling JARVIS AI modules while providing real-time streaming updates to the UI and automation triggers.

## 2. Event Bus Architecture

```mermaid
flowchart LR
    Producers["Producers\nVoice | Agents | SystemMonitor | Scheduler | ApprovalEngine | Intel"] --> Bus["In-Process Async EventBus\n(Topic Pub/Sub + Bounded Queues)"]
    Bus --> Sub1["WebSocket Hub (/ws/v1/events)\n-> React UI & Orb"]
    Bus --> Sub2["Automation Trigger Listener\n-> Event-Based Workflows"]
    Bus --> Sub3["Audit & Telemetry Subscribers\n-> SQLite Batch Writer"]
    Bus --> Sub4["Emergency Stop Broadcaster\n-> Immediate Task Cancellation"]
```

## 3. Event Envelope & Delivery Guarantees

Every internal and external event shares a canonical schema (`EVENT-CATALOG.md`):
```json
{
  "event_id": "uuid-v7",
  "topic": "voice.state.changed",
  "timestamp": "2026-12-16T11:00:00Z",
  "correlation_id": "req-123",
  "source_module": "voice",
  "payload": {}
}
```
- **Delivery Semantics:** At-most-once best-effort for high-frequency telemetry (`system.metrics.updated`, `voice.audio.level`); reliable persisted-state backing for critical lifecycle events (`approval.requested`, `workflow.run.updated`, `security.emergency_stop`).
- **Backpressure:** Each WebSocket client and event subscriber uses a bounded `asyncio.Queue(maxsize=256)`. High-frequency audio/telemetry frames drop oldest stale frames when full (`PERF-009`), while critical approval/error events never drop silently.

## 4. Core Topic Namespaces

- `chat.*` (`chat.stream.delta`, `chat.stream.completed`, `chat.tool.started`, `chat.tool.finished`)
- `voice.*` (`voice.wake_word.detected`, `voice.state.changed`, `voice.audio.level`, `voice.transcript.partial`, `voice.transcript.final`)
- `agent.*` (`agent.handoff`, `agent.step.updated`, `agent.verification.result`)
- `approval.*` (`approval.requested`, `approval.resolved`, `approval.expired`)
- `system.*` (`system.metrics.updated`, `system.alert.triggered`)
- `workflow.*` (`workflow.run.started`, `workflow.step.updated`, `workflow.run.completed`)
- `security.*` (`security.emergency_stop`, `security.policy.blocked`)

## 5. Related Documents

- [WEBSOCKET-SPECIFICATION.md](../07-api/WEBSOCKET-SPECIFICATION.md) | [EVENT-CATALOG.md](../07-api/EVENT-CATALOG.md) | [TRIGGER-CATALOG.md](../10-automation/TRIGGER-CATALOG.md)
