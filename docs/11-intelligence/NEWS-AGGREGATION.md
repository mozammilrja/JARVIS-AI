# News & Feed Aggregation — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define compliant HTTP polling, conditional caching, duplicate removal, and offline caching for RSS/Atom feeds, GitHub Trending/Releases, and NVD CVE advisories (`NEWS-001`–`NEWS-003`, `NEWS-006`).

## 2. Fetching & Rate-Limit Compliance

- **Conditional Requests:** Send stored `If-None-Match` (`etag`) and `If-Modified-Since` (`last_modified`) headers to minimize bandwidth (`intel_sources`).
- **Rate Limiting & Backoff:** Honor `HTTP 429` + `Retry-After` headers; enforce per-domain minimum poll interval (`>= 15m`, default `60m`); use official GitHub API/Atom release feeds (with optional keyring GitHub PAT for higher quota) rather than scraping behind CAPTCHAs or violating access policies.
- **Deduplication (`NEWS-003`):**
  1. Canonicalize URL (strip `utm_*`, `ref`, trailing slashes).
  2. Exact match check against `intel_items.canonical_url`.
  3. Fuzzy title/summary SHA-256 / MinHash similarity check within 72h window to collapse cross-posted syndications while linking secondary sources.

## 3. Offline Behavior

When Offline Lock is enabled (`SCR-082`) or internet is unreachable, `SCR-065`–`SCR-070` serve cached SQLite items and full-text `intel_items_fts` search cleanly without error popups.

## 4. Related Documents

- [TECHNOLOGY-INTELLIGENCE.md](TECHNOLOGY-INTELLIGENCE.md) | [SOURCE-REGISTRY.md](SOURCE-REGISTRY.md) | [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md)
