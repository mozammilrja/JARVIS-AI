"""POC-02: sqlite-vec + WAL + FTS5 hybrid query benchmark."""
import json, os, random, sqlite3, struct, sys, tempfile, time
import sqlite_vec, numpy as np
DIM = 384
def run(n):
    d = tempfile.mkdtemp(); db = sqlite3.connect(os.path.join(d, "t.db"))
    db.enable_load_extension(True); sqlite_vec.load(db); db.enable_load_extension(False)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute(f"CREATE VIRTUAL TABLE v USING vec0(embedding float[{DIM}])")
    db.execute("CREATE VIRTUAL TABLE f USING fts5(body, tokenize='unicode61')")
    rng = np.random.default_rng(1); vecs = rng.standard_normal((n, DIM), dtype=np.float32)
    words = "alpha beta gamma delta jarvis wayland sqlite rust python नमस्ते kaise ho".split()
    t = time.perf_counter()
    with db:
        db.executemany("INSERT INTO v(rowid, embedding) VALUES (?,?)", ((i+1, vecs[i].tobytes()) for i in range(n)))
        db.executemany("INSERT INTO f(rowid, body) VALUES (?,?)", ((i+1, " ".join(random.choices(words, k=8))) for i in range(n)))
    ins = time.perf_counter() - t
    q = rng.standard_normal(DIM, dtype=np.float32).tobytes()
    lat = []
    for _ in range(20):
        t = time.perf_counter()
        knn = db.execute("SELECT rowid, distance FROM v WHERE embedding MATCH ? AND k = 20", (q,)).fetchall()
        kw = db.execute("SELECT rowid FROM f WHERE f MATCH 'jarvis' LIMIT 20").fetchall()
        # reciprocal rank fusion
        s = {}
        for r, (rid, _) in enumerate(knn): s[rid] = s.get(rid, 0) + 1/(60+r)
        for r, (rid,) in enumerate(kw): s[rid] = s.get(rid, 0) + 1/(60+r)
        sorted(s, key=s.get, reverse=True)[:10]
        lat.append((time.perf_counter()-t)*1000)
    hindi = db.execute("SELECT count(*) FROM f WHERE f MATCH 'नमस्ते'").fetchone()[0]
    t = time.perf_counter(); m = vecs @ np.frombuffer(q, dtype=np.float32); np.argsort(-m)[:20]; npms = (time.perf_counter()-t)*1000
    return {"n": n, "insert_s": round(ins, 2), "hybrid_p50_ms": round(sorted(lat)[10], 2), "hybrid_max_ms": round(max(lat), 2),
            "numpy_fallback_ms": round(npms, 2), "hindi_fts_hits": hindi, "journal": db.execute("PRAGMA journal_mode").fetchone()[0]}
print(json.dumps({"python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version,
                  "vec_version": None, "results": [run(10_000), run(100_000)]}, indent=1))
