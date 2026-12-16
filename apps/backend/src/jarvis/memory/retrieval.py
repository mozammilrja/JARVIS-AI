"""Shared retrieval primitives: embeddings, FTS query building, sensitive-content
detection and Reciprocal Rank Fusion (MEMORY-009, SEC-014)."""

from __future__ import annotations

import logging
import re
import struct
from collections.abc import Sequence
from typing import Any

import numpy as np

from jarvis.ai.models import ModelService
from jarvis.ai.providers.base import LLMProvider
from jarvis.errors import JarvisError

log = logging.getLogger(__name__)

EMBED_DIM = 768
RRF_K = 60
CANDIDATES = 50

_TOKEN_RE = re.compile(r"[\wऀ-ॿ]+", re.UNICODE)

SENSITIVE_PATTERNS: dict[str, re.Pattern[str]] = {
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "api_key": re.compile(
        r"\b(?:sk-[A-Za-z0-9_-]{16,}|AIza[0-9A-Za-z_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|xox[abp]-[A-Za-z0-9-]{10,})"
    ),
    "aws_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "password_assignment": re.compile(r"(?i)\b(?:password|passwd|pwd|passcode)\s*[:=]\s*\S{4,}"),
    "bearer_token": re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{16,}"),
}
_CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")


def _luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def find_sensitive(text: str) -> list[str]:
    """Names of sensitive-data kinds detected in ``text`` (never the values)."""
    kinds = [name for name, pat in SENSITIVE_PATTERNS.items() if pat.search(text)]
    for m in _CARD_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            kinds.append("payment_card")
            break
    return kinds


def fts_query(text: str, max_terms: int = 16) -> str | None:
    """Convert free text into a safe FTS5 OR-query of quoted terms (no operator injection)."""
    terms = [t for t in _TOKEN_RE.findall(text.lower()) if len(t) > 1][:max_terms]
    if not terms:
        return None
    return " OR ".join(f'"{t}"' for t in dict.fromkeys(terms))


def serialize_vec(vec: Sequence[float]) -> bytes:
    return struct.pack(f"{len(vec)}f", *vec)


def blob_knn(rows: Sequence[Any], query: Sequence[float], k: int) -> list[str]:
    """NumPy fallback for vec0 KNN (POC-02): rows are (id, float32 blob); L2 distance like vec0."""
    q = np.asarray(query, dtype=np.float32)
    ids: list[str] = []
    vecs: list[Any] = []
    for rid, blob in rows:
        v = np.frombuffer(blob, dtype=np.float32)
        if v.shape == q.shape:
            ids.append(rid)
            vecs.append(v)
    if not vecs:
        return []
    dist = ((np.stack(vecs) - q) ** 2).sum(axis=1)
    return [ids[i] for i in np.argsort(dist, kind="stable")[:k]]


def rrf_merge(*rankings: list[str]) -> list[tuple[str, float, list[int]]]:
    """Reciprocal Rank Fusion. Returns (id, score, [which rankings matched])."""
    scores: dict[str, float] = {}
    hits: dict[str, list[int]] = {}
    for idx, ranking in enumerate(rankings):
        for rank, item in enumerate(ranking):
            scores[item] = scores.get(item, 0.0) + 1.0 / (RRF_K + rank + 1)
            hits.setdefault(item, []).append(idx)
    return sorted(((i, s, hits[i]) for i, s in scores.items()), key=lambda x: -x[1])


class Embedder:
    """Embeds text with the local embedding model; returns None when unavailable so
    callers degrade to full-text search instead of failing (POC-02 fallback)."""

    def __init__(self, provider: LLMProvider, models: ModelService) -> None:
        self.provider = provider
        self.models = models
        self._model: str | None = None

    async def model(self) -> str | None:
        configured = await self.models.get_setting("memory.embedding_model")
        if configured:
            return str(configured)
        if self._model is None:
            try:
                self._model = (await self.models.recommend()).get("embedding_model")
            except JarvisError:
                return None
        return self._model

    async def embed(self, texts: list[str]) -> list[list[float]] | None:
        if not texts:
            return []
        model = await self.model()
        if not model:
            return None
        try:
            vecs = await self.provider.embed(model, texts)
        except JarvisError as exc:
            log.warning("embedding unavailable, using full-text only: %s", exc.message)
            return None
        except Exception as exc:  # provider/network errors must not break storage
            log.warning("embedding failed, using full-text only: %s", exc)
            return None
        if len(vecs) != len(texts) or any(len(v) != EMBED_DIM for v in vecs):
            log.warning("embedding model %s returned unexpected dimensions; expected %d", model, EMBED_DIM)
            return None
        return vecs

    def describe(self) -> dict[str, Any]:
        return {"model": self._model, "dimensions": EMBED_DIM}
