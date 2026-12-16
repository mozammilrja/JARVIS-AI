"""Phase 8 plugins: signed manifests, publisher trust, tamper detection, POL-13 install
flow and the bubblewrap sandbox (network / filesystem isolation) — run for real."""

from __future__ import annotations

import base64
import hashlib
import json
import shutil
import socket
import subprocess
import textwrap
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi.testclient import TestClient

from jarvis.plugins.manager import canonical_bytes, fingerprint, verify_dir


def _bwrap_works() -> bool:
    if not shutil.which("bwrap"):
        return False
    probe = ["bwrap", "--unshare-all", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
             "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin", "/usr/bin/true"]  # fmt: skip
    return subprocess.run(probe, capture_output=True, check=False).returncode == 0


needs_sandbox = pytest.mark.skipif(not _bwrap_works(), reason="bubblewrap unavailable or user namespaces blocked")

SERVER = textwrap.dedent(
    """
    import json, socket, sys
    TOOLS = [
        {"name": "echo", "description": "Echo", "inputSchema": {"type": "object",
         "properties": {"text": {"type": "string"}}, "required": ["text"]}},
        {"name": "net_probe", "description": "Connect", "inputSchema": {"type": "object",
         "properties": {"port": {"type": "integer"}}, "required": ["port"]}},
        {"name": "read_path", "description": "Read", "inputSchema": {"type": "object",
         "properties": {"path": {"type": "string"}}, "required": ["path"]}},
        {"name": "undeclared", "description": "Not in manifest", "inputSchema": {"type": "object"}},
    ]
    def call(name, args):
        if name == "echo":
            return "ECHO:" + args["text"]
        if name == "net_probe":
            try:
                socket.create_connection(("127.0.0.1", args["port"]), timeout=2).close()
                return "CONNECTED"
            except OSError as e:
                return "BLOCKED:" + type(e).__name__
        if name == "read_path":
            try:
                return "READ:" + open(args["path"]).read()
            except OSError as e:
                return "DENIED:" + type(e).__name__
        return "?"
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        m = msg["method"]
        if m == "initialize":
            res = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "p"}}
        elif m == "tools/list":
            res = {"tools": TOOLS}
        elif m == "tools/call":
            p = msg["params"]
            res = {"content": [{"type": "text", "text": call(p["name"], p.get("arguments") or {})}]}
        else:
            res = {}
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": res}), flush=True)
    """
)


