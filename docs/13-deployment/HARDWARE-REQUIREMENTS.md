# Hardware Requirements & Sizing Guide — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define minimum, recommended, and high-performance hardware specifications, RAM/VRAM memory budgets, storage sizing, and audio/GPU configurations for running JARVIS AI reliably on **Ubuntu 24.04 LTS**.

---

## 2. Scope

- **In Scope:**
  - CPU, RAM, GPU/VRAM, storage, and audio hardware tiers for desktop end users and developers.
  - Component-level idle vs. active memory budgets aligned with `PERF-002` (`< 300 MB` idle RSS excl. AI models) and `PERF-008` (on-demand model loading).
  - Recommended local model profiles (LLM, VLM, embeddings, STT, TTS, OCR) per hardware tier.
- **Out of Scope:**
  - Multi-node cluster or server hosting (JARVIS AI is a single-workstation local-first desktop app per [ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md)).

---

## 3. Dependencies

| Dependency | Relevance | Reference |
| :--- | :--- | :--- |
| **Non-Functional Requirements** | Idle RAM `< 300 MB` (`PERF-002`), idle CPU `< 2%` (`PERF-003`), cold boot `< 3.0s` (`PERF-001`) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) |
| **Technology Stack** | Tauri 2, FastAPI, Ollama, `Faster Whisper`, `Piper`, `Kokoro`, `RapidOCR` | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) |
| **Local-First & Hybrid AI** | Local CPU/GPU model defaults vs. optional cloud offload | [ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md), [ADR-004](../15-decisions/ADR-004-HYBRID-AI.md) |

---

## 4. Hardware Tiers & Sizing Matrices

### 4.1 Workstation Hardware Tiers

| Dimension | Tier 1 — Minimum (CPU-Only) | Tier 2 — Recommended (Laptop / Desktop) | Tier 3 — Performance (GPU Workstation) |
| :--- | :--- | :--- | :--- |
| **Architecture** | `x86_64` (`amd64`) with AVX2 | `x86_64` (`amd64`) with AVX2 / AVX-512 | `x86_64` (`amd64`) with AVX2+ |
| **CPU** | 4 cores / 8 threads (`>= 2.0 GHz`) | 8 cores / 16 threads (e.g., Ryzen 7 / Core i7) | 12+ cores / 24+ threads |
| **System RAM** | 8 GB (with 4 GB swap / zram) | 16 GB – 32 GB DDR4/DDR5 | 32 GB – 64 GB DDR5 |
| **GPU / VRAM** | Integrated GPU (CPU inference only) | NVIDIA RTX 3060 / 4060 (8 GB VRAM) or AMD RDNA3 | NVIDIA RTX 3090 / 4080 / 4090 (16–24 GB VRAM) |
| **Storage (Free)** | 15 GB SSD | 40 GB NVMe SSD | 80+ GB NVMe SSD |
| **Audio Input** | Built-in or USB mic (`16 kHz` capable) | Noise-cancelling USB/headset mic + PipeWire | Studio/array mic + dedicated DAC/PipeWire |
| **Display** | `1024x700` minimum (`UI-006`) | `1920x1080` or HiDPI Wayland/X11 | Dual/4K multi-monitor |

### 4.2 Recommended AI Model Profiles by Tier

| Subsystem | Tier 1 (8 GB RAM, CPU) | Tier 2 (16–32 GB RAM, 8 GB VRAM) | Tier 3 (32+ GB RAM, 16–24 GB VRAM) |
| :--- | :--- | :--- | :--- |
| **Chat / Tool LLM** | `qwen2.5:3b` (`Q4_K_M`, ~2.1 GB) or Cloud Hybrid | `qwen2.5:7b` / `llama3.1:8b` (`Q4_K_M`, ~5.2 GB) | `qwen2.5:14b`–`32b` (`Q4_K_M`, ~9–20 GB) |
| **Embeddings** | `nomic-embed-text` (~275 MB) | `nomic-embed-text` (~275 MB) | `nomic-embed-text` or `bge-m3` (~1.2 GB) |
| **Vision (VLM)** | On-demand `moondream` (~1.7 GB) or OCR-only | `qwen2.5vl:7b` (~6.0 GB) | `qwen2.5vl:7b` / `llama3.2-vision:11b` |
| **Wake / VAD** | `openWakeWord` + `Silero VAD` (CPU ONNX, ~50 MB) | `openWakeWord` + `Silero VAD` (CPU ONNX) | `openWakeWord` + `Silero VAD` (CPU ONNX) |
| **STT** | `Faster Whisper` `tiny` / `base` (`int8` CPU) | `Faster Whisper` `small` (`int8` CPU or `fp16` CUDA) | `Faster Whisper` `medium` / `large-v3-turbo` (CUDA) |
| **TTS** | `Piper` (`en_US` / `hi_IN`, ~80 MB) | `Piper` + optional `Kokoro` (~350 MB) | `Kokoro` + `Piper` multi-locale |
| **OCR** | `Tesseract` + `RapidOCR` (ONNX CPU) | `RapidOCR` (ONNX) + `Tesseract` | `RapidOCR` + Vision LLM |

### 4.3 Memory Footprint Budget & Lifecycle

