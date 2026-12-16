# Event Catalog — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Provide the canonical catalog of all **22 WebSocket / EventBus event types** used across JARVIS AI.

## 2. Canonical Event Catalog (22 Events)

| # | Event Topic | Producer | Priority / Queue Policy | Key Payload Fields |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `chat.stream.started` | AI Engine | Reliable | `conversation_id`, `message_id`, `model`, `agent_id` |
| 2 | `chat.stream.delta` | AI Engine | Reliable | `conversation_id`, `message_id`, `token_delta` |
| 3 | `chat.stream.completed` | AI Engine | Reliable | `conversation_id`, `message_id`, `prompt_tokens`, `completion_tokens`, `latency_ms` |
| 4 | `chat.stream.error` | AI Engine | Reliable | `conversation_id`, `error_code`, `message` |
| 5 | `chat.tool.started` | ToolRegistry | Reliable | `conversation_id`, `tool_name`, `risk_tier`, `args_redacted` |
| 6 | `chat.tool.finished` | ToolRegistry | Reliable | `conversation_id`, `tool_name`, `outcome`, `duration_ms` |
| 7 | `voice.wake_word.detected` | Voice Pipeline | Reliable | `wake_word`, `confidence`, `timestamp` |
| 8 | `voice.state.changed` | Voice Pipeline | Reliable | `state` (`idle`/`listening`/`transcribing`/`thinking`/`speaking`/`muted`) |
| 9 | `voice.audio.level` | Voice Pipeline | Ephemeral (droppable) | `rms_db`, `vad_speech_prob` |
| 10 | `voice.transcript.partial` | Faster Whisper | Ephemeral | `text`, `language` |
| 11 | `voice.transcript.final` | Faster Whisper | Reliable | `text`, `language`, `duration_ms` |
| 12 | `voice.tts.started` | Piper / Kokoro | Reliable | `profile_id`, `utterance_id` |
| 13 | `voice.tts.stopped` | Piper / Kokoro | Reliable | `utterance_id`, `reason` (`completed`/`barge_in`/`cancelled`) |
| 14 | `agent.handoff` | Orchestrator | Reliable | `from_agent`, `to_agent`, `reason`, `correlation_id` |
| 15 | `approval.requested` | ApprovalEngine | Reliable (Critical) | `approval_id`, `tool_name`, `risk_tier`, `action_summary`, `expires_at` |
| 16 | `approval.resolved` | ApprovalEngine | Reliable | `approval_id`, `status` (`approved`/`rejected`/`expired`/`cancelled`) |
| 17 | `system.metrics.updated` | SystemMonitor | Ephemeral (droppable) | `cpu_percent`, `ram_used_mb`, `gpu_percent`, `cpu_temp_c`, `battery_percent` |
| 18 | `system.alert.triggered` | SystemMonitor | Reliable | `alert_id`, `metric_name`, `severity`, `observed_value` |
| 19 | `workflow.run.updated` | AutomationEngine | Reliable | `run_id`, `workflow_id`, `status`, `finished_at` |
| 20 | `workflow.step.updated` | AutomationEngine | Reliable | `run_id`, `step_id`, `status`, `attempt` |
| 21 | `intel.sync.completed` | TechIntel | Reliable | `new_items_count`, `cve_alerts_count` |
| 22 | `security.emergency_stop` | EmergencyStop | Reliable (Critical) | `triggered_by`, `cancelled_tasks_count`, `timestamp` |

## 3. Related Documents

- [WEBSOCKET-SPECIFICATION.md](WEBSOCKET-SPECIFICATION.md) | [EVENT-DRIVEN-ARCHITECTURE.md](../02-architecture/EVENT-DRIVEN-ARCHITECTURE.md) | [TRIGGER-CATALOG.md](../10-automation/TRIGGER-CATALOG.md)
