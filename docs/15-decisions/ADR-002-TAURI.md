# ADR-002: Tauri 2 Desktop Shell vs Electron

**Version:** 1.0.0 | **Status:** Accepted | **Date:** 2026-12-16

---

## 1. Context

JARVIS AI requires a modern React/TypeScript desktop shell with system tray, floating transparent Voice Orb window (`SCR-087`), global shortcuts, and low idle RAM (`< 300 MB` combined target, `PERF-002`) alongside local AI models on personal laptops.

## 2. Alternatives Considered

| Criterion | Tauri 2 (Rust + WebKitGTK) | Electron (Chromium + Node.js) |
| :--- | :--- | :--- |
| **Idle Shell Memory** | ~40–90 MB typical (system WebKitGTK) | ~180–350 MB baseline (bundled Chromium + V8) |
| **Binary / Package Size** | ~10–25 MB shell (excl. Python sidecar) | ~120–200 MB shell |
| **Native Linux / Keyring / D-Bus** | Direct Rust crates (`zbus`, `ashpd`, `keyring`) | Requires native Node C++ addons (`node-gyp`) |
| **Capability Security Model** | Fine-grained Tauri v2 capability ACLs | Broad Node/Renderer IPC unless strictly sandboxed |
| **Linux WebKitGTK Risk** | Occasional Wayland transparent-window/DMA-BUF quirks | Predictable Chromium rendering across distros |

## 3. Selected Approach

Select **Tauri 2** with Rust native shell + React/TypeScript/Vite frontend.

## 4. Rationale

- Electron alone consumes most of our `< 300 MB` idle RAM budget before Python and local models even start (`PERF-002`).
- Tauri 2 provides first-class capability permissions, multi-window support for the floating Voice Orb, and safe Rust bindings for `libsecret`, D-Bus, and XDG Desktop Portals.

## 5. Trade-offs & Risks

- **Risk (POC Blocker `POC-01`):** WebKitGTK on Ubuntu 24.04 Wayland + NVIDIA/Intel drivers can exhibit rendering glitches with transparent floating windows (`SCR-087`) or `WEBKIT_DISABLE_DMABUF_RENDERER`.
- **Mitigation:** Validate transparent floating Voice Orb on Ubuntu 24.04 Wayland & X11 in **Phase 0 (`PHASE-00-POC.md`)**; fall back to rounded frameless solid/translucent CSS surface if compositor alpha shows artifacts.

## 6. Future Migration Strategy

Because all React UI code uses standard Web APIs + generated REST/WS clients, moving or supporting an alternative shell only requires replacing the thin `src-tauri` bridge module.

## 7. Related Documents

- [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md) | [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md)
