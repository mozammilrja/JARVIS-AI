"""POC-05: Ollama TTFT, tokens/s, tool-call JSON validity, load/unload timings."""
import json, statistics, sys, time
import httpx
URL = "http://127.0.0.1:11434"
TOOLS = [{"type": "function", "function": {"name": "desktop.set_volume", "description": "Set speaker volume percent.",
          "parameters": {"type": "object", "properties": {"percent": {"type": "integer", "minimum": 0, "maximum": 100}},
                         "required": ["percent"]}}},
         {"type": "function", "function": {"name": "system.get_metrics", "description": "Get CPU/RAM usage.",
          "parameters": {"type": "object", "properties": {}}}}]
TOOL_PROMPTS = ["Set the volume to 30 percent.", "How much RAM am I using right now?", "Turn volume down to 10",
                "Please set my speaker volume at 75%", "What's my CPU load?"]
EXPECT = ["desktop.set_volume", "system.get_metrics", "desktop.set_volume", "desktop.set_volume", "system.get_metrics"]
def bench(model):
    c = httpx.Client(timeout=300)
    c.post(f"{URL}/api/generate", json={"model": model, "keep_alive": 0})  # ensure unloaded
    time.sleep(1)
    t = time.perf_counter(); r = c.post(f"{URL}/api/generate", json={"model": model, "prompt": "", "keep_alive": "5m"}); load_s = time.perf_counter() - t
    ttfts, tps = [], []
    for prompt in ["Explain what a Wayland compositor does in two sentences.", "Give three tips for Python async code.", "Namaste! Aap kaise ho? Reply in Hinglish briefly."]:
        t0 = time.perf_counter(); first = None; final = None
        with c.stream("POST", f"{URL}/api/chat", json={"model": model, "messages": [{"role": "user", "content": prompt}], "stream": True, "options": {"num_predict": 128}}) as resp:
            for line in resp.iter_lines():
                if not line: continue
                d = json.loads(line)
                if first is None and d.get("message", {}).get("content"): first = time.perf_counter() - t0
                if d.get("done"): final = d
        ttfts.append(first * 1000); tps.append(final["eval_count"] / (final["eval_duration"] / 1e9))
    valid = correct = 0
    for p, exp in zip(TOOL_PROMPTS, EXPECT):
        d = c.post(f"{URL}/api/chat", json={"model": model, "messages": [{"role": "user", "content": p}], "tools": TOOLS, "stream": False}).json()
        calls = d.get("message", {}).get("tool_calls") or []
        if calls and isinstance(calls[0].get("function", {}).get("arguments"), dict): valid += 1
        if calls and calls[0]["function"]["name"] == exp: correct += 1
    ps = c.get(f"{URL}/api/ps").json()
    vram = next((m.get("size_vram") for m in ps.get("models", []) if m["name"].startswith(model)), None)
    size = next((m.get("size") for m in ps.get("models", []) if m["name"].startswith(model)), None)
    t = time.perf_counter(); c.post(f"{URL}/api/generate", json={"model": model, "keep_alive": 0}); unload_s = time.perf_counter() - t
    return {"model": model, "cold_load_s": round(load_s, 2), "ttft_ms_median": round(statistics.median(ttfts)),
            "tokens_per_s_median": round(statistics.median(tps), 1), "tool_call_valid": f"{valid}/{len(TOOL_PROMPTS)}",
            "tool_call_correct": f"{correct}/{len(TOOL_PROMPTS)}", "loaded_size_mb": size and size // 1048576,
            "vram_mb": vram and vram // 1048576, "unload_s": round(unload_s, 2)}
out = [bench(m) for m in sys.argv[1:]]
print(json.dumps(out, indent=1))
