# Sitemap & Navigation Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the hierarchical navigation tree connecting all **90 screens (`SCR-001`–`SCR-090`)** across the primary Tauri desktop window, Floating Voice Orb, Command Palette, System Tray, and Approval Modal Overlay.

## 2. Navigation Hierarchy

```mermaid
flowchart TD
    Root["JARVIS AI Desktop Shell"]
    Root --> Onboard["Onboarding Wizard (SCR-001..006)"]
    Root --> MainNav["Primary Sidebar Navigation"]
    Root --> Overlays["Global Windows & Overlays (SCR-087..090)"]

    MainNav --> Dash["Dashboard (SCR-007..010)"]
    MainNav --> Chat["AI Chat (SCR-011..018)"]
    MainNav --> Voice["Voice Studio (SCR-019..024)"]
    MainNav --> Vision["Vision & Screen (SCR-025..030)"]
    MainNav --> Agents["AI Agents (SCR-031..036)"]
    MainNav --> Auto["Automation (SCR-037..043)"]
    MainNav --> Dev["Developer Tools (SCR-044..052)"]
    MainNav --> Sys["System Monitor (SCR-053..058)"]
    MainNav --> Mem["Personal Memory (SCR-059..064)"]
    MainNav --> Intel["Tech Intelligence (SCR-065..070)"]
    MainNav --> Prod["Productivity (SCR-071..076)"]
    MainNav --> Sec["Security & Audit (SCR-077..081)"]
    MainNav --> Set["Settings & Plugins (SCR-082..086)"]
```

## 3. Global Persistent Shell Controls

- **Top Status Bar:** Active AI Model badge (`Local Offline` / `Cloud`), Mic Indicator LED (`VOICE-015`), Pending Approvals Counter (`SCR-078`), Offline Lock toggle, and **Emergency Stop Button (`SEC-011`)**.
- **Global Shortcuts (`DESKTOP-013`):** `Ctrl+K` (Command Palette `SCR-088`), `Ctrl+Space` (Push-to-Talk), `Ctrl+Shift+Escape` (Emergency Stop).

## 4. Related Documents

- [SCREEN-INVENTORY.md](SCREEN-INVENTORY.md) | [USER-FLOWS.md](USER-FLOWS.md) | [DASHBOARD-SPECIFICATION.md](DASHBOARD-SPECIFICATION.md)