```mermaid
flowchart TB
    subgraph IdleBudget["Always-Resident Idle Core (< 300 MB RSS Target — PERF-002)"]
        Tauri["Tauri 2 + WebKitGTK UI\n~70–95 MB"]
        FastAPI["Python 3.12 FastAPI + SQLite + APScheduler\n~110–145 MB"]
        WakeVAD["openWakeWord + Silero VAD (when mic armed)\n~40–55 MB"]
    end

    subgraph OnDemand["On-Demand Loaded Models (Unloaded after Idle TTL — PERF-008)"]
        STT["Faster Whisper\n~350 MB – 1.5 GB"]
        TTS["Piper / Kokoro\n~80 MB – 400 MB"]
        OCR["RapidOCR / Tesseract\n~120 MB – 300 MB"]
        LLM["Ollama LLM / VLM / Embed\n~300 MB – 20 GB (separate daemon)"]
    end

    FastAPI -->|"Lazy load on request"| STT & TTS & OCR & LLM
    FastAPI -->|"Idle TTL expiry -> gc.collect() / keep_alive=0"| OnDemand
```

### 4.4 Storage Allocation Breakdown

| Path / Component | Size Range | Notes |
| :--- | :--- | :--- |
| Application binaries & Python runtime (`/usr/lib/jarvis-ai` or AppImage) | `450 MB – 1.2 GB` | Includes Tauri binary, frontend assets, Python 3.12 + PyTorch-free ONNX deps |
| Voice & OCR models (`~/.local/share/jarvis-ai/models/`) | `400 MB – 2.5 GB` | `openWakeWord`, `Silero VAD`, `Faster Whisper`, `Piper`/`Kokoro`, `RapidOCR` |
| Ollama weights (`/usr/share/ollama/.ollama/models` or `~/.ollama/models`) | `3 GB – 35 GB` | Scales with selected quantized LLM/VLM models |
| SQLite DB + FTS5 + `sqlite-vec` (`~/.local/share/jarvis-ai/jarvis.db`) | `50 MB – 5 GB` | Depends on document RAG corpus size and screenshot/audit retention |
| Pre-migration & manual snapshots (`~/.local/share/jarvis-ai/backups/`) | `100 MB – 10 GB` | Rotated per retention policy ([BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md)) |

---

## 5. Security & Performance Notes

- **VRAM/RAM Guardrails (`PERF-008`, `PERF-009`):** `ModelLifecycleManager` queries `psutil.virtual_memory()` (and `nvidia-smi` / Ollama `/api/ps` when present) before loading heavy STT/VLM models, refusing concurrent model loads that would push available memory below a `1.5 GB` safety floor.
- **No Swap-Thrashing Cryptographic Material:** Never swap-disable the entire system indiscriminately, but ensure sensitive ephemeral session tokens live solely in locked/non-persisted process RAM (`SEC-006`, `SEC-008`).
- **Thermal & Battery Policy (`PERF-003`):** On laptops running on battery power (`psutil.sensors_battery()`), background RAG file indexing and non-urgent intelligence jobs throttle worker concurrency (`PERF-009`) and shorten Ollama `keep_alive` (`60s` vs `300s` on AC).
- **Local-First Offline Capability (`ADR-001`):** Tier 1 systems unable to run 7B+ local models comfortably can use `qwen2.5:3b` offline and optionally invoke cloud providers only when explicit user approval / routing rules permit ([ADR-004](../15-decisions/ADR-004-HYBRID-AI.md)).

---

## 6. Edge Cases

| Edge Case | Risk | Handling |
| :--- | :--- | :--- |
| **8 GB RAM + Browser/IDE Open Simultaneously** | Linux OOM killer terminates `ollama` or `jarvis-ai` | Onboarding Wizard (`SCR-002`) detects `< 10 GB` total RAM, recommends `qwen2.5:3b` + `whisper:tiny`, and configures aggressive `60s` model idle unload. |
| **NVIDIA Driver Mismatch (`nvidia-smi` fails after kernel update)** | Ollama silently falls back to slow CPU inference | Startup hardware probe (`SCR-002` / `SCR-086`) checks CUDA availability vs `ollama ps` processor split and surfaces a diagnostic warning. |
| **Bluetooth Headset HFP/HSP Profile Switch** | Audio playback quality drops when mic activates for wake-word | Document PipeWire profile behavior; recommend wired/USB mic for continuous wake-word listening and Push-to-Talk (`Ctrl+Space`) for Bluetooth headsets. |
| **Insufficient Free Disk (`< 2 GB`)** | Ollama model pulls or pre-migration SQLite backups fail mid-write | Pre-flight disk check blocks model downloads and update snapshots with `ERR_INSUFFICIENT_STORAGE` before touching live data. |
| **Developer Workstation Compiling Rust + Running LLMs** | `cargo build` + 7B LLM exhausts 16 GB RAM | Set `CARGO_BUILD_JOBS` or pause Ollama (`ollama stop <model>`) before release Tauri builds. |

---

## 7. Related Documents

- [LOCAL-DEVELOPMENT.md](LOCAL-DEVELOPMENT.md) | [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md) | [UPDATE-STRATEGY.md](UPDATE-STRATEGY.md) | [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) | [ADR-001-LOCAL-FIRST.md](../15-decisions/ADR-001-LOCAL-FIRST.md) | [ADR-004-HYBRID-AI.md](../15-decisions/ADR-004-HYBRID-AI.md)
