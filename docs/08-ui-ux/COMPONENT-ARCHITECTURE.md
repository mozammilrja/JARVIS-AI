# Component Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Establish reusable UI component composition patterns built on Tailwind CSS, `shadcn/ui`, `ReUI`, `Lucide Icons`, and `Motion` with zero duplicated primitives (`UI-001`, `UI-008`, `UI-012`).

## 2. Component Hierarchy

1. **Primitives (`packages/ui/primitives`):** `shadcn/ui` base components (`Button`, `Dialog`, `Sheet`, `Command`, `ResizablePanelGroup`, `Tabs`, `Badge`, `Toast`, `Table`).
2. **Domain Composite Widgets (`packages/ui/composite` + `ReUI`):**
   - `ScreenStateBoundary`: Standardized wrapper rendering **Loading**, **Empty**, **Error**, or **Permission-Denied** fallback states cleanly (`UI-008`).
   - `TelemetryChartCard`: Lightweight sparkline/area gauge for CPU, RAM, GPU, thermals.
   - `DiffPreviewPanel`: Unified syntax-highlighted code diff viewer for `DeveloperAgent` & `ApprovalOverlay`.
   - `VoiceWaveformCanvas`: `<canvas>` 60fps audio RMS visualizer fed by `voice.audio.level`.
   - `RiskTierBadge`: Consistent color-coded badge (`Low`, `Medium`, `High`, `Critical`).
   - `EmergencyStopControl`: Non-dismissible global action trigger (`SEC-011`).

## 3. Performance & Bundling Rules

- Route screens lazy-load via `React.lazy`.
- Virtualized lists (`@tanstack/react-virtual` or ReUI data table virtualization) required for `audit_logs`, `intel_items`, `messages`, and `document_chunks` (`PERF-004`).

## 4. Related Documents

- [FRONTEND-ARCHITECTURE.md](../02-architecture/FRONTEND-ARCHITECTURE.md) | [DESIGN-SYSTEM.md](DESIGN-SYSTEM.md) | [ACCESSIBILITY.md](ACCESSIBILITY.md)
