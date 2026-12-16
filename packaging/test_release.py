"""Offline package validation tests. No system credentials or signing keys required."""

import hashlib
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from restore import restore
from update import check_version, swap, verify_digest


class ReleaseTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_rollback(self) -> None:
        target = self.root / "jarvis-ai.AppImage"
        target.write_bytes(b"old")
        target.chmod(0o755)
        release = self.root / "jarvis-ai_1.1.0_amd64.AppImage"
        release.write_bytes(b"new")
        checksums = self.root / "SHA256SUMS"
        checksums.write_text(f"{hashlib.sha256(b'new').hexdigest()}  {release.name}\n")
        check_version(release.name, "1.0.0", False)
        verify_digest(release, checksums)
        swap(release, target, False)
        self.assertEqual(target.read_bytes(), b"new")
        previous = self.root / "jarvis-ai.AppImage.prev"
        self.assertEqual(previous.read_bytes(), b"old")
        swap(previous, target, True)
        self.assertEqual(target.read_bytes(), b"old")
        self.assertEqual((self.root / "jarvis-ai.AppImage.failed").read_bytes(), b"new")

    def test_tampering(self) -> None:
        release = self.root / "jarvis-ai_1.1.0_amd64.deb"
        release.write_bytes(b"invalid")
        checksums = self.root / "SHA256SUMS"
        checksums.write_text(
            f"{hashlib.sha256(b'original').hexdigest()}  {release.name}\n"
        )
        with self.assertRaises(ValueError):
            verify_digest(release, checksums)
        for current in ["1.1.0", "1.1.1", "1.10.0"]:
            with self.assertRaises(ValueError):
                check_version(release.name, current, False)
        check_version(release.name, "1.10.0", True)
        target = self.root / "jarvis-ai.AppImage"
        target.symlink_to(release)
        with self.assertRaises(ValueError):
            swap(release, target, False)
        self.assertEqual(release.read_bytes(), b"invalid")

    def test_database_rollback(self) -> None:
        old = self.root / "pre-migration-0002-example.db"
        dest = self.root / "jarvis.db"
        for path, schema in [(old, 1), (dest, 2)]:
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE schema_migrations(version)")
                db.execute("INSERT INTO schema_migrations VALUES (?)", (schema,))
                db.commit()
        checksum = old.with_suffix(".db.sha256")
        checksum.write_text("invalid")
        with self.assertRaises(ValueError):
            restore(old, self.root)
        self.assertFalse(list(self.root.glob("jarvis.db.pre-restore-*")))
        checksum.write_text(hashlib.sha256(old.read_bytes()).hexdigest())
        restore(old, self.root)
        (previous,) = self.root.glob("jarvis.db.pre-restore-*")
        for path, version in [(dest, 1), (previous, 2)]:
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(
                    db.execute("SELECT version FROM schema_migrations").fetchone(),
                    (version,),
                )


if __name__ == "__main__":
    unittest.main()
