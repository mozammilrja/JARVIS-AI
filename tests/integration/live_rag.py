import asyncio, json, sys, tempfile, time
from pathlib import Path
from jarvis.app import build_services, load_persisted_state
from jarvis.config import Settings

async def main(root: str) -> None:
    d = Path(tempfile.mkdtemp())
    s = Settings(data_dir=d/"data", config_dir=d/"c", cache_dir=d/"ca", state_dir=d/"s", approved_fs_roots=(Path(root),))
    svc = build_services(s)
    await load_persisted_state(svc)
    t0 = time.perf_counter()
    job = svc.knowledge.start_index(root)
    await svc.knowledge.wait_idle()
    t_index = time.perf_counter() - t0
    out = {"job": job.public(), "index_s": round(t_index, 1), "embed_model": await svc.knowledge.embedder.model()}
    chunks = svc.db.fetchone_sync("SELECT count(*) n FROM document_chunks")["n"]
    vecs = svc.db.fetchone_sync("SELECT count(*) n FROM document_chunk_embeddings")["n"]
    out.update(chunks=chunks, vectors=vecs)
    qs = {"How is the audit log made tamper evident?": "SECURITY", "Which model runs on a 4GB GPU?": None,
          "what happens when emergency stop is pressed": None, "sqlite vector extension fallback": None}
    res = {}
    for q in qs:
        t = time.perf_counter(); hits = await svc.knowledge.search(q, k=3)
        res[q] = {"ms": round((time.perf_counter()-t)*1000), "top": [(h["title"], h["matched_by"]) for h in hits]}
    out["queries"] = res
    t = time.perf_counter(); job2 = svc.knowledge.start_index(root); await svc.knowledge.wait_idle()
    out["reindex_unchanged_s"] = round(time.perf_counter()-t, 2); out["reindex"] = {k: job2.public()[k] for k in ("indexed","skipped","removed")}
    print(json.dumps(out, indent=1))
    await svc.provider.aclose(); svc.db.close()

asyncio.run(main(sys.argv[1]))
