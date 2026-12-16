# Workflow Schema — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the canonical Pydantic-validated JSON DAG schema stored in `workflow_versions.dag_json` and `workflow_versions.trigger_config_json` (`AUTO-001`, `AUTO-002`, `AUTO-011`).

## 2. Canonical DAG Schema

```json
{
  "schema_version": "1.0",
  "nodes": [
    {
      "id": "step_fetch_intel",
      "type": "tool_call",
      "tool_name": "intel_sync",
      "args": { "categories": ["ai", "cybersecurity"] },
      "timeout_seconds": 30,
      "retry_policy": { "max_attempts": 3, "backoff_base_sec": 2.0, "max_backoff_sec": 30.0 },
      "on_error": "fail"
    },
    {
      "id": "step_gate",
      "type": "approval",
      "summary": "Send compiled briefing email?",
      "timeout_seconds": 3600
    }
  ],
  "edges": [
    { "from": "step_fetch_intel", "to": "step_gate", "condition": "output.new_items > 0" }
  ]
}
```

## 3. Supported Node Types & Validation Rules

| Node Type | Purpose | Security / Structural Constraints |
| :--- | :--- | :--- |
| `tool_call` | Invokes a registered `ToolRegistry` tool | Tool must exist; args validated against tool schema (`SEC-002`) |
| `agent_task` | Runs a scoped agent prompt with structured output | Bounded token budget; untrusted outputs isolated (`SEC-007`) |
| `condition` | Evaluates safe AST boolean expression on prior outputs | No Python `eval()`; uses restricted expression evaluator |
| `parallel` | Fans out independent child step lists (`max=3`) | Bounded semaphore (`AUTO-010`) |
| `approval` | Pauses run for explicit user decision (`AUTO-006`) | Cannot be auto-bypassed by variables |
| `delay` | Non-blocking async sleep (`max 24h`) | Persisted resume timestamp |

- **Acyclicity Check:** Graph validator runs topological sort (`Kahn's algorithm`) at save time and rejects any cycle (`ERR_VAL_INVALID_INPUT`).

## 4. Related Documents

- [AUTOMATION-ENGINE.md](AUTOMATION-ENGINE.md) | [WORKFLOW-STATE-MACHINE.md](WORKFLOW-STATE-MACHINE.md) | [TOOL-REGISTRY.md](../03-ai/TOOL-REGISTRY.md)
