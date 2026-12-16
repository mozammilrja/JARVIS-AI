from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from build_plugin import APP, ROOT, build, public_key, publisher, schema, workspace_path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from jarvis.developer.mcp import MCPConnection
from jarvis.errors import ToolFailed
from jarvis.plugins.manager import MANIFEST, sandbox_argv, verify_dir
from jarvis.security.keyring import KeyringStore
from jarvis_sdk import Plugin

EXAMPLE = ROOT / "examples" / "count"


def test_schema_and_reproducible_signature(tmp_path: Path) -> None:
    assert (ROOT / "manifest.schema.json").read_text() == schema() + "\n"
    key = Ed25519PrivateKey.generate()
    first, second = tmp_path / "first", tmp_path / "second"
    fp = build(EXAMPLE, first, key)
    assert fp == build(EXAMPLE, second, key)
    for name in [MANIFEST, APP]:
        assert (first / name).read_bytes() == (second / name).read_bytes()
    assert not verify_dir(first, set()).ok
    assert verify_dir(first, {fp}).ok
    (first / APP).write_bytes(b"changed")
    assert not verify_dir(first, {fp}).ok
    with pytest.raises(FileExistsError):
        build(EXAMPLE, first, key)


async def test_signing_key_stays_in_keyring() -> None:
    store = AsyncMock(spec=KeyringStore)
    store.get.return_value = None
    with pytest.raises(ValueError, match="not found"):
        await publisher(store, "demo", create=False)
    first = await publisher(store, "demo", create=True)
    store.get.return_value = store.set.await_args.args[1]
    with pytest.raises(ValueError, match="already exists"):
        await publisher(store, "demo", create=True)
    second = await publisher(store, "demo", create=False)
    assert public_key(first) == public_key(second)
    store.set.assert_awaited_once()


def test_refuse_links_traversal_and_reserved_fields(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "alias").symlink_to(EXAMPLE, target_is_directory=True)
    for path in ("alias", "../folder", "/etc"):
        with pytest.raises(ValueError):
            workspace_path(path)
    (tmp_path / "server.py").symlink_to(EXAMPLE / "server.py")
    metadata = json.loads((EXAMPLE / "plugin.json").read_text())
    key = Ed25519PrivateKey.generate()
    (tmp_path / "plugin.json").write_text(json.dumps(metadata))
    with pytest.raises(OSError):
        build(tmp_path, tmp_path / "out", key)
    (tmp_path / "plugin.json").write_text(json.dumps({**metadata, "runtime": {}}))
    with pytest.raises(ValueError, match="builder owns"):
        build(tmp_path, tmp_path / "out", key)
    assert not (tmp_path / "out").exists()


def test_input_validation_notifications_and_exception_redaction() -> None:
    plugin = Plugin("example.handler", "1.0.0")
    seen = []

    @plugin.tool("probe", "Shows validation", {"x": "integer"})
    def probe(x: int) -> str:
        seen.append(x)
        raise RuntimeError("private exception content")

    req = {"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "probe", "arguments": {"x": 4}}}
    assert plugin.respond(req) is None
    for args in [{"x": True}, {"x": "4"}, {"x": 1, "extra": 1}, {}]:
        result = plugin.respond({**req, "id": 1, "params": {"name": "probe", "arguments": args}})
        assert result and result["error"]["code"] == -32602
    assert not seen
    result = plugin.respond({**req, "id": 2})
    assert result and result["result"]["isError"]
    assert "private exception" not in str(result)
    assert seen == [4]


async def test_signed_example_over_sandboxed_stdio(tmp_path: Path) -> None:
    output = tmp_path / "example"
    fp = build(EXAMPLE, output, Ed25519PrivateKey.generate())
    verified = verify_dir(output, {fp})
    assert verified.ok and verified.manifest
    connection = MCPConnection("sdk-test", "Example", sandbox_argv(output, verified.manifest, [], []))
    try:
        await connection.start()
        assert connection.server_info["name"] == "example.count"
        listing = await connection.request("tools/list", {})
        tool = listing["tools"][0]
        assert tool["name"] == "count_words" and tool["inputSchema"]["additionalProperties"] is False
        with pytest.raises(ToolFailed, match="Invalid tool"):
            await connection.request("tools/call", {"name": "count_words", "arguments": {"text": 123}})
        result = await connection.request("tools/call", {"name": "count_words", "arguments": {"text": "hello दुनिया"}})
        assert result["content"] == [{"type": "text", "text": "2"}]
    finally:
        await connection.close()
