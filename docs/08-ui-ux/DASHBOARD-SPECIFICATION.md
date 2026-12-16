# Dashboard Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify the primary **Command Center Home (`SCR-007`)** and **Daily Morning Briefing (`SCR-008`)** layouts unifying active conversation, live telemetry, approvals, tasks, and intelligence summaries without visual overload.

## 2. Command Center Grid Layout (`SCR-007`)

```text
+-------------------------------------------------------------------------+
| Top HUD: [Active Model: Ollama Qwen2.5] [Mic: Ready] [Approvals: 2] [E-STOP] |
+----------+------------------------------------+-------------------------+
| Sidebar  | Quick Prompt / Recent Chat Card    | System Health Telemetry |
| Nav      | (Continue Thread or Voice Input)   | (CPU / RAM / GPU / Temp)|
|          +------------------------------------+-------------------------+
|          | Today's Briefing & Priority Tasks  | Active Workflows &      |
|          | (Agenda, Top Tech Intel, CVEs)     | Pending Approvals Queue |
+----------+------------------------------------+-------------------------+
```

- **Resizable Panels (`UI-006`):** Users can collapse the sidebar (`Ctrl+B`) and resize dashboard columns cleanly down to `1024x700`.
- **Actionable Cards:** Clicking any pending approval opens `SCR-090`; clicking any system alert navigates directly to `SCR-058`.

## 3. Related Documents

- [SCREEN-INVENTORY.md](SCREEN-INVENTORY.md) | [SITEMAP.md](SITEMAP.md) | [DAILY-BRIEFING.md](../11-intelligence/DAILY-BRIEFING.md)
