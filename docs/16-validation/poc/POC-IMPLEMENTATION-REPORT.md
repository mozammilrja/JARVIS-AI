# POC Implementation Report — Phase 0

**Version:** 1.0.0 | **Status:** Partial (4 of 7 gates resolved) | **Date:** 2026-12-16

---

## 1. Summary

| POC | Question | What Was Built | Outcome |
| :--- | :--- | :--- | :--- |
| `POC-01` | Tauri orb + sidecar | Backend half only: `jarvis.main` binds a random `127.0.0.1` port, takes a per-boot token over stdin or a 0600 file, and exposes `/ready` | **Blocked**: no Rust/WebKitGTK |
| `POC-02` | `sqlite-vec` + FTS5 hybrid | `spikes/poc02_sqlite_vec.py` | **Go** |
| `POC-03` | Wayland portals / AT-SPI | Probes over D-Bus (`gdbus`/`busctl`) | **Go-with-fallback** |
| `POC-04` | Voice latency | Not run | **Blocked**: voice stack and `ffmpeg` not installed |
| `POC-05` | Local LLM latency / tool calls | `spikes/poc05_ollama_bench.py` | **Go** (`qwen2.5:3b` default for Tier 2) |
| `POC-06` | `libsecret` from Rust + Python | Python `SecretStorage` round trip | **Go (Python)**; Rust half blocked |
| `POC-07` | Developer CLI capabilities | `--version`/`--help` snapshots | **Go** |

## 2. Details

- **POC-02.**
  - `sqlite-vec` loads under system Python 3.14.4 with SQLite 3.46.1.
  - The run checked WAL mode, an FTS5 `unicode61 remove_diacritics 2` index with Hindi text, and a `vec0` KNN merged with FTS rank.
  - The porter tokenizer was rejected because it does not match Devanagari text. The migration uses `unicode61` instead (`0002_indexes_fts.sql`).
- **POC-03.**
  - Portal versions found: Screenshot v2, ScreenCast v5 (all source types), RemoteDesktop v2, GlobalShortcuts v1, Notification v1.
  - The AT-SPI bus is present. `org.gnome.Shell.Eval` is denied, as expected.
  - Without xdotool or wmctrl there is no active-window or window-management path on Wayland. This is the fallback: the capabilities are reported as unavailable instead of being emulated.
- **POC-05.**
  - Both models emitted valid, correct tool-call JSON in 5 of 5 trials.
  - `llama3.1:8b` and `qwen2.5:7b` were not run because they exceed 4 GB of VRAM. Running them on CPU at about 5 GB of free RAM would cause swapping.
- **POC-06.**
  - The keyring collection is unlocked. A write, read and delete round trip took 20.8 ms.
  - Wired into the backend as `security/keyring.py`.
- **POC-07.** Snapshots exist for `claude`, `codex`, `cursor`, `code`, `antigravity`, `agy`, `git` and `docker`.

## 3. Evidence

All raw outputs are committed under `.jarvis/poc/`. Each table row matches one file there. See [POC-BENCHMARK-REPORT.md](POC-BENCHMARK-REPORT.md) for the numbers.

## 4. Related Documents

- [PHASE-00-POC.md](../../14-roadmap/PHASE-00-POC.md) | [PHASE-00-REPORT.md](../phase-reports/PHASE-00-REPORT.md) | [HARDWARE-ASSESSMENT.md](HARDWARE-ASSESSMENT.md)
