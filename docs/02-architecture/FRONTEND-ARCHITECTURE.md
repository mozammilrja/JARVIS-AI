# Frontend Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the React + TypeScript + Vite + Tailwind CSS + shadcn/ui + ReUI frontend architecture supporting 90 desktop screens (`SCR-001`–`SCR-090`), multi-window overlays, keyboard-first UX, and `< 100 ms` UI responsiveness (`PERF-004`).

## 2. Technology Choices & Constraints

- **Framework:** React 18/19 + TypeScript (`strict: true`, zero `any`).
- **Styling & Components:** Tailwind CSS v4/v3 tokens + `shadcn/ui` primitives + `ReUI` enterprise widgets + `Lucide Icons` + `Motion` (reduced-motion aware).
- **State:** `Zustand` (ephemeral UI/overlay/voice state) + `TanStack Query` (REST cache & mutations) + `React Hook Form` + `Zod` (validated configuration/workflow forms).
- **Routing & Bundling:** Lazy-loaded route modules (`React.lazy` + `Suspense`) so initial boot loads only shell + active view (`PERF-007`).

## 3. Frontend Feature Module Layout

```text
apps/desktop/src/
├── main.tsx                      # Main window entry
├── orb.tsx                       # Lightweight dedicated Floating Voice Orb window entry
├── app/
│   ├── router.tsx                # Lazy route definitions mapped to SCR-001..090
│   ├── providers.tsx             # QueryClient, ThemeProvider, WSClient, ErrorBoundary
│   └── shell/                    # Sidebar, Header, E-Stop HUD, Command Palette (SCR-088)
├── features/
│   ├── onboarding/               # SCR-001..006
│   ├── dashboard/                # SCR-007..010
│   ├── chat/                     # SCR-011..018
│   ├── voice/                    # SCR-019..024, SCR-087
│   ├── vision/                   # SCR-025..030
│   ├── agents/                   # SCR-031..036
│   ├── automation/               # SCR-037..043
│   ├── developer/                # SCR-044..052
│   ├── monitoring/               # SCR-053..058
│   ├── memory/                   # SCR-059..064
│   ├── intelligence/             # SCR-065..070
│   ├── productivity/             # SCR-071..076
│   ├── security/                 # SCR-077..081, SCR-090
│   └── settings/                 # SCR-082..086
├── lib/
│   ├── api-client.ts             # Authenticated fetch wrapper (session bearer token)
│   ├── ws-client.ts              # Reconnecting WS multiplexer updating TanStack & Zustand
│   └── tauri-bridge.ts           # Typed wrappers around Tauri invoke() commands
```

## 4. Real-Time Update & Multi-Window Architecture

- **Main Window vs. Floating Orb (`SCR-087`):** Separate lightweight Vite entrypoint for the Floating Orb keeps the ambient overlay minimal (`< 30 MB` overhead) even when the main dashboard window is hidden to the system tray.
- **WebSocket Synchronization:** Incoming WS events (`chat.token`, `voice.state`, `approval.requested`, `system.metrics`, `workflow.step`) either patch streaming Zustand buffers directly (for 60fps waveform/token rendering) or invalidate targeted TanStack Query keys.

## 5. Error Handling, Security & Accessibility

- Every route wraps content in a `FeatureErrorBoundary` plus mandatory Loading, Empty, Error, and Permission-Denied UI states (`UI-008`).
- Rendered Markdown/code blocks use safe AST rendering (`react-markdown` without raw `dangerouslySetInnerHTML`) to prevent XSS from untrusted web/RSS/tool content (`SEC-007`).
- Full keyboard navigation, ARIA landmarks, WCAG AA contrast (`UI-009`), and non-dismissible Emergency Stop control (`UI-011`).

## 6. Related Documents

- [DESIGN-SYSTEM.md](../08-ui-ux/DESIGN-SYSTEM.md) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | [COMPONENT-ARCHITECTURE.md](../08-ui-ux/COMPONENT-ARCHITECTURE.md) | [STATE-MANAGEMENT.md](STATE-MANAGEMENT.md)
