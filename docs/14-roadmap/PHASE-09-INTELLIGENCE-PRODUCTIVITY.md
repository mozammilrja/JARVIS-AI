# Phase 9 — Technology Intelligence & Personal Productivity — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-09` | **Nominal Duration:** 5 weeks | **Task Effort:** 36 engineer-days | **Exit Gate:** `GATE-P09`

---

## 1. Objective

Deliver the RSS/official-API Technology Intelligence hub (dedup, summaries with attribution, trending, CVE alerts, briefings) and personal productivity features (calendar, tasks, notes, PDF analysis, approval-gated email, daily briefing, focus mode).

### 1.1 Goals

1. Technology Intelligence `NEWS-001`–`NEWS-010`.
2. Personal Productivity `PROD-001`–`PROD-007`.

## 2. Scope

### 2.1 In Scope

- `intelligence` and `productivity` domains; screens `SCR-008`, `SCR-065`–`SCR-076`.
- Runtime validation of feed URLs in [SOURCE-REGISTRY.md](../11-intelligence/SOURCE-REGISTRY.md).

### 2.2 Out of Scope

- Scraping sites without RSS/official APIs.
- Sending email without `POL-12` approval.

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Phase 8 gate** | Scheduler (`AUTO-003`) and routines (`AUTO-005`) | [PHASE-08-AUTOMATION-PLUGINS.md](PHASE-08-AUTOMATION-PLUGINS.md) |
| **Phase 5 gate** | Document indexing (`MEMORY-008`), preferences (`MEMORY-006`) | [PHASE-05-MEMORY-RAG.md](PHASE-05-MEMORY-RAG.md) |

## 4. Requirements Covered

Requirements whose target phase is **Phase 9** in the requirement catalogs (17 total). Requirements from other phases touched by a task are listed in §4.2.

### 4.1 Owned Requirements

| Requirement | Description | Priority | Tasks |
| :--- | :--- | :---: | :--- |
| `NEWS-001` | Aggregate RSS/Atom feeds and official APIs covering all 27+ required domains (AI, LLMs, OpenAI/Anthropic/DeepMind blogs, JS/TS/React/Next/Node/Go/Python/Rust, Cyber/CVE/XDR/SIEM, DevOps/Docker/K8s/Cloud, Architecture/UI/UX). | P0 | `P09-T001`, `P09-T008` |
| `NEWS-002` | Manage sources (enable/disable, custom RSS URLs, polling cadence, ETag/Last-Modified caching, rate-limit compliance). | P0 | `P09-T001` |
| `NEWS-003` | Deduplicate syndicated/cross-posted items using canonical URL normalization and title/content similarity hashing. | P1 | `P09-T002` |
| `NEWS-004` | Generate concise AI summaries, key takeaways, and relevance tags offline or via configured LLM. | P1 | `P09-T003` |
| `NEWS-005` | Rank and recommend items based on user tech stack, starred projects, and reading behavior. | P2 | `P09-T005` |
| `NEWS-006` | Discover trending open-source repositories via official GitHub APIs/RSS feeds with language/topic filtering. | P1 | `P09-T004` |
| `NEWS-007` | Compile scheduled Daily Technology Briefings combining top releases, trending repos, and security CVEs. | P1 | `P09-T006` |
| `NEWS-008` | Trigger priority notifications for critical CVE advisories or watched library/LLM releases. | P1 | `P09-T006` |
| `NEWS-009` | Support bookmarking, full-text search, tag/category/date filtering, and saving items into Personal Memory. | P0 | `P09-T007`, `P09-T008` |
| `NEWS-010` | Preserve explicit source attribution, publication timestamps, and original URLs on every summarized item. | P0 | `P09-T003` |
| `PROD-001` | Manage local calendar events & meetings with optional ICS/CalDAV sync adapters. | P1 | `P09-T009` |
| `PROD-002` | Triage and summarize emails via optional IMAP/OAuth adapter; require explicit approval before sending or deleting mail. | P2 | `P09-T013` |
| `PROD-003` | Create, schedule, snooze, and complete local tasks and desktop reminders. | P0 | `P09-T010`, `P09-T016` |
| `PROD-004` | Maintain Markdown-backed personal notes linked to the Personal Knowledge Base & RAG index. | P0 | `P09-T011`, `P09-T016` |
| `PROD-005` | Analyze local documents and PDFs (text extraction, structured summary, Q&A with page citations). | P0 | `P09-T012`, `P09-T016` |
| `PROD-006` | Generate personalized Daily Briefings combining agenda, overdue tasks, system health, and tech news. | P1 | `P09-T014` |
| `PROD-007` | Provide Focus Mode & personal routines (mute non-critical notifications, launch study/work layout, Pomodoro timer). | P1 | `P09-T015` |

