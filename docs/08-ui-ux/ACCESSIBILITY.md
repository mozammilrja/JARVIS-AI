# Accessibility Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Ensure JARVIS AI meets **WCAG 2.1 Level AA** accessibility and keyboard-first desktop ergonomics across all 90 screens (`UI-005`, `UI-009`).

## 2. Mandatory Accessibility Standards

1. **Color Contrast:** Normal text `>= 4.5:1`; large text & UI icons/borders `>= 3.0:1` in both dark and optional light themes.
2. **Keyboard Navigation (`UI-005`):**
   - Full `Tab`/`Shift+Tab` focus traversal with clear `2px` cyan focus-visible ring.
   - Escape closes modals/drawers; `Ctrl+K` opens Command Palette (`SCR-088`); `Ctrl+/` displays shortcut cheat sheet (`SCR-083`).
   - All approval dialogs trap focus safely (`SCR-090`) and never bind `Enter` blindly to destructive confirmation without explicit focus.
3. **Screen Reader & ARIA Semantics:**
   - Proper landmark roles (`<main>`, `<nav>`, `<aside>`), `aria-live="polite"` for streaming chat completion & notifications, `aria-live="assertive"` for Emergency Stop & Critical approvals.
4. **Reduced Motion (`UI-009`):** Honors OS `prefers-reduced-motion: reduce` and explicit in-app toggle (`SCR-082`), replacing pulsing/orb animations with static high-contrast state badges.

## 3. Related Documents

- [DESIGN-SYSTEM.md](DESIGN-SYSTEM.md) | [SCREEN-INVENTORY.md](SCREEN-INVENTORY.md) | [E2E-TEST-PLAN.md](../12-testing/E2E-TEST-PLAN.md)
