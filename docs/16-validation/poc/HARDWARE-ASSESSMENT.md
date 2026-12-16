# Hardware Assessment — Phase 0 Reference Machine

**Version:** 1.0.0 | **Status:** Measured | **Date:** 2026-12-16 | **Task:** `P00-T001`

---

## 1. Scope

This is the only machine that has been assessed so far. It is a **Tier 2** machine (it has a discrete GPU), assessed on a **Wayland** session. Two parts of the `P00-T001` matrix are still open: a Tier 1 CPU-only machine and an X11 session. Every value below came from commands run on this machine. None of it was copied from a specification sheet.

## 2. System

| Item | Measured Value |
| :--- | :--- |
| OS | Ubuntu 26.04.1 LTS, kernel 7.0.0-48-generic, x86_64 |
| Desktop | GNOME Shell 50.1, Wayland session |
| CPU | 12 logical threads (AMD Cezanne APU) |
| RAM | 14 GiB total; about 5 GB available during the assessment (desktop apps were running) |
| Swap | 4 GiB, close to full during the assessment |
| Disk | 468 GB NVMe, 50% used |
| dGPU | NVIDIA RTX 3050 Mobile, 4 GB VRAM, **nouveau** driver: no `nvidia-smi`, no CUDA |
| iGPU | AMD Cezanne (amdgpu), backlight device `amdgpu_bl2` |
| Audio | PipeWire 1.6.2, ALC294 codec |

## 3. Toolchain

| Tool | Status |
| :--- | :--- |
| Node.js / npm | 22.22.2 / 10.9.7 |
| Python | 3.14.4 (system). `uv` is not installed; the docs' preferred Python 3.12 pinned through `uv` is not available |
| Ollama | 0.40.22, installed per-user at `~/.local/opt/ollama`; inference runs on the RTX 3050 through Vulkan |
| git / docker | 2.53.0 / 29.1.3 (user is in the `docker` group) |
| **Missing** | `rustc`/`cargo`, `libwebkit2gtk-4.1-dev`, `ffmpeg`, `tesseract`, `playwright`, `gh`, `sqlite3` CLI, `xdotool`, `wmctrl`, `ydotool`, `pactl`, `brightnessctl` |

## 4. Implications

- **No Tauri yet.** Tauri builds are blocked: Rust and the WebKitGTK headers have to be installed with `sudo` (see [PHASE-00-REPORT](../phase-reports/PHASE-00-REPORT.md) §5).
- **Local LLM.** Local LLM inference can use the 4 GB of VRAM through Vulkan. Models of about 7B parameters and larger do not fit in VRAM, so `qwen2.5:3b` is the largest practical default.
- **Wayland limits.** Window management and closing apps are unavailable on Wayland. The platform adapter reports both as capabilities set to `false` (`DESKTOP-002`).
- **Brightness.** Brightness goes through logind's `SetBrightness`, so no root or `brightnessctl` is needed. Volume goes through `wpctl`.

## 5. Related Documents

- [PHASE-00-POC.md](../../14-roadmap/PHASE-00-POC.md) | [HARDWARE-REQUIREMENTS.md](../../13-deployment/HARDWARE-REQUIREMENTS.md) | [POC-BENCHMARK-REPORT.md](POC-BENCHMARK-REPORT.md)
