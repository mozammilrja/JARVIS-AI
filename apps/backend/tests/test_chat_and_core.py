from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict

from jarvis.ai.providers.base import ChatChunk
from jarvis.ai.tools.registry import RegistryError, RiskTier, ToolRegistry, ToolSpec
from jarvis.db.database import Database
from jarvis.events.bus import QUEUE_SIZE, EventBus
from tests.conftest import TOKEN


def _wait_done(client: TestClient, cid: str, timeout: float = 5.0) -> dict:  # type: ignore[type-arg]
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        conv = client.get(f"/api/v1/conversations/{cid}").json()
        if not conv["is_generating"] and any(m["role"] == "assistant" for m in conv["messages"]):
            return conv
        time.sleep(0.05)
    raise AssertionError("generation did not finish")


def test_migrations_idempotent_and_checksummed(tmp_path) -> None:  # type: ignore[no-untyped-def]
    db = Database(tmp_path / "x.db")
    applied = db.migrate()
    assert applied[:3] == ["0001_initial", "0002_indexes_fts", "0003_audit_hash_chain"]
    assert applied == sorted(applied) and len(applied) == len(set(applied))
    assert db.migrate() == []
    db.execute_sync("UPDATE schema_migrations SET checksum = 'x' WHERE version = 1")
    with pytest.raises(RuntimeError, match="modified"):
        db.migrate()


def test_chat_streams_and_persists(client: TestClient, provider) -> None:  # type: ignore[no-untyped-def]
    provider.script = [
        [
            ChatChunk(delta="Hello "),
            ChatChunk(delta="there."),
            ChatChunk(done=True, prompt_tokens=12, completion_tokens=3),
        ]
    ]
    conv = client.post("/api/v1/conversations", json={}).json()
    with client.websocket_connect("ws://127.0.0.1:8000/ws/v1/events") as ws:
        ws.send_json({"type": "auth", "token": TOKEN})
        ws.receive_json()
        ws.send_json({"type": "subscribe", "topics": ["chat.*"]})
        assert ws.receive_json()["type"] == "subscribed"
        r = client.post(f"/api/v1/conversations/{conv['id']}/messages", json={"content": "hi jarvis"})
        assert r.status_code == 202
        topics, deltas = [], []
        while True:
            ev = ws.receive_json()
            topics.append(ev["topic"])
            if ev["topic"] == "chat.stream.delta":
                deltas.append(ev["payload"]["delta"])
            if ev["topic"] == "chat.stream.completed":
                break
    assert topics[0] == "chat.stream.started" and "".join(deltas) == "Hello there."
    done = _wait_done(client, conv["id"])
    assert [m["role"] for m in done["messages"]] == ["user", "assistant"]
    assert done["messages"][1]["content"] == "Hello there." and done["title"] == "hi jarvis"
    usage = client.get("/api/v1/ai/usage").json()["by_model"]
    assert usage[0]["completion_tokens"] == 3
    # Full-text search over message history.
    found = client.get("/api/v1/conversations", params={"q": "there"}).json()["conversations"]
    assert found and found[0]["id"] == conv["id"]


def test_chat_tool_call_loop(client: TestClient, provider, platform) -> None:  # type: ignore[no-untyped-def]
    provider.script = [
        [
            ChatChunk(tool_calls=[{"function": {"name": "desktop.set_volume", "arguments": {"percent": 25}}}]),
            ChatChunk(done=True),
        ],
        [ChatChunk(delta="Volume set to 25%."), ChatChunk(done=True)],
    ]
    conv = client.post("/api/v1/conversations", json={}).json()
    client.post(f"/api/v1/conversations/{conv['id']}/messages", json={"content": "volume 25"})
    done = _wait_done(client, conv["id"])
    assert platform.volume["percent"] == 25
    roles = [m["role"] for m in done["messages"]]
    assert roles == ["user", "assistant", "tool", "assistant"]
    assert done["messages"][-1]["content"] == "Volume set to 25%."
    second_call_msgs = provider.calls[1]["messages"]
    assert any(m["role"] == "tool" and '"percent": 25' in m["content"] for m in second_call_msgs)


