"""OS keyring access via Secret Service / libsecret (SECRET-MANAGEMENT.md, SEC-006).

Secrets never touch SQLite or logs; tables hold only a ``keyring_ref``. POC-06
verified read/write on GNOME Keyring. When the collection is locked or the service is
absent, ``available()`` is False and cloud features stay disabled.
"""

from __future__ import annotations

import asyncio
import logging

log = logging.getLogger(__name__)
APP_ATTR = "jarvis-ai"


class KeyringStore:
    def _collection(self):  # type: ignore[no-untyped-def]
        import secretstorage

        conn = secretstorage.dbus_init()
        col = secretstorage.get_default_collection(conn)
        if col.is_locked():
            col.unlock()
            if col.is_locked():
                raise RuntimeError("keyring is locked")
        return col

    def _available_sync(self) -> bool:
        try:
            self._collection()
            return True
        except Exception as exc:
            log.info("keyring unavailable: %s", type(exc).__name__)
            return False

    def _set_sync(self, ref: str, secret: str) -> None:
        self._collection().create_item(
            f"JARVIS: {ref}", {"application": APP_ATTR, "ref": ref}, secret.encode(), replace=True
        )

    def _get_sync(self, ref: str) -> str | None:
        items = list(self._collection().search_items({"application": APP_ATTR, "ref": ref}))
        return items[0].get_secret().decode() if items else None

    def _delete_sync(self, ref: str) -> bool:
        items = list(self._collection().search_items({"application": APP_ATTR, "ref": ref}))
        for it in items:
            it.delete()
        return bool(items)

    async def available(self) -> bool:
        return await asyncio.to_thread(self._available_sync)

    async def set(self, ref: str, secret: str) -> None:
        await asyncio.to_thread(self._set_sync, ref, secret)

    async def get(self, ref: str) -> str | None:
        return await asyncio.to_thread(self._get_sync, ref)

    async def delete(self, ref: str) -> bool:
        return await asyncio.to_thread(self._delete_sync, ref)