### 4.2 Cross-Phase Requirements Touched

None.

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P09-T001` | Source registry and feed fetcher (RSS/Atom/official APIs) with ETag/Last-Modified, `429`/`Retry-After` compliance | `intelligence` | `NEWS-001`, `NEWS-002` | P0 | 3 d |
| `P09-T002` | Canonical-URL + similarity-hash deduplication | `intelligence` | `NEWS-003` | P1 | 2 d |
| `P09-T003` | AI summaries/takeaways/tags with mandatory source attribution and untrusted-content isolation | `intelligence` | `NEWS-004`, `NEWS-010` | P0 | 2 d |
| `P09-T004` | GitHub trending discovery via official APIs/RSS with filters | `intelligence` | `NEWS-006` | P1 | 1.5 d |
| `P09-T005` | Stack-aware ranking and recommendations | `intelligence` | `NEWS-005` | P2 | 2 d |
| `P09-T006` | Daily Technology Briefing compilation and critical CVE/release notifications | `intelligence` | `NEWS-007`, `NEWS-008` | P1 | 2 d |
| `P09-T007` | Bookmarks, full-text search, filters, save-to-memory | `intelligence` | `NEWS-009` | P0 | 1.5 d |
| `P09-T008` | Intelligence UI `SCR-065`–`SCR-070` | `frontend` | `NEWS-001`, `NEWS-009` | P0 | 3 d |
| `P09-T009` | Local calendar with optional ICS/CalDAV sync adapters | `productivity` | `PROD-001` | P1 | 3 d |
| `P09-T010` | Tasks and desktop reminders | `productivity` | `PROD-003` | P0 | 2 d |
| `P09-T011` | Markdown notes linked to the knowledge base/RAG | `productivity` | `PROD-004` | P0 | 2 d |
| `P09-T012` | Document/PDF analysis with page-cited Q&A | `productivity` | `PROD-005` | P0 | 2 d |
| `P09-T013` | Email triage (optional IMAP/OAuth) with draft-only default and `Critical` send/delete approval | `productivity` | `PROD-002` | P2 | 3 d |
| `P09-T014` | Personal Daily Briefing `SCR-008` (agenda, tasks, system health, tech news) | `productivity` | `PROD-006` | P1 | 2 d |
| `P09-T015` | Focus Mode and personal routines (notification muting, layouts, Pomodoro) | `productivity` | `PROD-007` | P1 | 2 d |
| `P09-T016` | Productivity UI `SCR-071`–`SCR-076` | `frontend` | `PROD-003`, `PROD-004`, `PROD-005` | P0 | 3 d |

## 6. Deliverables

1. Tech Intelligence hub with briefings and alerts.
2. Productivity suite with approval-gated email.

## 7. Acceptance & Exit Gate (`GATE-P09`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G09-01` | `AC-NEWS-01` and `AC-PROD-01` pass. |
| `G09-02` | Every summarised item shows source, timestamp and original URL (`NEWS-010`). |
| `G09-03` | Feed injection fixtures cannot trigger tools (`SEC-007`). |
| `G09-04` | All Phase 9 tasks `VERIFIED` in the tracker. |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| Upstream feed URLs change | Missing sources | User-editable registry `SCR-068`, health checks |
| Email OAuth complexity | `PROD-002` slips | P2 priority; IMAP app-password path first; may defer to post-v1.0 |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Previous: [PHASE-08-AUTOMATION-PLUGINS.md](PHASE-08-AUTOMATION-PLUGINS.md) | Next: [PHASE-10-HARDENING-RELEASE.md](PHASE-10-HARDENING-RELEASE.md)
- [TECHNOLOGY-INTELLIGENCE.md](../11-intelligence/TECHNOLOGY-INTELLIGENCE.md) | [NEWS-AGGREGATION.md](../11-intelligence/NEWS-AGGREGATION.md) | [SOURCE-REGISTRY.md](../11-intelligence/SOURCE-REGISTRY.md) | [DAILY-BRIEFING.md](../11-intelligence/DAILY-BRIEFING.md) | [RECOMMENDATION-ENGINE.md](../11-intelligence/RECOMMENDATION-ENGINE.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
