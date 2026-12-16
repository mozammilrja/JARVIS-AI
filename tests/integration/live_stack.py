"""Live integration check: real backend process + real Ollama + real Linux adapter.

Usage: .venv/bin/python -I tests/integration/live_stack.py
Writes JSON evidence to .jarvis/evidence/live-stack.json. Read-only desktop actions only.
"""
import asyncio, json, os, secrets, subprocess, sys, tempfile, time
from pathlib import Path
import httpx, websockets

ROOT = Path(__file__).resolve().parents[2]
PY = ROOT / ".venv/bin/python"


async def main() -> int:
    token = secrets.token_urlsafe(32)
    data = tempfile.mkdtemp(prefix="jarvis-live-")
    env = {**os.environ, "JARVIS_DATA_DIR": data, "JARVIS_FS_ROOTS": str(ROOT / "docs")}
    t0 = time.perf_counter()
    proc = subprocess.Popen([str(PY), "-m", "jarvis.main", "--token-stdin", "--port", "0"], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, text=True)
    proc.stdin.write(token + "\n"); proc.stdin.flush()
    port = json.loads(proc.stdout.readline())["port"]
    base = f"http://127.0.0.1:{port}"
    ev: dict = {"port": port}
    H = {"Authorization": f"Bearer {token}"}
    try:
        async with httpx.AsyncClient(base_url=base, headers=H, timeout=120) as c:
            for _ in range(100):
                try:
                    if (await c.get("/api/v1/health")).json()["status"] == "ok":
                        break
                except httpx.HTTPError:
                    pass
                await asyncio.sleep(0.05)
            ev["backend_ready_s"] = round(time.perf_counter() - t0, 2)
            ready = (await c.get("/api/v1/ready")).json()
            ev["ready"] = {k: ready[k] for k in ("database", "ai", "tools_registered", "keyring_available")}
            ev["platform_caps"] = ready["platform"]["capabilities"]
            ev["unauthenticated_status"] = (await httpx.AsyncClient(base_url=base).get("/api/v1/ready")).status_code
            apps = (await c.post("/api/v1/tools/execute", json={"tool": "desktop.list_apps", "args": {}})).json()
            ev["apps_discovered"] = apps["result"]["total"]
            ev["volume_read"] = (await c.post("/api/v1/tools/execute",
                                              json={"tool": "desktop.set_volume", "args": {}})).json()["result"]
            ev["read_outside_root"] = (await c.post("/api/v1/tools/execute", json={"tool": "file.read_text",
                                       "args": {"path": "/etc/passwd"}})).json()["code"]
            rec = (await c.get("/api/v1/ai/models")).json()["recommendation"]
            ev["model_recommendation"] = rec
            conv = (await c.post("/api/v1/conversations", json={})).json()
            async with websockets.connect(f"ws://127.0.0.1:{port}/ws/v1/events",
                                          origin="http://localhost:1420" if False else None) as ws:
                await ws.send(json.dumps({"type": "auth", "token": token}))
                assert json.loads(await ws.recv())["type"] == "auth.ok"
                await ws.send(json.dumps({"type": "subscribe", "topics": ["chat.*"]}))
                await ws.recv()
                t_send = time.perf_counter()
                await c.post(f"/api/v1/conversations/{conv['id']}/messages",
                             json={"content": "How much RAM am I using right now? Use your tools."})
                first_delta = None; tools = []; text = []
                while True:
                    msg = json.loads(await asyncio.wait_for(ws.recv(), 180))
                    if msg.get("type") != "event":
                        continue
                    t = msg["topic"]
                    if t == "chat.tool.started":
                        tools.append(msg["payload"]["tool"])
                    if t == "chat.stream.delta":
                        first_delta = first_delta or time.perf_counter() - t_send
                        text.append(msg["payload"]["delta"])
                    if t in ("chat.stream.completed", "chat.stream.error", "chat.stream.cancelled"):
                        ev["chat_final"] = msg["payload"]
                        break
            ev["chat_tools_called"] = tools
            ev["chat_first_delta_s"] = first_delta and round(first_delta, 2)
            ev["chat_answer"] = "".join(text)[:400]
            ev["audit_chain"] = (await c.get("/api/v1/audit/verify")).json()
        import psutil
        ev["backend_rss_mb"] = round(psutil.Process(proc.pid).memory_info().rss / 1048576, 1)
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        ev["exit_code"] = proc.returncode
    out = ROOT / ".jarvis/evidence/live-stack.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(ev, indent=1))
    print(json.dumps(ev, indent=1))
    ok = (ev["unauthenticated_status"] == 401 and ev["read_outside_root"] == "ERR_SEC_PATH_OUTSIDE_ROOT"
          and ev.get("chat_final", {}).get("status") == "completed" and ev["audit_chain"]["valid"])
    return 0 if ok else 1


sys.exit(asyncio.run(main()))
