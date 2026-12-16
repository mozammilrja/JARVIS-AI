"""Security boundary tests (SECURITY-TEST-PLAN.md TC-SEC-*)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from jarvis.errors import PathOutsideRoot
from jarvis.security.path_guard import PathGuard
from tests.conftest import TOKEN


# ---------- transport ----------
def test_health_is_public_but_everything_else_needs_token(client: TestClient) -> None:
    anon = TestClient(client.app, base_url="http://127.0.0.1:8000")
    assert anon.get("/api/v1/health").status_code == 200
    r = anon.get("/api/v1/ready")
    assert r.status_code == 401 and r.json()["code"] == "ERR_AUTH_UNAUTHORIZED"
    r = anon.get("/api/v1/ready", headers={"Authorization": "Bearer wrong-token-wrong-token-wrong-token"})
    assert r.status_code == 401
    assert client.get("/api/v1/ready").status_code == 200


def test_rejects_non_loopback_host_dns_rebinding(client: TestClient) -> None:
    r = client.get("/api/v1/health", headers={"Host": "evil.example:8000"})
    assert r.status_code == 403 and r.json()["code"] == "ERR_AUTH_ORIGIN_DENIED"


def test_rejects_foreign_origin(client: TestClient) -> None:
    r = client.get("/api/v1/ready", headers={"Origin": "https://evil.example"})
    assert r.status_code == 403


def test_allows_tauri_origin(client: TestClient) -> None:
    assert client.get("/api/v1/ready", headers={"Origin": "tauri://localhost"}).status_code == 200


def test_body_size_cap(client: TestClient) -> None:
    r = client.post(
        "/api/v1/conversations", content=b"x" * (3 * 1024 * 1024), headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 413


# ---------- path guard ----------
def test_path_guard_blocks_traversal_symlink_and_secrets(tmp_path: Path, workspace: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("x")
    os.symlink(outside, workspace / "escape")
    (workspace / ".ssh").mkdir()
    (workspace / ".ssh" / "id_rsa").write_text("k")
    guard = PathGuard([workspace])

    assert guard.resolve(str(workspace / "notes.md")) == (workspace / "notes.md").resolve()
    for bad in (
        f"{workspace}/../outside/secret.txt",
        str(workspace / "escape" / "secret.txt"),
        str(outside / "secret.txt"),
        "relative/path",
        f"{workspace}/a\x00b",
        str(workspace / ".ssh" / "id_rsa"),
    ):
        with pytest.raises(PathOutsideRoot):
            guard.resolve(bad)


def test_file_tool_enforces_root_through_api(client: TestClient, workspace: Path) -> None:
    ok = client.post(
        "/api/v1/tools/execute", json={"tool": "file.read_text", "args": {"path": str(workspace / "notes.md")}}
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["result"]["content"] == "hello jarvis"
    assert ok.json()["untrusted"] is True
    bad = client.post("/api/v1/tools/execute", json={"tool": "file.read_text", "args": {"path": "/etc/passwd"}})
    assert bad.status_code == 403 and bad.json()["code"] == "ERR_SEC_PATH_OUTSIDE_ROOT"


# ---------- tool pipeline ----------
def test_unregistered_tool_rejected_and_audited(client: TestClient) -> None:
    r = client.post("/api/v1/tools/execute", json={"tool": "shell.run", "args": {"cmd": "rm -rf /"}})
    assert r.status_code == 404
    entries = client.get("/api/v1/audit").json()["entries"]
    assert any(e["target_resource"] == "shell.run" and e["outcome"] == "denied" for e in entries)


def test_command_injection_rejected_by_schema(client: TestClient) -> None:
    for payload in ("firefox.desktop; rm -rf ~", "$(reboot).desktop", "../../evil.desktop"):
        r = client.post("/api/v1/tools/execute", json={"tool": "desktop.launch_app", "args": {"desktop_id": payload}})
        assert r.status_code == 422, payload
    extra = client.post(
        "/api/v1/tools/execute", json={"tool": "desktop.notify", "args": {"title": "x", "shell": "bash -c id"}}
    )
    assert extra.status_code == 422


def test_launch_requires_allowlist(client: TestClient, platform) -> None:  # type: ignore[no-untyped-def]
    args = {"tool": "desktop.launch_app", "args": {"desktop_id": "firefox.desktop"}}
    r = client.post("/api/v1/tools/execute", json=args)
    assert r.status_code == 403 and r.json()["code"] == "ERR_SEC_POLICY_DENIED"
    assert client.patch("/api/v1/desktop/apps/firefox.desktop", json={"is_allowed": True}).status_code == 200
    r = client.post("/api/v1/tools/execute", json=args)
    assert r.status_code == 200, r.text
    assert platform.launched == ["firefox.desktop"]


def test_capability_check_blocks_unsupported(client: TestClient) -> None:
    r = client.post("/api/v1/tools/execute", json={"tool": "desktop.set_brightness", "args": {"percent": 50}})
    assert r.status_code == 501 and r.json()["code"] == "ERR_OS_CAPABILITY_UNSUPPORTED"


def test_approval_flow_is_bound_single_use(client: TestClient, platform) -> None:  # type: ignore[no-untyped-def]
    r = client.post("/api/v1/tools/execute", json={"tool": "desktop.power_action", "args": {"action": "reboot"}})
    assert r.status_code == 403 and r.json()["code"] == "ERR_SEC_APPROVAL_REQUIRED"
    approval_id = r.json()["details"]["approval_id"]
    assert not hasattr(platform, "power")

    pending = client.get("/api/v1/approvals", params={"status": "pending"}).json()["approvals"]
    assert pending[0]["id"] == approval_id and pending[0]["risk_tier"] == "critical"

    d = client.post(f"/api/v1/approvals/{approval_id}/decision", json={"approve": True}).json()
    assert d["execution"]["outcome"] == "approved"
    assert platform.power == "reboot"
    again = client.post(f"/api/v1/approvals/{approval_id}/decision", json={"approve": True})
    assert again.status_code == 422  # already decided; cannot replay


async def test_approval_rejects_different_args(services) -> None:  # type: ignore[no-untyped-def]
    from jarvis.errors import ApprovalRequired, PolicyDenied

    ex = services.executor
    with pytest.raises(ApprovalRequired) as info:
        await ex.execute("desktop.power_action", {"action": "suspend"})
    aid = info.value.details["approval_id"]
    await services.approvals.decide(aid, True)
    with pytest.raises(PolicyDenied):  # approved "suspend" cannot authorize "poweroff"
        await ex.execute("desktop.power_action", {"action": "poweroff"}, approval_id=aid)
    await ex.execute("desktop.power_action", {"action": "suspend"}, approval_id=aid)
    with pytest.raises(PolicyDenied):  # single use
        await ex.execute("desktop.power_action", {"action": "suspend"}, approval_id=aid)


async def test_expired_approval_cannot_be_used(services) -> None:  # type: ignore[no-untyped-def]
    from jarvis.errors import ApprovalRequired, PolicyDenied

    with pytest.raises(ApprovalRequired) as info:
        await services.executor.execute("desktop.power_action", {"action": "suspend"})
    aid = info.value.details["approval_id"]
    await services.approvals.decide(aid, True)
    await services.db.execute("UPDATE approval_requests SET expires_at = '2000-01-01T00:00:00Z' WHERE id = ?", (aid,))
    with pytest.raises(PolicyDenied, match="expired"):
        await services.executor.execute("desktop.power_action", {"action": "suspend"}, approval_id=aid)


def test_user_override_tightens_policy(client: TestClient) -> None:
    assert client.put("/api/v1/tools/desktop.notify/override", json={"mode": "disabled"}).status_code == 200
    r = client.post("/api/v1/tools/execute", json={"tool": "desktop.notify", "args": {"title": "hi"}})
    assert r.status_code == 403
    client.put("/api/v1/tools/desktop.notify/override", json={"mode": "force_approval"})
    r = client.post("/api/v1/tools/execute", json={"tool": "desktop.notify", "args": {"title": "hi"}})
    assert r.json()["code"] == "ERR_SEC_APPROVAL_REQUIRED"


# ---------- emergency stop ----------
def test_emergency_stop_blocks_and_clears(client: TestClient) -> None:
    client.post("/api/v1/tools/execute", json={"tool": "desktop.power_action", "args": {"action": "suspend"}})
    r = client.post("/api/v1/security/emergency-stop", json={"action": "engage"})
    assert r.json()["engaged"] is True
    assert client.get("/api/v1/approvals", params={"status": "pending"}).json()["approvals"] == []
    blocked = client.post("/api/v1/tools/execute", json={"tool": "system.get_metrics", "args": {}})
    assert blocked.status_code == 409 and blocked.json()["code"] == "ERR_SEC_EMERGENCY_STOP_ACTIVE"
    client.post("/api/v1/security/emergency-stop", json={"action": "clear"})
    assert client.post("/api/v1/tools/execute", json={"tool": "system.get_metrics", "args": {}}).status_code == 200


# ---------- audit ----------
def test_audit_chain_detects_tampering(client: TestClient, services) -> None:  # type: ignore[no-untyped-def]
    for _ in range(3):
        client.post("/api/v1/tools/execute", json={"tool": "system.get_metrics", "args": {}})
    assert client.get("/api/v1/audit/verify").json()["valid"] is True
    with pytest.raises(Exception, match="append-only"):
        services.db.execute_sync("UPDATE audit_logs SET outcome = 'allowed' WHERE seq = 2")
    # Simulate an attacker bypassing the trigger.
    services.db.execute_sync("DROP TRIGGER audit_logs_no_update")
    services.db.execute_sync("UPDATE audit_logs SET actor = 'someone-else' WHERE seq = 2")
    result = client.get("/api/v1/audit/verify").json()
    assert result == {"valid": False, "checked": 1, "broken_at_seq": 2}


def test_audit_redacts_secrets(client: TestClient) -> None:
    client.post(
        "/api/v1/tools/execute",
        json={"tool": "desktop.notify", "args": {"title": "key", "body": "api_key=sk-abcdefghijklmnopqrstu"}},
    )
    entries = client.get("/api/v1/audit").json()["entries"]
    assert all("sk-abcdefghijklmnopqrstu" not in e["details_redacted_json"] for e in entries)


def test_websocket_requires_auth_frame(client: TestClient) -> None:
    with client.websocket_connect("ws://127.0.0.1:8000/ws/v1/events") as ws:
        ws.send_json({"type": "auth", "token": "bad"})
        with pytest.raises(Exception):  # noqa: B017 - server closes with 4001
            ws.receive_json()
    with client.websocket_connect("ws://127.0.0.1:8000/ws/v1/events") as ws:
        ws.send_json({"type": "auth", "token": TOKEN})
        assert ws.receive_json()["type"] == "auth.ok"