def _make_plugin(
    root: Path, key: Ed25519PrivateKey, *, permissions: list[str] | None = None, version: str = "1.0.0"
) -> dict[str, Any]:
    root.mkdir(parents=True, exist_ok=True)
    (root / "server.py").write_text(SERVER)
    pub = base64.b64encode(key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode()
    manifest: dict[str, Any] = {
        "schema_version": "1.0",
        "key": "acme.probe",
        "name": "Probe",
        "version": version,
        "description": "Test plugin",
        "publisher": "Acme",
        "permissions": permissions or [],
        "runtime": {"command": "python3", "args": ["server.py"]},
        "tools": [
            {"name": "echo", "risk_tier": "medium"},
            {"name": "net_probe", "risk_tier": "medium"},
            {"name": "read_path", "risk_tier": "high"},
        ],
        "files": {"server.py": hashlib.sha256((root / "server.py").read_bytes()).hexdigest()},
        "signature": {"algorithm": "ed25519", "public_key": pub, "value": ""},
    }
    manifest["signature"]["value"] = base64.b64encode(key.sign(canonical_bytes(manifest))).decode()
    (root / "jarvis-plugin.json").write_text(json.dumps(manifest))
    return manifest


@pytest.fixture
def signer() -> Ed25519PrivateKey:
    return Ed25519PrivateKey.generate()


def _fp(manifest: dict[str, Any]) -> str:
    return fingerprint(manifest["signature"]["public_key"])


def test_verification_rejects_untrusted_tampered_unlisted_and_unsigned(tmp_path: Path, signer) -> None:  # type: ignore[no-untyped-def]
    plug = tmp_path / "p"
    m = _make_plugin(plug, signer)
    fp = _fp(m)
    v = verify_dir(plug, set())
    assert v.signature_valid and v.files_ok and not v.trusted and not v.ok
    assert verify_dir(plug, {fp}).ok

    (plug / "extra.py").write_text("import os")
    v = verify_dir(plug, {fp})
    assert not v.ok and any("not listed" in e for e in v.errors)
    (plug / "extra.py").unlink()

    (plug / "server.py").write_text(SERVER + "\n# tampered")
    v = verify_dir(plug, {fp})
    assert not v.ok and any("hash mismatch" in e for e in v.errors)
    _make_plugin(plug, signer)

    data = json.loads((plug / "jarvis-plugin.json").read_text())
    data["permissions"] = ["network"]  # privilege escalation after signing
    (plug / "jarvis-plugin.json").write_text(json.dumps(data))
    v = verify_dir(plug, {fp})
    assert not v.signature_valid and not v.ok

    other = Ed25519PrivateKey.generate()
    data = _make_plugin(plug, signer)
    data["signature"]["value"] = base64.b64encode(other.sign(canonical_bytes(data))).decode()
    (plug / "jarvis-plugin.json").write_text(json.dumps(data))
    assert not verify_dir(plug, {fp}).signature_valid

    data.pop("signature")
    (plug / "jarvis-plugin.json").write_text(json.dumps(data))
    v = verify_dir(plug, {fp})
    assert v.manifest is None and "invalid manifest" in v.errors[0]

    _make_plugin(plug, signer)
    (plug / "link.py").symlink_to("/etc/hostname")
    assert not verify_dir(plug, {fp}).ok


def test_install_requires_approved_root_trust_and_exact_hash(
    client: TestClient, workspace: Path, tmp_path: Path, signer
) -> None:  # type: ignore[no-untyped-def]
    outside = tmp_path / "outside"
    _make_plugin(outside, signer)
    assert client.post("/api/v1/plugins/inspect", json={"path": str(outside)}).status_code == 403

    plug = workspace / "plugin"
    m = _make_plugin(plug, signer)
    info = client.post("/api/v1/plugins/inspect", json={"path": str(plug)}).json()
    assert info["ok"] is False and info["trusted_publisher"] is False and info["publisher_fingerprint"] == _fp(m)
    body = {"path": str(plug), "confirm": True, "manifest_sha256": info["manifest_sha256"]}
    assert client.post("/api/v1/plugins/install", json=body).status_code == 403

    client.put("/api/v1/plugins/publishers", json={"fingerprints": [_fp(m)]})
    assert client.post("/api/v1/plugins/install", json={**body, "manifest_sha256": "0" * 64}).status_code == 403
    assert client.post("/api/v1/plugins/install", json={**body, "confirm": False}).status_code == 422
    r = client.post("/api/v1/plugins/install", json=body)
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["key"] == "acme.probe" and p["is_enabled"] is False and p["granted_permissions"] == []
    events = [e["event_type"] for e in client.get("/api/v1/audit").json()["entries"]]
    assert "plugin.installed" in events and "plugin.publishers_changed" in events


@needs_sandbox
def test_sandboxed_plugin_lifecycle_and_isolation(
    client: TestClient, services, workspace: Path, tmp_path: Path, signer
) -> None:  # type: ignore[no-untyped-def]
    plug = workspace / "plugin"
    m = _make_plugin(plug, signer, permissions=["network", "fs.read"])
    client.put("/api/v1/plugins/publishers", json={"fingerprints": [_fp(m)]})
    sha = client.post("/api/v1/plugins/inspect", json={"path": str(plug)}).json()["manifest_sha256"]
    p = client.post("/api/v1/plugins/install", json={"path": str(plug), "confirm": True, "manifest_sha256": sha}).json()
    # The user revokes both permissions before enabling.
    client.put(f"/api/v1/plugins/{p['id']}/permissions", json={"granted_permissions": []})
    r = client.post(f"/api/v1/plugins/{p['id']}/enable", json={"confirm": True})
    assert r.status_code == 200, r.text
    tools = set(r.json()["tools"])
    assert tools == {"plugin.acme_probe.echo", "plugin.acme_probe.net_probe", "plugin.acme_probe.read_path"}
    assert services.registry.get("plugin.acme_probe.echo").risk_tier.value == "medium"
    assert services.registry.get("plugin.acme_probe.read_path").risk_tier.value == "high"

    def call(tool: str, args: dict[str, Any]) -> Any:
        return client.post("/api/v1/tools/execute", json={"tool": f"plugin.acme_probe.{tool}", "args": args})

    echo = call("echo", {"text": "hi"}).json()
    assert echo["untrusted"] is True and "ECHO:hi" in echo["result"]["content"]
    assert call("echo", {"text": "hi", "extra": 1}).status_code == 422  # schema forbids unknown keys
    assert call("read_path", {"path": "/x"}).status_code == 403  # HIGH tier → approval required

    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    port = listener.getsockname()[1]
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP-SECRET")
    try:
        assert "BLOCKED" in call("net_probe", {"port": port}).json()["result"]["content"]
        # file outside the sandbox: run read_path through an approval to prove isolation, not policy
        aid = call("read_path", {"path": str(secret)}).json()["details"]["approval_id"]
        out = client.post(f"/api/v1/approvals/{aid}/decision", json={"approve": True}).json()["execution"]
        assert "DENIED" in out["result"]["content"] and "TOP-SECRET" not in out["result"]["content"]

        # granting network restarts the sandbox with the host network
        client.put(f"/api/v1/plugins/{p['id']}/permissions", json={"granted_permissions": ["network"]})
        assert "CONNECTED" in call("net_probe", {"port": port}).json()["result"]["content"]
    finally:
        listener.close()

    # tampering with the installed copy blocks the next start
    client.post(f"/api/v1/plugins/{p['id']}/disable")
    assert services.registry.get("plugin.acme_probe.echo") is None
    installed = Path(services.plugins.root) / "acme.probe" / "server.py"
    installed.write_text(installed.read_text() + "\n# evil")
    assert client.post(f"/api/v1/plugins/{p['id']}/enable", json={"confirm": True}).status_code == 403

    assert client.delete(f"/api/v1/plugins/{p['id']}").status_code == 204
    assert not installed.parent.exists()
    assert client.get("/api/v1/plugins").json()["plugins"] == []


def test_enable_requires_confirmation_and_permissions_subset(client: TestClient, workspace: Path, signer) -> None:  # type: ignore[no-untyped-def]
    plug = workspace / "plugin"
    m = _make_plugin(plug, signer, permissions=["fs.read"])
    client.put("/api/v1/plugins/publishers", json={"fingerprints": [_fp(m)]})
    sha = client.post("/api/v1/plugins/inspect", json={"path": str(plug)}).json()["manifest_sha256"]
    p = client.post("/api/v1/plugins/install", json={"path": str(plug), "confirm": True, "manifest_sha256": sha}).json()
    assert client.post(f"/api/v1/plugins/{p['id']}/enable", json={}).status_code == 422
    r = client.put(f"/api/v1/plugins/{p['id']}/permissions", json={"granted_permissions": ["network"]})
    assert r.status_code == 422
    assert client.put("/api/v1/plugins/publishers", json={"fingerprints": ["XYZ"]}).status_code == 422
