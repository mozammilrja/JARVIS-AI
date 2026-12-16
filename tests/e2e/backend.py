"""Isolated desktop E2E fixture. Real REST, WS, SQLite and executor, deterministic model and OS."""
import json
import secrets
import socket
import tempfile
from pathlib import Path

import uvicorn

from jarvis.app import build_services, create_app
from jarvis.config import Settings

from tests.conftest import FakePlatform, FakeProvider

with tempfile.TemporaryDirectory(prefix="jarvis-e2e-") as home, socket.socket() as sock:
    base = Path(home)
    settings = Settings(base / "data", base / "config", base / "cache", base / "state",
                        allowed_origins=("http://127.0.0.1:1420",))
    services = build_services(settings, provider=FakeProvider(), platform=FakePlatform())
    token = secrets.token_urlsafe(32)
    app = create_app(settings, token, services=services, start_background=False)
    sock.bind(("127.0.0.1", 0))
    print(json.dumps({"port": sock.getsockname()[1], "token": token}), flush=True)
    uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="warning")).run(sockets=[sock])