def test_chat_tool_requiring_approval_halts(client: TestClient, provider) -> None:  # type: ignore[no-untyped-def]
    provider.script = [
        [
            ChatChunk(tool_calls=[{"function": {"name": "desktop.power_action", "arguments": {"action": "poweroff"}}}]),
            ChatChunk(done=True),
        ]
    ]
    conv = client.post("/api/v1/conversations", json={}).json()
    client.post(f"/api/v1/conversations/{conv['id']}/messages", json={"content": "shut down"})
    done = _wait_done(client, conv["id"])
    tool_msg = next(m for m in done["messages"] if m["role"] == "tool")
    assert "approval_required" in tool_msg["content"]
    assert len(provider.calls) == 1  # loop halted; model was not re-invoked
    assert client.get("/api/v1/approvals", params={"status": "pending"}).json()["approvals"]


def test_emergency_stop_cancels_generation(client: TestClient, provider) -> None:  # type: ignore[no-untyped-def]
    provider.delay = 0.2
    provider.script = [[ChatChunk(delta=f"t{i} ") for i in range(50)] + [ChatChunk(done=True)]]
    conv = client.post("/api/v1/conversations", json={}).json()
    client.post(f"/api/v1/conversations/{conv['id']}/messages", json={"content": "long"})
    time.sleep(0.5)
    client.post("/api/v1/security/emergency-stop", json={"action": "engage"})
    done = _wait_done(client, conv["id"])
    assert done["messages"][-1]["status"] == "cancelled"
    r = client.post(f"/api/v1/conversations/{conv['id']}/messages", json={"content": "again"})
    assert r.status_code == 409


def test_conversation_crud(client: TestClient) -> None:
    c = client.post("/api/v1/conversations", json={"title": "Plan"}).json()
    assert client.patch(f"/api/v1/conversations/{c['id']}", json={"is_pinned": True}).json()["is_pinned"] == 1
    assert client.delete(f"/api/v1/conversations/{c['id']}").status_code == 204
    assert client.get(f"/api/v1/conversations/{c['id']}").status_code == 404


def test_registry_startup_validation() -> None:
    class Loose(BaseModel):
        x: int = 0

    class Tight(BaseModel):
        model_config = ConfigDict(extra="forbid")

    async def h(a, c):  # type: ignore[no-untyped-def]
        return {}

    reg = ToolRegistry()
    with pytest.raises(RegistryError, match="extra='forbid'"):
        reg.register(ToolSpec("a.b", "d", RiskTier.LOW, "POL-01", Loose, h))
    with pytest.raises(RegistryError, match="DENY"):
        reg.register(ToolSpec("shell.run", "d", RiskTier.CRITICAL, "POL-04", Tight, h))
    with pytest.raises(RegistryError, match="below policy"):
        reg.register(ToolSpec("file.delete", "d", RiskTier.LOW, "POL-07", Tight, h))
    with pytest.raises(RegistryError, match="invalid tool name"):
        reg.register(ToolSpec("Bad Name", "d", RiskTier.LOW, "POL-01", Tight, h))


def test_event_bus_never_drops_critical() -> None:
    bus = EventBus()
    sub = bus.subscribe(["*"])
    bus.publish("approval.requested", {"n": 0})
    for i in range(QUEUE_SIZE * 2):
        bus.publish("system.metrics.updated", {"n": i})
    assert len(sub) == QUEUE_SIZE
    assert any(e.topic == "approval.requested" for e in sub._items)


def test_metrics_and_processes(client: TestClient) -> None:
    m = client.get("/api/v1/system/metrics").json()["current"]
    assert 0 <= m["cpu_percent"] <= 100 and m["ram_total_mb"] > 0
    procs = client.get("/api/v1/system/processes", params={"limit": 5}).json()["processes"]
    assert len(procs) == 5


def test_settings_patch_validates(client: TestClient) -> None:
    ok = client.patch("/api/v1/settings", json={"values": {"ai.default_chat_model": "qwen2.5:3b"}})
    assert ok.json()["ai.default_chat_model"] == "qwen2.5:3b"
    bad = client.patch("/api/v1/settings", json={"values": {"security.approved_fs_roots": ["/"]}})
    assert bad.status_code == 422


def test_fs_roots_rejects_broad_paths(client: TestClient, tmp_path) -> None:  # type: ignore[no-untyped-def]
    assert client.put("/api/v1/security/fs-roots", json={"roots": ["/"]}).status_code == 422
    assert client.put("/api/v1/security/fs-roots", json={"roots": ["/etc"]}).status_code == 422
    r = client.put("/api/v1/security/fs-roots", json={"roots": [str(tmp_path)]})
    assert r.status_code == 200 and str(tmp_path) in r.json()["roots"]
