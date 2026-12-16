# Floating Voice Orb & Overlay — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the dedicated floating JARVIS Voice Orb window (`SCR-087`) providing ambient state feedback, real-time audio waveform, visible mic recording indicator (`VOICE-015`), instant barge-in/mute, and compact transcript bubbles (`UI-002`).

## 2. Visual State Machine

| Voice State | Orb Ring Color & Animation | Mic Indicator | User Controls |
| :--- | :--- | :--- | :--- |
| `idle` (PTT mode) | Dim slate-cyan static ring | Off (Gray) | Click/hotkey to speak |
| `wake_armed` (Opt-in continuous) | Soft breathing cyan pulse | Armed (`WAKE` badge) | Toggle mute / disable continuous |
| `listening` | Bright cyan active radial waveform | **ACTIVE RED/CYAN LED** | Stop / Cancel / Barge-in |
| `transcribing` / `thinking` | Rotating dual-arc blue spinner | Processing | Cancel (`Esc`) |
| `speaking` | Smooth teal harmonic wave | Off (Speaker icon) | Interrupt / Mute TTS |
| `emergency_stopped` | Solid amber/red hazard ring | Hard-muted | Open Lockdown View (`SCR-081`) |

## 3. Wayland / X11 Window Notes (`POC-01`)

- Configured as a Tauri secondary window (`orb.html`, `alwaysOnTop: true`, `decorations: false`, `transparent: true`).
- If compositor alpha transparency shows artifacts on specific Linux GPU drivers (`POC-01`), falls back to a crisp dark `#0E1522` pill/circle surface without alpha dependency.

## 4. Related Documents

- [VOICE-ENGINE.md](../03-ai/VOICE-ENGINE.md) | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | [SCREEN-INVENTORY.md](SCREEN-INVENTORY.md)
