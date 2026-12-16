# Source Registry — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Catalog the curated default official sources seeded into `intel_sources` covering all 27+ required technology domains, along with custom user RSS management rules (`NEWS-001`, `NEWS-002`, `NEWS-010`).

## 2. Curated Official Source Categories

| Domain | Official / Standard Feed Examples | Source Type |
| :--- | :--- | :--- |
| **AI Labs** | OpenAI News RSS, Anthropic News/Engineering RSS, Google DeepMind Blog RSS, Hugging Face Blog | `rss` / `atom` |
| **GitHub & OSS** | GitHub Search/Trending API (official REST API by stars/created date), GitHub Repo Releases Atom (`releases.atom`) | `github_api` / `atom` |
| **Web / JS / TS** | React Blog RSS, Next.js Blog RSS, Node.js Releases RSS, TypeScript DevBlog | `rss` |
| **Backend Systems** | Python Insider / PyPI Releases, Rust Blog (`blog.rust-lang.org`), Go Blog (`go.dev/blog/feed.atom`) | `rss` / `atom` |
| **Cybersecurity / CVE** | NVD CVE 2.0 JSON API (`services.nvd.nist.gov`), CISA KEV Catalog JSON, GitHub Security Advisories, XDR/SIEM vendor engineering blogs (e.g., Elastic Security, Wazuh) | `cve_nvd` / `official_api` / `rss` |
| **DevOps / Cloud / Arch** | Docker Blog, Kubernetes Blog (`kubernetes.io/feed.xml`), CNCF Blog, Martin Fowler / High Scalability | `rss` |
| **UI/UX & Product** | Tailwind CSS Blog, Smashing Magazine / Nielsen Norman Group, Product Hunt / Hacker News official Algolia/Firebase API | `rss` / `official_api` |

*Note: Exact third-party feed URLs are validated at runtime during Phase 9 integration testing and remain user-editable in `SCR-068` in case any upstream publisher changes its feed path.*

## 3. Custom Source Rules

- Accepts `https://` URLs only (blocks `file://`, `http://` internal SSRF ranges like `169.254.169.254` or `127.0.0.1`).
- Users can toggle, adjust cadence, or add/remove sources in `SCR-068`.

## 4. Related Documents

- [NEWS-AGGREGATION.md](NEWS-AGGREGATION.md) | [TECHNOLOGY-INTELLIGENCE.md](TECHNOLOGY-INTELLIGENCE.md) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)
