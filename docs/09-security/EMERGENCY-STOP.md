# Emergency Stop — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the globally accessible, deterministic Emergency Stop mechanism allowing the user to immediately halt all AI generations, running workflows, active tool subprocesses, GUI automation, and audio capture/TTS (`SEC-011`).

## 2. Trigger Channels

1. **Global Shortcut:** `Ctrl+Shift+Escape` registered via Tauri / Wayland GlobalShortcuts / X11.
2. **Persistent UI HUD Button:** Non-dismissible red/amber E-Stop icon in top application bar (`UI-011`) and Floating Voice Orb (`SCR-087`).
3. **System Tray Menu:** `"EMERGENCY STOP"` top-level tray action (`SCR-089`).
4. **API / WebSocket:** `POST /api/v1/security/emergency-stop` or WS `{"type": "security.emergency_stop"}`.

## 3. Execution Sequence (< 100 ms Target)

```mermaid
sequenceDiagram
    participant User
    participant Tauri
    participant Backend as EmergencyStopCoordinator
    participant Tasks as Active Agents / Workflows / Tools / Voice
    User->>Tauri: Press Ctrl+Shift+Escape or Click E-Stop
    Tauri->>Backend: POST /api/v1/security/emergency-stop
    Backend->>Backend: Set global lockdown flag = TRUE
    Backend->>Tasks: Cancel all asyncio.Tasks & send SIGTERM->SIGKILL to tool process groups
    Backend->>Tasks: Stop audio capture & TTS playback immediately
    Backend->>Tasks: Expire/cancel all pending approval_requests
    Backend-->>Tauri: WS security.emergency_stop (SCR-081 Lockdown Banner)
```

## 4. Recovery & Lockdown Behavior

- While Emergency Stop lockdown is active, mutating tools (`Medium`/`High`/`Critical`), workflows, and voice capture remain blocked (`ERR_SEC_EMERGENCY_STOP_ACTIVE`) until the user explicitly clicks **"Reset Emergency Stop"** in `SCR-081`.
- Every activation and reset is recorded in `audit_logs` (`SEC-012`).

## 5. Related Documents

- [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | [CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)
