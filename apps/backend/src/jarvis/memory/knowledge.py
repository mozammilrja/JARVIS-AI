"""Knowledge base: incremental document indexer + hybrid retrieval with citations
(MEMORY-007, MEMORY-008, MEMORY-009, PERF-010).

* Only files inside PathGuard-approved roots; credential locations are excluded.
* SHA-256 change detection: unchanged files are skipped; removed files are dropped.
* Bounded: one indexing job at a time, file size/count caps, batched embeddings.
* Indexed text is *untrusted*: callers must wrap it before it reaches an LLM (SEC-007).
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jarvis.db.database import Database
from jarvis.errors import JarvisError, NotFound, ValidationFailed
from jarvis.events.bus import EventBus
from jarvis.memory.retrieval import CANDIDATES, Embedder, blob_knn, find_sensitive, fts_query, rrf_merge, serialize_vec
from jarvis.security.emergency_stop import EmergencyStop
from jarvis.security.path_guard import SENSITIVE_NAMES, PathGuard
from jarvis.util import new_id, now_iso

log = logging.getLogger(__name__)

DOC_TYPES = {
    ".md": "markdown",
    ".markdown": "markdown",
    ".txt": "text",
    ".rst": "text",
    ".pdf": "pdf",
    **{
        ext: "code"
        for ext in (
            ".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".go", ".java", ".kt", ".c", ".h", ".cpp", ".hpp",
            ".cs", ".rb", ".php", ".sh", ".sql", ".toml", ".yaml", ".yml", ".json", ".css", ".html",
        )
    },
}  # fmt: skip
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".next", ".cache"}
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_FILES = 5000
CHUNK_CHARS = 1200
CHUNK_OVERLAP = 150
EMBED_BATCH = 16


def chunk_text(text: str, size: int = CHUNK_CHARS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Paragraph-aware chunking with a small character overlap between chunks."""
    paras = [p.strip() for p in text.replace("\r\n", "\n").split("\n\n") if p.strip()]
    chunks: list[str] = []
    buf = ""
    for p in paras:
        while len(p) > size:  # hard-split very long paragraphs
            head, p = p[:size], p[size - overlap :]
            if buf:
                chunks.append(buf)
                buf = ""
            chunks.append(head)
        if len(buf) + len(p) + 2 <= size:
            buf = f"{buf}\n\n{p}" if buf else p
        else:
            if buf:
                chunks.append(buf)
            tail = buf[-overlap:] if buf else ""
            buf = f"{tail}\n\n{p}" if tail else p
    if buf:
        chunks.append(buf)
    return chunks


def read_document(path: Path, doc_type: str) -> str:
    if doc_type == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        return "\n\n".join((page.extract_text() or "") for page in reader.pages)
    return path.read_text(encoding="utf-8", errors="replace")


@dataclass
class IndexJob:
    id: str
    root: str
    workspace_id: str | None
    status: str = "queued"
    scanned: int = 0
    indexed: int = 0
    skipped: int = 0
    removed: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)
    started_at: str = field(default_factory=now_iso)
    finished_at: str | None = None

    def public(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if k != "errors"} | {"errors": self.errors[:20]}


