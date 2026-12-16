# Design System — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the visual language, color tokens, typography, spacing, motion constraints, and shadcn/ui + ReUI component styling for JARVIS AI (`UI-001`, `UI-009`, `UI-010`, `UI-012`).

## 2. Design Direction

- **Aesthetic:** Futuristic precision desktop cockpit inspired by clean avionics/engineering HUDs—dark-first, crisp 1px hairlines, subtle cyan/blue telemetry accents, zero visual clutter or noisy glow spam.
- **Component Foundation:** Tailwind CSS + `shadcn/ui` primitives + `ReUI` data/layout widgets + `Lucide Icons` + `Motion`. Avoid redundant custom CSS.

## 3. Color Palette & Semantic Tokens

| Token | Dark Theme (Default) | Light Theme (Optional) | Usage |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `#070B12` | `#F4F7FB` | Application root background |
| `--bg-surface` | `#0E1522` | `#FFFFFF` | Cards, panels, drawers |
| `--bg-elevated` | `#151F30` | `#EBF1F8` | Popovers, Command Palette, modals |
| `--border-subtle` | `#1E2C42` | `#D4DFEC` | Panel hairlines, dividers |
| `--text-primary` | `#EEF4FF` | `#0B1320` | Headings & body text (`>= 4.5:1` WCAG AA) |
| `--text-muted` | `#8CA1BE` | `#4E627C` | Secondary labels, timestamps |
| `--accent-cyan` | `#06B6D4` (`#22D3EE` active) | `#0891B2` | Primary JARVIS focus, orb ring, active nav |
| `--accent-blue` | `#3B82F6` | `#2563EB` | Interactive controls, badges, links |
| `--status-success` | `#10B981` | `#059669` | Healthy telemetry, verified states |
| `--status-warning` | `#F59E0B` | `#D97706` | Medium risk, fallback active, high CPU |
| `--status-danger` | `#EF4444` | `#DC2626` | `High`/`Critical` approval, Emergency Stop |

## 4. Typography, Spacing & Motion

- **Fonts:** `Inter` (UI sans-serif) and `JetBrains Mono` (code, logs, metrics, shortcuts, IDs).
- **Spacing Scale:** Strict 4px/8px grid (`p-3`, `p-4`, `gap-4`, `rounded-lg`).
- **Motion Budget (`UI-012`):** `150ms–220ms` GPU-composited `transform`/`opacity` transitions; full `prefers-reduced-motion` fallback disables non-essential motion.

## 5. Related Documents

- [COMPONENT-ARCHITECTURE.md](COMPONENT-ARCHITECTURE.md) | [ACCESSIBILITY.md](ACCESSIBILITY.md) | [STITCH-DESIGN-PROMPT.md](STITCH-DESIGN-PROMPT.md)
