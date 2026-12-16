# Agent Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the single-process, multi-role agent orchestration engine (`apps/backend/src/jarvis/ai/orchestrator.py`) coordinating all **17 specialized agent roles** via a typed AsyncIO state graph, explicit handoffs, scoped tool access, and deterministic verification loops (`AI-001`, `AI-012`, `ADR-005`).

## 2. Scope

- **In Scope:** Single-process orchestrator architecture, `AgentProfile` and `OrchestratorState` contracts, LangGraph / typed AsyncIO StateGraph execution lifecycle, handoff rules, bounded iteration/recursion guards, untrusted-data taint propagation, and cancellation.
- **Out of Scope:** Per-agent catalog definitions ([AGENT-REGISTRY.md](AGENT-REGISTRY.md)), tool implementations ([TOOL-REGISTRY.md](TOOL-REGISTRY.md)), and durable multi-step cron/DAG workflows (`workflows` / `workflow_runs`).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Backend & Concurrency** | [BACKEND-ARCHITECTURE.md](../02-architecture/BACKEND-ARCHITECTURE.md), [CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md) | Modular monolith single-process AsyncIO loop |
| **Technology Stack** | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) | LangGraph or typed AsyncIO StateGraph |
| **Events & UI** | [EVENT-CATALOG.md](../07-api/EVENT-CATALOG.md), [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | `agent.handoff`, `SCR-031`–`SCR-035` |
| **Security** | [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md), [EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md) | Untrusted tainting (`SEC-007`) and Emergency Stop (`SEC-011`) |

## 4. Component Responsibilities

### 4.1 Single-Process Shared Orchestration Engine
- **Zero Per-Agent Processes:** JARVIS AI does **not** spawn 17 separate LLM processes or OS daemons. All 17 agents are lightweight, immutable `AgentProfile` configurations (system prompt, scoped tool IDs, max risk tier, preferred capability) executed by one shared `AgentOrchestrator` coroutine engine inside the FastAPI process.
- **Shared Model Pool:** Agents share `ModelRouter` and `LLMProviderAdapter` instances, minimizing RAM/VRAM footprint (`PERF-002`, `PERF-008`).

### 4.2 `OrchestratorState` & Graph Nodes
- **`SupervisorNode` (`supervisor_agent`):** Entry router classifying intent (`chat`, `voice`, `vision`, `dev`, `desktop`, `memory`, `workflow`, etc.). Simple conversational queries short-circuit directly to `conversation_agent` (1 LLM call); complex multi-domain requests delegate to `planner_agent`.
- **`PlannerNode` (`planner_agent`):** Produces a bounded structured `ExecutionPlan` (max `6` steps) assigning specialist agents.
- **`SpecialistNode`:** Executes the assigned specialist role with ONLY its allowlisted `scoped_tools` and `max_risk_tier` ceiling enforced by `ToolRegistry`.
- **`VerificationNode` (`verification_agent`):** Validates post-conditions for mutating, coding, or multi-step plans (e.g., verifying diff syntax, test pass status, or schema integrity) before returning final synthesis.

### 4.3 Security Tainting & Handoff Tracking
- Every handoff emits `agent.handoff` (`from_agent`, `to_agent`, `reason`, `correlation_id`) to `EventBus` for live visualization in `SCR-033` and `SCR-035`.
- **Untrusted Context Taint (`SEC-007`):** If any step ingests external untrusted data (web page, RSS item, email body, OCR text, MCP tool output), `OrchestratorState.untrusted_taint = True` propagates across all subsequent handoffs in that turn, automatically stripping `High`/`Critical` tools or forcing `ApprovalEngine` review.

## 5. Data Flow

```mermaid
flowchart LR
    Input["User Turn / Voice / Trigger"] --> Sup["supervisor_agent\n(Intent Router)"]
    Sup -- "Simple Q&A" --> Conv["conversation_agent"]
    Sup -- "Multi-Step Goal" --> Plan["planner_agent\n(Bounded Plan <= 6 steps)"]
    Sup -- "Direct Domain Match" --> Spec["Specialist Agent\n(Scoped Tools Only)"]
    Plan --> Spec
    Spec --> ToolGate["ToolRegistry + PolicyEngine + ApprovalEngine"]
    ToolGate --> Spec
    Spec -- "Mutating / Code / Plan End" --> Ver["verification_agent"]
    Ver -- "Pass" --> Synth["Final Grounded Response"]
    Ver -- "Needs Fix (<=2 retries)" --> Spec
    Conv --> Synth
```

## 6. Error Handling

- **Bounded Loop Guards:** Enforces `max_handoffs = 6`, `max_tool_calls_per_turn = 12`, and `max_verification_retries = 2` to guarantee termination on weak local models.
- **Specialist Failure Recovery:** If a specialist agent hits a non-recoverable policy block (`ERR_SEC_POLICY_DENIED`) or missing tool capability (`ERR_OS_CAPABILITY_UNSUPPORTED`), control returns to `supervisor_agent` to explain the constraint honestly rather than retrying endlessly.
- **Graceful Cancellation:** Checking `cancel_token.is_cancelled()` at every node transition and tool boundary guarantees `< 200 ms` unwind on user stop or Emergency Stop (`SEC-010`, `SEC-011`).

## 7. Security & Performance Considerations

- **Least-Privilege Tool Scoping:** An agent can never invoke a tool outside its `AgentProfile.allowed_tools` set—even if prompt text instructs it to (`SEC-002`, `SEC-007`).
- **Fast-Path Latency:** Direct routing from `supervisor_agent` to `conversation_agent` or a single deterministic specialist avoids unnecessary planner LLM calls, keeping interactive latency low (`PERF-007`).
- **Audit Traceability:** `correlation_id` binds `messages`, `agent.handoff`, `approval_requests`, and `audit_logs` end-to-end (`SCR-033`, `SCR-079`).

## 8. Edge Cases

- **Mid-Turn Approval Expiration:** When `ApprovalEngine` pauses a specialist for `High`/`Critical` approval (`SCR-090`) and the `120s` interactive TTL expires, the graph transitions cleanly to a cancelled/timed-out synthesis explaining the pending action was not executed (`fail-closed`).
- **Handoff Loop (`A -> B -> A`):** Cycle detector rejects duplicate `(agent_id, step_intent)` transitions and forces synthesis with current findings.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-AI-01`, `AC-AI-03`, `AC-SEC-02` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** Deterministic graph-transition unit tests (`TEST-001`), multi-agent trace verification (`SCR-033`), and prompt-injection taint propagation tests (`TEST-004`, `TEST-005`) in [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md).

## 10. Related Documents

- [AGENT-REGISTRY.md](AGENT-REGISTRY.md) | [AI-ENGINE.md](AI-ENGINE.md) | [TOOL-CALLING.md](TOOL-CALLING.md) | [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md) | [CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md)
