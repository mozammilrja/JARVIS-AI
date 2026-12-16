"""Headless shell and systemd readiness smoke. Run in a private D-Bus session under Xvfb."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def smoke(binary: Path) -> None:
    if os.geteuid() == 0:
        raise SystemExit("run the desktop as a regular user")
    with (
        tempfile.TemporaryDirectory() as tmp,
        socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notify,
    ):
        home = Path(tmp)
        address = str(home / "notify")
        notify.bind(address)
        notify.settimeout(30)
        env = {
            k: os.environ[k]
            for k in ("DBUS_SESSION_BUS_ADDRESS", "DISPLAY", "XAUTHORITY")
        }
        env.update(
            {
                "HOME": tmp,
                "XDG_RUNTIME_DIR": tmp,
                "PATH": "/usr/bin:/bin",
                "LANG": "C.UTF-8",
                "NOTIFY_SOCKET": address,
                "JARVIS_OLLAMA_URL": "http://127.0.0.1:1",
            }
        )
        start = time.monotonic()
        with subprocess.Popen([binary.resolve()], env=env, cwd=home) as child:
            try:
                if notify.recv(256) != b"READY=1" or child.poll() is not None:
                    raise RuntimeError("no systemd readiness from packaged shell")
                print(
                    f"{binary.name}: READY=1 in {round(1000 * (time.monotonic() - start))} ms"
                )
                if not (home / ".local/share/jarvis-ai/jarvis.db").is_file():
                    raise RuntimeError("packaged sidecar did not initialize storage")
            finally:
                child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    raise
                # Give the parent watchdog a turn before removing the private data directory.
                time.sleep(3)


if __name__ == "__main__":
    smoke(Path(sys.argv[1]))
