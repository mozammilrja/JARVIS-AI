# Technology Intelligence Platform — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify the integrated Technology Intelligence platform tracking AI, software engineering, cybersecurity/CVEs, DevOps, and emerging technologies via official APIs and RSS/Atom feeds (`NEWS-001`–`NEWS-010`).

## 2. Covered Topic Domains (27+ Topics)

| Category | Required Coverage Topics |
| :--- | :--- |
| **AI & LLMs** | Artificial intelligence, AI agents, LLM releases, OpenAI announcements, Anthropic announcements, Google DeepMind announcements |
| **Open Source** | GitHub Trending, Open-source projects, Product launches |
| **Languages & Web** | React, Next.js, JavaScript, TypeScript, Node.js, Go, Python, Rust |
| **Cybersecurity** | Cybersecurity, CVE updates, XDR and SIEM |
| **Infra & Design** | DevOps, Docker, Kubernetes, Cloud computing, Software architecture, UI/UX, Emerging technologies |

## 3. Pipeline Architecture

```mermaid
flowchart LR
    Sources["Official APIs & RSS/Atom\n(SOURCE-REGISTRY.md)"] -->|"ETag + Rate Limits"| Fetcher["Intel Fetcher"]
    Fetcher -->|"URL + SimHash"| Dedup["Deduplicator (NEWS-003)"]
    Dedup --> Sanitizer["Untrusted HTML Stripper (SEC-007)"]
    Sanitizer --> DB[("intel_items + FTS5")]
    DB -->|"Batch Local/Approved LLM"| Summarizer["AI Summarizer & Tagger (NEWS-004)"]
    Summarizer --> Rec["Recommender (NEWS-005)"]
    Summarizer --> Briefing["Daily Tech Briefing (NEWS-007)"]
    DB -->|"Critical CVE Match"| Notify["Desktop Alert (NEWS-008)"]
```

## 4. Security & Attribution

- Every `intel_items` row preserves `canonical_url`, `source_id`, and `published_at` (`NEWS-010`).
- Fetched article text is untrusted external data (`SEC-007`); rendered as sanitized plain text/Markdown and excluded from privileged tool context.

## 5. Related Documents

- [NEWS-AGGREGATION.md](NEWS-AGGREGATION.md) | [SOURCE-REGISTRY.md](SOURCE-REGISTRY.md) | [DAILY-BRIEFING.md](DAILY-BRIEFING.md) | [RECOMMENDATION-ENGINE.md](RECOMMENDATION-ENGINE.md)
