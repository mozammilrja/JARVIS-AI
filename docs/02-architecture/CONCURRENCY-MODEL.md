# Concurrency Model — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define safe AsyncIO, thread pool, SQLite write serialization, and bounded worker execution patterns so JARVIS AI handles simultaneous voice, streaming chat, system telemetry, and background indexing without UI lag or deadlocks (`PERF-003`, `PERF-009`).

## 2. Execution Lanes

```mermaid
flowchart LR
    Loop["FastAPI AsyncIO Event Loop\n(REST, WebSocket, Orchestrator, EventBus)"]
    Loop -->|"Async HTTPX"| Ollama["Ollama / Cloud APIs"]
    Loop -->|"Async Pipe"| Subproc["Bounded Subprocesses (Git/Docker/Tests)"]
    Loop -->|"Single-Writer Queue"| DBWriter["SQLite WAL Writer Thread"]
    Loop -->|"Bounded ThreadPool (max=2)"| CPU["Faster Whisper / OCR / Embeddings / PDF Parse"]
    AudioThread["Dedicated Realtime Audio Thread\n(PipeWire + openWakeWord + Silero VAD)"] -->|"Thread-safe Queue"| Loop
```

## 3. Concurrency Guardrails

| Workload | Executor / Mechanism | Bound / Limit | Idle Behavior |
| :--- | :--- | :--- | :--- |
| **HTTP / WS / Agent Orchestration** | Main Python AsyncIO loop | Non-blocking I/O only | Near-0% CPU |
| **Audio Capture & Wake Word** | Dedicated lightweight audio callback thread | 1 thread; 16 kHz PCM ring buffer | Paused unless opt-in or PTT active |
| **STT / TTS / OCR / Document Indexing** | `ThreadPoolExecutor(max_workers=2)` | Queue max `32` tasks; priority: Voice > Chat > Background Index | Models unload after TTL (`PERF-008`) |
| **SQLite Writes** | Dedicated async write lock / single writer task | `busy_timeout = 5000 ms`, WAL mode | Concurrent readers unhindered |
| **Workflow DAG Execution** | `asyncio.Semaphore` | Global max `4` concurrent runs; max `3` parallel nodes/run (`AUTO-010`) | Zero threads when idle |

## 4. Cancellation & Timeouts

- Every user chat turn, tool call, and workflow run carries an `asyncio.Task` + `CancellationToken`.
- Barge-in (`VOICE-008`), user Stop button, or Emergency Stop (`SEC-011`) calls `.cancel()` and sends `SIGTERM` -> `SIGKILL` (after 2s grace) to any active tool subprocess group.

## 5. Related Documents

- [BACKEND-ARCHITECTURE.md](BACKEND-ARCHITECTURE.md) | [DATABASE-ARCHITECTURE.md](../06-database/DATABASE-ARCHITECTURE.md) | [EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md)
