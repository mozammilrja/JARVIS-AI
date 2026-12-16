"""OS keyring access via Secret Service / libsecret (SECRET-MANAGEMENT.md, SEC-006).

Secrets never touch SQLite or logs; tables hold only a ``keyring_ref``. POC-06
verified read/write on GNOME Keyring. When the collection is locked or the service is
absent, ``available()`` is False and cloud features stay disabled.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterator
from contextlib import closing, contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from secretstorage import Collection

log = logging.getLogger(__name__)
APP_ATTR = "jarvis-ai"


class KeyringStore:
    def __init__(self) -> None:
        self._probe: asyncio.Task[bool] | None = None

    @contextmanager
    def _collection(self) -> Iterator[Collection]:
        import secretstorage

        with closing(secretstorage.dbus_init()) as conn:
            col = secretstorage.get_default_collection(conn)
            if col.is_locked():
                col.unlock()
                if col.is_locked():
                    raise RuntimeError("keyring is locked")
            yield col

    def _available_sync(self) -> bool:
        try:
            from jeepney import DBusAddress, MessageFlag, Properties
            from jeepney.io.blocking import open_dbus_connection

            # A readiness check must never activate Secret Service or create/unlock a collection.
            collection = DBusAddress(
                "/org/freedesktop/secrets/aliases/default",
                "org.freedesktop.secrets",
                "org.freedesktop.Secret.Collection",
            )
            message = Properties(collection).get("Locked")
            message.header.flags |= MessageFlag.no_auto_start
            with closing(open_dbus_connection()) as conn:
                return conn.send_and_get_reply(message, timeout=0.2).body == (("b", False),)
        except Exception as exc:
            log.info("keyring unavailable: %s", type(exc).__name__)
            return False

    def _set_sync(self, ref: str, secret: str) -> None:
        with self._collection() as col:
            col.create_item(f"JARVIS: {ref}", {"application": APP_ATTR, "ref": ref}, secret.encode(), replace=True)

    def _get_sync(self, ref: str) -> str | None:
        with self._collection() as col:
            items = list(col.search_items({"application": APP_ATTR, "ref": ref}))
            return items[0].get_secret().decode() if items else None

    def _delete_sync(self, ref: str) -> bool:
        with self._collection() as col:
            items = list(col.search_items({"application": APP_ATTR, "ref": ref}))
            for it in items:
                it.delete()
            return bool(items)

    async def available(self) -> bool:
        # A slow desktop bus must neither stall startup nor allocate a new worker on every poll.
        if self._probe is None or self._probe.done():
            self._probe = asyncio.create_task(asyncio.to_thread(self._available_sync))
        try:
            return await asyncio.wait_for(asyncio.shield(self._probe), timeout=0.25)
        except TimeoutError:
            return False

    async def set(self, ref: str, secret: str) -> None:
        await asyncio.to_thread(self._set_sync, ref, secret)

    async def get(self, ref: str) -> str | None:
        return await asyncio.to_thread(self._get_sync, ref)

    async def delete(self, ref: str) -> bool:
        return await asyncio.to_thread(self._delete_sync, ref)
