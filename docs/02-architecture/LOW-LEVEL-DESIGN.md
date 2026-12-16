# Low-Level Design (LLD) — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify core class contracts, module directory organization, dependency injection, tool execution interfaces, and database repository patterns for `apps/backend` and `apps/desktop`.

## 2. Backend Package & Module Structure

```text
apps/backend/src/jarvis/
├── main.py                    # FastAPI app factory, lifespan startup/shutdown, 127.0.0.1 bind
├── config.py                  # Pydantic BaseSettings, XDG paths, runtime bounds
├── core/
│   ├── container.py           # Typed ServiceContainer (DI graph)
│   ├── event_bus.py           # Typed async pub/sub EventBus
│   ├── errors.py              # JarvisError hierarchy mapped to API-ERROR-CATALOG
│   └── cancellation.py        # CancellationToken & EmergencyStop coordinator
├── db/
│   ├── engine.py              # Async SQLite + WAL + sqlite-vec connection manager
│   ├── migrations.py          # Forward versioned SQL migration runner
│   └── repositories/          # Typed repositories per entity group
├── security/
│   ├── auth.py                # Per-boot bearer token middleware
│   ├── path_guard.py          # Canonical path & symlink jail validator
│   ├── policy_engine.py       # Risk tier & scope policy evaluator
│   ├── approval_engine.py     # Async Future-backed approval queue
│   ├── keyring_client.py      # SecretStorage / Tauri keyring bridge
│   └── audit_logger.py        # Redacting append-only audit writer
├── ai/
│   ├── providers/             # LLMProviderAdapter (Ollama, OpenAI, Anthropic, Gemini)
│   ├── router.py              # ModelRouter + fallback chains + idle model TTL
│   ├── orchestrator.py        # Shared StateGraph agent runner
│   ├── agents/                # 17 AgentProfile definitions + scoped tool sets
│   └── tools/                 # ToolRegistry + typed BaseTool implementations
├── voice/                     # AudioCapture, WakeWord, VAD, WhisperSTT, Piper/Kokoro TTS
├── vision/                    # PortalCapture, OCR, VisionAnalyzer, AppExclusionGuard
├── memory/                    # 4-tier MemoryService, Chunker, HybridRAG (FTS5 + vec0)
├── desktop/                   # PlatformDesktopAdapter (Wayland, X11), SystemMonitor
├── developer/                 # RepoAnalyzer, Git/Docker tools, DevToolAdapters
├── automation/                # DAGExecutor, APScheduler wrapper, Triggers, Recovery
├── intelligence/              # RSS/API Fetcher, Deduplicator, Summarizer, Briefings
├── productivity/              # Tasks, Notes, Calendar, PDF Q&A, Focus routines
├── plugins/                   # PluginManager, Sandbox, MCPClientManager
└── api/                       # Versioned FastAPI routers (/api/v1/*) & WS Hub (/ws/v1/events)
```

## 3. Core Interface Contracts

### 3.1 Typed Tool Execution Contract
Every tool implements an abstract contract enforced by `ToolRegistry`:
- `name: str` (unique snake_case identifier)
- `description: str`
- `risk_tier: RiskTier` (`LOW | MEDIUM | HIGH | CRITICAL`)
- `default_policy: PolicyAction` (`ALLOW | ALLOW_IN_SCOPE | REQUIRE_APPROVAL | DENY`)
- `args_schema: type[BaseModel]` (Pydantic v2 strict model with `extra="forbid"`)
- `timeout_seconds: float`
- `async def execute(self, args: BaseModel, ctx: ToolExecutionContext) -> ToolResult`

### 3.2 Tool Invocation Pipeline
```mermaid
sequenceDiagram
    participant Agent as AgentOrchestrator
    participant Reg as ToolRegistry
    participant Guard as Path/Input Guard
    participant Pol as PolicyEngine
    participant App as ApprovalEngine
    participant Tool as Concrete Tool
    participant Audit as AuditLogger

    Agent->>Reg: invoke(tool_name, raw_args, ctx)
    Reg->>Reg: Validate raw_args via args_schema (strict)
    Reg->>Guard: Validate paths/executables/exclusions
    Guard-->>Reg: Pass or ERR_SEC_BOUNDARY
    Reg->>Pol: evaluate(tool, args, ctx)
    alt Policy == REQUIRE_APPROVAL
        Pol->>App: request_approval(summary, risk, diff_preview)
        App-->>Pol: Approved / Rejected / Timeout
    end
    Pol->>Tool: asyncio.wait_for(execute(), timeout)
    Tool-->>Reg: ToolResult (sanitized, bounded bytes)
    Reg->>Audit: record(actor, tool, risk, outcome, duration)
    Reg-->>Agent: ToolResult
```

### 3.3 Provider & Platform Adapters
- **`LLMProviderAdapter`:** `chat_stream()`, `chat_structured()`, `embed()`, `health_check()`, `unload_model()`.
- **`PlatformDesktopAdapter`:** `capabilities()`, `launch_app()`, `close_app()`, `list_windows()`, `focus_window()`, `capture_screenshot()`, `get_active_app()`, `set_volume()`, `set_brightness()`.
- **`DevToolAdapter`:** `tool_id`, `detect_capabilities()`, `execute_action()`, `fallback_strategy()`.

## 4. Security, Performance & Edge Cases

- **Single-Writer SQLite Queue:** Write repositories serialize transactions cleanly under WAL mode to eliminate `SQLITE_BUSY` under concurrent telemetry + chat + indexing writes.
- **Output Truncation:** Tool stdout/file outputs cap at configurable size (e.g., `64 KB` to LLM context) with full payload stored temporarily if user inspects it.
- **Edge Cases:** Cancelled approval requests clean up pending futures immediately; malformed LLM tool arguments trigger structured schema error feedback for retry (`max_retries=2`).

## 5. Related Documents

- [HIGH-LEVEL-DESIGN.md](HIGH-LEVEL-DESIGN.md) | [BACKEND-ARCHITECTURE.md](BACKEND-ARCHITECTURE.md) | [TOOL-CALLING.md](../03-ai/TOOL-CALLING.md) | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md)