class KnowledgeService:
    def __init__(
        self, db: Database, bus: EventBus, embedder: Embedder, path_guard: PathGuard, estop: EmergencyStop
    ) -> None:
        self.db = db
        self.bus = bus
        self.embedder = embedder
        self.path_guard = path_guard
        self.estop = estop
        self.jobs: dict[str, IndexJob] = {}
        self._lock = asyncio.Lock()
        self._tasks: set[asyncio.Task[None]] = set()

    # ---- indexing ----
    def start_index(self, root: str, workspace_id: str | None = None) -> IndexJob:
        self.estop.guard()
        resolved = self.path_guard.resolve(root)
        if not resolved.is_dir():
            raise ValidationFailed("Index root must be a directory.", details={"root": str(resolved)})
        job = IndexJob(id=new_id(), root=str(resolved), workspace_id=workspace_id)
        self.jobs[job.id] = job
        task = asyncio.create_task(self._run(job))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        self.estop.track(task)
        return job

    async def wait_idle(self) -> None:
        if self._tasks:
            await asyncio.gather(*list(self._tasks), return_exceptions=True)

    def _walk(self, root: Path) -> list[Path]:
        found: list[Path] = []
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and d not in SENSITIVE_NAMES]
            for name in filenames:
                if name in SENSITIVE_NAMES:
                    continue
                p = Path(dirpath) / name
                if p.suffix.lower() in DOC_TYPES and not p.is_symlink():
                    found.append(p)
                    if len(found) >= MAX_FILES:
                        return found
        return found

    async def _run(self, job: IndexJob) -> None:
        async with self._lock:
            job.status = "running"
            self.bus.publish("knowledge.index.started", job.public())
            try:
                files = await asyncio.to_thread(self._walk, Path(job.root))
                seen: set[str] = set()
                for path in files:
                    self.estop.guard()
                    job.scanned += 1
                    try:
                        resolved = self.path_guard.resolve(path)
                    except JarvisError:
                        job.skipped += 1
                        continue
                    seen.add(str(resolved))
                    try:
                        changed = await self._index_file(resolved, job.workspace_id)
                    except Exception as exc:
                        job.failed += 1
                        job.errors.append(f"{resolved.name}: {type(exc).__name__}")
                        log.warning("indexing failed for %s: %s", resolved, exc)
                        continue
                    if changed:
                        job.indexed += 1
                    else:
                        job.skipped += 1
                    if job.scanned % 25 == 0:
                        self.bus.publish("knowledge.index.progress", job.public())
                job.removed = await self._remove_missing(job.root, seen)
                job.status = "completed"
            except asyncio.CancelledError:
                job.status = "cancelled"
                raise
            except JarvisError as exc:
                job.status = "failed"
                job.errors.append(exc.message)
            finally:
                job.finished_at = now_iso()
                self.bus.publish("knowledge.index.completed", job.public())

    async def _index_file(self, path: Path, workspace_id: str | None) -> bool:
        stat = await asyncio.to_thread(path.stat)
        if stat.st_size > MAX_FILE_BYTES or stat.st_size == 0:
            return False
        raw = await asyncio.to_thread(path.read_bytes)
        sha = hashlib.sha256(raw).hexdigest()
        existing = await self.db.fetchone(
            "SELECT id, sha256 FROM knowledge_documents WHERE source_path = ?", (str(path),)
        )
        if existing and existing["sha256"] == sha:
            return False
        doc_type = DOC_TYPES[path.suffix.lower()]
        text = await asyncio.to_thread(read_document, path, doc_type)
        chunks = [c for c in chunk_text(text) if not find_sensitive(c)]
        vectors = await self._embed_chunks(chunks)
        doc_id = existing["id"] if existing else new_id()

        await self.db.atomic(
            lambda conn: self._write_doc(
                conn, doc_id, existing is not None, path.name, str(path), doc_type, workspace_id, sha, chunks, vectors
            )
        )
        return True

    async def _embed_chunks(self, chunks: list[str]) -> list[list[float]] | None:
        """Batched embeddings; None if the embedder is unavailable (FTS-only fallback)."""
        vectors: list[list[float]] = []
        for i in range(0, len(chunks), EMBED_BATCH):
            batch = await self.embedder.embed(chunks[i : i + EMBED_BATCH])
            if batch is None:
                return None
            vectors.extend(batch)
        return vectors

    async def index_text(self, source_path: str, title: str, text: str, doc_type: str) -> str:
        """Index in-app content (notes, intel items) under a virtual ``scheme://id`` path."""
        sha = hashlib.sha256(text.encode()).hexdigest()
        existing = await self.db.fetchone(
            "SELECT id, sha256 FROM knowledge_documents WHERE source_path = ?", (source_path,)
        )
        if existing and existing["sha256"] == sha:
            return str(existing["id"])
        chunks = [c for c in chunk_text(text) if not find_sensitive(c)]
        vectors = await self._embed_chunks(chunks)
        doc_id = existing["id"] if existing else new_id()
        await self.db.atomic(
            lambda conn: self._write_doc(
                conn, doc_id, existing is not None, title, source_path, doc_type, None, sha, chunks, vectors
            )
        )
        return str(doc_id)

    def _write_doc(
        self,
        conn: sqlite3.Connection,
        doc_id: str,
        exists: bool,
        title: str,
        source_path: str,
        doc_type: str,
        workspace_id: str | None,
        sha: str,
        chunks: list[str],
        vectors: list[list[float]] | None,
    ) -> None:
        if exists:
            self._delete_chunks(conn, doc_id)
            conn.execute(
                "UPDATE knowledge_documents SET title = ?, sha256 = ?, chunk_count = ?, last_indexed_at = ?,"
                " workspace_id = ? WHERE id = ?",
                (title, sha, len(chunks), now_iso(), workspace_id, doc_id),
            )
        else:
            conn.execute(
                "INSERT INTO knowledge_documents(id, title, source_path, doc_type, workspace_id, sha256,"
                " chunk_count, last_indexed_at) VALUES (?,?,?,?,?,?,?,?)",
                (doc_id, title, source_path, doc_type, workspace_id, sha, len(chunks), now_iso()),
            )
        for idx, content in enumerate(chunks):
            cid = new_id()
            conn.execute(
                "INSERT INTO document_chunks(id, document_id, chunk_index, content, token_count, metadata_json)"
                " VALUES (?,?,?,?,?,?)",
                (cid, doc_id, idx, content, max(1, len(content) // 4), "{}"),
            )
            if vectors and self.db.vector_mode:
                conn.execute(
                    "INSERT INTO document_chunk_embeddings(chunk_id, embedding) VALUES (?, ?)",
                    (cid, serialize_vec(vectors[idx])),
                )

    def _delete_chunks(self, conn: sqlite3.Connection, doc_id: str) -> None:
        if self.db.vector_mode:
            conn.execute(
                "DELETE FROM document_chunk_embeddings WHERE chunk_id IN "
                "(SELECT id FROM document_chunks WHERE document_id = ?)",
                (doc_id,),
            )
        conn.execute("DELETE FROM document_chunks WHERE document_id = ?", (doc_id,))

    async def _remove_missing(self, root: str, seen: set[str]) -> int:
        prefix = root.rstrip("/") + "/"
        rows = await self.db.fetchall(
            "SELECT id, source_path FROM knowledge_documents WHERE source_path LIKE ? ESCAPE '\\'",
            (prefix.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%",),
        )
        stale = [r["id"] for r in rows if r["source_path"] not in seen]
        for doc_id in stale:
            await self.delete_document(doc_id)
        return len(stale)

    async def delete_document(self, doc_id: str) -> None:
        if not await self.db.fetchone("SELECT id FROM knowledge_documents WHERE id = ?", (doc_id,)):
            raise NotFound("Document not found.", details={"document_id": doc_id})

        def tx(conn: sqlite3.Connection) -> None:
            self._delete_chunks(conn, doc_id)
            conn.execute("DELETE FROM knowledge_documents WHERE id = ?", (doc_id,))

        await self.db.atomic(tx)

    async def list_documents(self, workspace_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
        if workspace_id:
            return await self.db.fetchall(
                "SELECT * FROM knowledge_documents WHERE workspace_id = ? ORDER BY last_indexed_at DESC LIMIT ?",
                (workspace_id, limit),
            )
        return await self.db.fetchall(
            "SELECT * FROM knowledge_documents ORDER BY last_indexed_at DESC LIMIT ?", (limit,)
        )

    # ---- retrieval ----
    async def search(self, query: str, *, k: int = 6, workspace_id: str | None = None) -> list[dict[str, Any]]:
        fts_ids: list[str] = []
        q = fts_query(query)
        if q:
            fts_ids = [
                r["chunk_id"]
                for r in await self.db.fetchall(
                    "SELECT chunk_id FROM document_chunks_fts WHERE document_chunks_fts MATCH ?"
                    " ORDER BY bm25(document_chunks_fts) LIMIT ?",
                    (q, CANDIDATES),
                )
            ]
        vec_ids: list[str] = []
        if self.db.vector_mode:
            vecs = await self.embedder.embed([query])
            if vecs and self.db.vector_mode == "blob":
                rows = await self.db.fetchall("SELECT chunk_id, embedding FROM document_chunk_embeddings")
                vec_ids = blob_knn([(r["chunk_id"], r["embedding"]) for r in rows], vecs[0], CANDIDATES)
            elif vecs:
                vec_ids = [
                    r["chunk_id"]
                    for r in await self.db.fetchall(
                        "SELECT chunk_id FROM document_chunk_embeddings WHERE embedding MATCH ? AND k = ?"
                        " ORDER BY distance",
                        (serialize_vec(vecs[0]), CANDIDATES),
                    )
                ]
        fused = rrf_merge(fts_ids, vec_ids)
        if not fused:
            return []
        rows = {
            r["chunk_id"]: r
            for r in await self.db.fetchall(
                "SELECT c.id AS chunk_id, c.chunk_index, c.content, d.id AS document_id, d.title, d.source_path,"  # noqa: S608
                " d.doc_type, d.workspace_id FROM document_chunks c JOIN knowledge_documents d ON d.id = c.document_id"
                f" WHERE c.id IN ({','.join('?' * len(fused))})",
                [i for i, _, _ in fused],
            )
        }
        out: list[dict[str, Any]] = []
        for cid, score, hits in fused:
            row = rows.get(cid)
            if row is None or (workspace_id and row["workspace_id"] != workspace_id):
                continue
            out.append(
                row
                | {
                    "score": round(score, 5),
                    "matched_by": [("fts", "vector")[h] for h in hits],
                    "citation": f"{row['source_path']}#chunk-{row['chunk_index']}",
                }
            )
            if len(out) >= k:
                break
        return out
