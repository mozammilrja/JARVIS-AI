"""P01-T004 pre-migration snapshot and P01-T009 SafeExecutor (SEC-003, SEC-009)."""

from __future__ import annotations

import asyncio
import hashlib
import os
import sqlite3
import time

import pytest

from jarvis.db import database as dbmod
from jarvis.db.database import Database
from jarvis.errors import PolicyDenied, ToolTimeout
from jarvis.security import safe_exec


def test_pre_migration_snapshot_only_when_upgrading(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    path = tmp_path / "jarvis.db"
    db = Database(path)
    db.migrate()
    assert not (tmp_path / "backups").exists(), "fresh install must not snapshot"
    db.execute_sync("INSERT INTO notes(id,title,markdown_body,created_at,updated_at) VALUES ('n1','t','b','x','x')")

    real = dbmod._discover_migrations()
    extra = (9999, "test_extra", "CREATE TABLE zz_extra (id INTEGER PRIMARY KEY);")
    monkeypatch.setattr(dbmod, "_discover_migrations", lambda: [*real, extra])
    assert db.migrate() == ["9999_test_extra"]
    snaps = list((tmp_path / "backups").glob("pre-migration-9999-*.db"))
    assert len(snaps) == 1
    assert oct(snaps[0].stat().st_mode & 0o777) == "0o600"
    assert (
        snaps[0].with_suffix(".db.sha256").read_text().split()[0] == hashlib.sha256(snaps[0].read_bytes()).hexdigest()
    )
    snap = sqlite3.connect(snaps[0])
    assert snap.execute("SELECT title FROM notes WHERE id='n1'").fetchone() == ("t",)
    assert snap.execute("SELECT name FROM sqlite_master WHERE name='zz_extra'").fetchone() is None
    snap.close()
    monkeypatch.setattr(dbmod, "_discover_migrations", lambda: real)
    with pytest.raises(RuntimeError, match="unknown schema migration"):
        db.migrate()
    db.close()


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["bash", "-c", "id"],
        ["sh"],
        ["/usr/bin/git", "status"],
        ["../git"],
        ["git", "status\x00; rm -rf /"],
        ["git", *["x"] * 100],
        ["python3", "-c", "print(1)"],
    ],
)
def test_safe_exec_rejects(argv) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(PolicyDenied):
        safe_exec.validate_argv(argv)


async def test_safe_exec_runs_without_shell_and_scrubs_env(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("OPENAI_API_KEY", "sk-should-not-leak")
    allowed = frozenset({"env", "echo"})
    res = await safe_exec.run(["env"], allowed=allowed)
    assert res.returncode == 0
    assert "OPENAI_API_KEY" not in res.stdout
    res = await safe_exec.run(["echo", "$(id); `whoami` | cat"], allowed=allowed)
    assert res.stdout.strip() == "$(id); `whoami` | cat"


async def test_safe_exec_timeout_kills_process_group(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    marker = tmp_path / "child.pid"
    script = tmp_path / "spawner"
    script.write_text(
        "#!/usr/bin/env python3\nimport os, subprocess, time\n"
        f"p = subprocess.Popen(['sleep', '30'])\nopen({str(marker)!r}, 'w').write(str(p.pid))\ntime.sleep(30)\n"
    )
    script.chmod(0o700)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    t0 = time.monotonic()
    with pytest.raises(ToolTimeout):
        await safe_exec.run(["spawner"], limit_s=1.0, allowed=frozenset({"spawner"}))
    assert time.monotonic() - t0 < 5
    await asyncio.sleep(0.2)
    child = int(marker.read_text())
    with pytest.raises(ProcessLookupError):
        os.kill(child, 0)


async def test_safe_exec_caps_output() -> None:
    res = await safe_exec.run(["head", "-c", "3000000", "/dev/zero"], allowed=frozenset({"head"}), output_cap=1000)
    assert res.truncated and len(res.stdout) == 1000


def test_no_subprocess_outside_safe_exec() -> None:
    """SEC-003: SafeExecutor is the single process-spawning path in the backend."""
    import pathlib
    import re

    src = pathlib.Path(safe_exec.__file__).resolve().parents[1]
    banned = re.compile(r"\bsubprocess\b|create_subprocess_|os\.system|os\.popen|shell=True|\beval\(|\bexec\(")
    offenders = [
        f"{p.relative_to(src)}:{i}"
        for p in src.rglob("*.py")
        if p.name != "safe_exec.py"
        for i, line in enumerate(p.read_text().splitlines(), 1)
        if banned.search(line)
    ]
    assert offenders == []
