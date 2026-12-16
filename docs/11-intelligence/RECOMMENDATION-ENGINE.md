# Recommendation Engine — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define lightweight, transparent, 100% local relevance scoring for Technology Intelligence items (`NEWS-005`) without cloud tracking or opaque black-box profiling.

## 2. Local Scoring Formula

Each `intel_items` entry receives a deterministic `relevance_score` (`0.0`–`1.0`) computed locally:
- **Topic Affinity (`40%`):** Matches user's configured weights in `SCR-069` (e.g., `Rust`, `React`, `AI Agents`, `CVE`).
- **Workspace Stack Match (`30%`):** Boosts CVEs and framework releases matching packages detected in `dev_workspaces` (`package.json`, `pyproject.toml`, `Cargo.toml`).
- **Semantic Interest Match (`20%`):** Cosine similarity against user's bookmarked/saved items (`sqlite-vec` or TF-IDF keyword overlap).
- **Recency Decay (`10%`):** Exponential decay over `72 hours`.

Users can inspect why an item was recommended (`"Matched: Rust + dev_workspace jarvis-ai"`) and adjust or reset topic weights anytime in `SCR-069`.

## 3. Related Documents

- [TECHNOLOGY-INTELLIGENCE.md](TECHNOLOGY-INTELLIGENCE.md) | [DAILY-BRIEFING.md](DAILY-BRIEFING.md) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)
