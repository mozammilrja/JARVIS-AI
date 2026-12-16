# User Flows — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Document key multi-screen interaction flows across onboarding, voice commands, security approvals, developer debugging, and workflow creation.

## 2. Core Flows

### 2.1 First-Run Onboarding Flow (`SCR-001` -> `SCR-006` -> `SCR-007`)
Welcome (`SCR-001`) -> Hardware & Ollama Check (`SCR-002`) -> Wayland Portal & App Allowlist Setup (`SCR-003`) -> Provider/Model Config (`SCR-004`) -> Mic/Speaker/Wake-Word Calibration (`SCR-005`) -> Workspace Roots & Privacy Defaults (`SCR-006`) -> Command Center (`SCR-007`).

### 2.2 Voice-to-Action Approval Flow (`SCR-087` -> `SCR-090` -> `SCR-011`)
```mermaid
flowchart LR
    Orb["Floating Orb Idle (SCR-087)"] -->|"Hey JARVIS / Ctrl+Space"| Listen["Listening + Live Waveform"]
    Listen -->|"Silero VAD End + Faster Whisper"| Think["Agent Routing & Tool Check"]
    Think -->|"Low Risk"| Speak["TTS Reply + Chat Log (SCR-011)"]
    Think -->|"High/Critical Risk"| Modal["Approval Confirmation Overlay (SCR-090)"]
    Modal -->|"Approve"| Speak
    Modal -->|"Reject / E-Stop"| Cancel["Cancelled + Audit Entry (SCR-079)"]
```

### 2.3 Visual Error Debugging Flow (`SCR-025` -> `SCR-027` -> `SCR-045`)
Capture via Portal (`SCR-025`) -> OCR & Error Trace Extraction (`SCR-027`) -> Send to Developer Hub / Code Diff Review (`SCR-045`) -> Apply Fix with Approval (`SCR-090`).

## 3. Related Documents

- [SCREEN-INVENTORY.md](SCREEN-INVENTORY.md) | [USE-CASES.md](../01-product/USE-CASES.md) | [APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md)
