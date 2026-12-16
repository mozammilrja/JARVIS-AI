"""Production self-test, locked keyring and startup behavior."""

import asyncio
import json
import sqlite3
import threading
from unittest.mock import Mock

import jeepney.io.blocking
import pytest
from jeepney import MessageFlag

from jarvis import main
from jarvis.security.keyring import KeyringStore


def test_sidecar_check(capsys: pytest.CaptureFixture[str]) -> None:
    if not hasattr(sqlite3.Connection, "enable_load_extension"):
        # Release gate: a sidecar on an interpreter that cannot load sqlite-vec must fail the check.
        with pytest.raises(SystemExit, match="sqlite-vec"):
            main.main(["--check"])
        return
    main.main(["--check"])
    result = json.loads(capsys.readouterr().out)
    assert result["sqlite_vec"]
    assert "0001_initial" in result["migrations"]


@pytest.mark.parametrize("locked", [True, False])
async def test_ready_does_not_unlock_keyring(monkeypatch: pytest.MonkeyPatch, locked: bool) -> None:
    conn = Mock()
    conn.send_and_get_reply.return_value.body = (("b", locked),)
    monkeypatch.setattr(jeepney.io.blocking, "open_dbus_connection", lambda: conn)
    assert await KeyringStore().available() is not locked
    conn.close.assert_called_once()
    probe = conn.send_and_get_reply.call_args.args[0]
    assert probe.header.flags & MessageFlag.no_auto_start
    assert probe.body == ("org.freedesktop.Secret.Collection", "Locked")


async def test_ready_does_not_block_on_keyring_service(monkeypatch: pytest.MonkeyPatch) -> None:
    store = KeyringStore()
    unblock = threading.Event()
    probe = Mock(side_effect=lambda: unblock.wait(3))
    monkeypatch.setattr(store, "_available_sync", probe)
    try:
        assert await asyncio.gather(store.available(), store.available()) == [False, False]
        probe.assert_called_once()
    finally:
        unblock.set()
