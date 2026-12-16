# POC Benchmark Report — Phase 0

**Version:** 1.0.0 | **Status:** Measured | **Date:** 2026-12-16 | **Machine:** [HARDWARE-ASSESSMENT](HARDWARE-ASSESSMENT.md) (Tier 2, Wayland)

---

## 1. Vector + FTS Hybrid Search (`POC-02`, `MEMORY-009`, `PERF-010`)

Source: `.jarvis/poc/poc02.json`. Vectors are random with 768 dimensions; each query is a hybrid `vec0` KNN plus an FTS5 match.

| Vectors | Insert (s) | Hybrid p50 (ms) | Hybrid max (ms) | NumPy brute-force (ms) | Journal |
| ---: | ---: | ---: | ---: | ---: | :--- |
| 10,000 | 0.18 | 7.48 | 8.64 | 3.86 | `wal` |
| 100,000 | 1.76 | 71.83 | 75.91 | 14.45 | `wal` |

The NumPy brute-force scan was faster than `vec0` at both sizes on this machine. `vec0` remains the primary path because it avoids holding every vector in RAM. This finding is recorded for Phase 5 tuning.

## 2. Local LLM (`POC-05`, `AI-006`)

Source: `.jarvis/poc/poc05.json`. Ollama 0.40.22 ran on Vulkan (RTX 3050, 4 GB). Each model had 5 trials; the table shows medians.

| Model | Cold load (s) | TTFT (ms) | Tokens/s | Tool JSON valid | Tool choice correct | Loaded size (MB) | In VRAM (MB) |
| :--- | ---: | ---: | ---: | :---: | :---: | ---: | ---: |
| `qwen2.5:1.5b` | 7.43 | 219 | 56.5 | 5/5 | 5/5 | 1115 | 1115 |
| `qwen2.5:3b` | 2.55 | 137 | 30.0 | 5/5 | 5/5 | 2063 | 2063 |

The 1.5b model ran first, so its cold-load time includes initializing the Ollama runner.

## 3. Live Backend Stack (`PERF-001`, `PERF-002` — backend half only)

Source: `.jarvis/evidence/live-stack.json`, produced by `tests/integration/live_stack.py` against the real process, Ollama and the GNOME adapter.

| Metric | Value |
| :--- | :--- |
| Backend process start → `/ready` OK | 0.49 s |
| Backend RSS after the chat run | 87.2 MB |
| Chat (`qwen2.5:1.5b`, cold): first delta / total | 7.88 s / 12.49 s, with 1 tool round (`system.get_metrics`) |
| Keyring round trip | 20.8 ms |

The full `PERF-001` cold start (Tauri plus sidecar) cannot be measured until Tauri builds.

## 4. Observations

- **Load-average mislabeling.** In the live chat, `qwen2.5:1.5b` read the metric values correctly but mislabeled the load-average windows. The recommender picked 1.5b only because `hardware.vram_mb` was unset. With `hardware.vram_mb=4096` it picks `qwen2.5:3b`, the recommended Tier 2 default.

## 5. Related Documents

- [PERFORMANCE-TEST-PLAN.md](../../12-testing/PERFORMANCE-TEST-PLAN.md) | [POC-IMPLEMENTATION-REPORT.md](POC-IMPLEMENTATION-REPORT.md)
