"""Backend entry point (BACKEND-ARCHITECTURE.md §3-4, SEC-001, SEC-008).

- Refuses to run as root (exit 1).
- Binds only to 127.0.0.1.
- Reads the per-boot session token from the first line of stdin (``--token-stdin``),
  so it never appears in ``ps`` output or the environment. In dev mode a token may be
  read from a 0600 file instead (``--token-file``).
- Writes ``{"port": N}`` as one JSON line to stdout once listening (port 0 = ephemeral),
  which is how the Tauri shell discovers the port.
- Exits when the parent process dies (watchdog every 2 s) when ``--watch-parent`` is set.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import socket
import stat
import sys
from pathlib import Path

import uvicorn

from jarvis.app import create_app
from jarvis.config import load_settings
from jarvis.db.database import Database
from jarvis.logging_setup import configure_logging

log = logging.getLogger("jarvis")


def _read_token(args: argparse.Namespace) -> str:
    if args.token_stdin:
        token = sys.stdin.readline().strip()
    elif args.token_file:
        path = Path(args.token_file)
        mode = path.stat().st_mode
        if mode & (stat.S_IRWXG | stat.S_IRWXO):
            raise SystemExit("token file must not be group/world accessible (chmod 600)")
        token = path.read_text().strip()
    else:
        raise SystemExit("a session token is required: use --token-stdin or --token-file")
    if len(token) < 32:
        raise SystemExit("session token too short (need >= 32 chars)")
    return token


async def _watch_parent(server: uvicorn.Server, parent: int) -> None:
    while not server.should_exit:
        await asyncio.sleep(2)
        if os.getppid() != parent:
            log.warning("parent process exited; shutting down")
            server.should_exit = True


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="jarvis-backend")
    parser.add_argument("--check", action="store_true", help="test migrations and native vector support in memory")
    parser.add_argument("--token-stdin", action="store_true")
    parser.add_argument("--token-file")
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--watch-parent", action="store_true")
    parser.add_argument("--log-level", default=os.environ.get("JARVIS_LOG_LEVEL", "INFO"))
    args = parser.parse_args(argv)

    if hasattr(os, "geteuid") and os.geteuid() == 0:
        print("JARVIS must not run as root.", file=sys.stderr)
        raise SystemExit(1)

    if args.check:
        db = Database(":memory:")
        try:
            migrations = db.migrate()
            if not migrations or not db.vec_available:
                raise SystemExit("missing packaged migrations or sqlite-vec extension")
            print(json.dumps({"migrations": migrations, "sqlite_vec": True}))
        finally:
            db.close()
        return

    configure_logging(args.log_level)
    settings = load_settings()
    token = _read_token(args)
    port = args.port if args.port is not None else settings.port

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", port))
    actual_port = sock.getsockname()[1]

    app = create_app(settings, token)
    config = uvicorn.Config(app, log_config=None, access_log=False, lifespan="on", ws_max_size=2 * 1024 * 1024)
    server = uvicorn.Server(config)

    async def run() -> None:
        tasks = []
        if args.watch_parent:
            tasks.append(asyncio.create_task(_watch_parent(server, os.getppid())))
        print(json.dumps({"port": actual_port}), flush=True)
        await server.serve(sockets=[sock])
        for t in tasks:
            t.cancel()

    asyncio.run(run())


if __name__ == "__main__":
    main()
