"""Validate our own freshly built artifacts, without installing or touching user data."""

from __future__ import annotations

import http.client
import json
import os
import secrets
import select
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def check_backend(prefix: Path, version: str, home: Path) -> None:
    backend = prefix / "lib/jarvis-ai/sidecar/jarvis-backend"
    if not os.access(prefix / "bin/jarvis-ai", os.X_OK):
        raise RuntimeError("missing shell")
    env = {
        "HOME": str(home),
        "PATH": "/usr/bin:/bin",
        "JARVIS_OLLAMA_URL": "http://127.0.0.1:1",
    }
    result = subprocess.check_output([backend, "--check"], env=env, timeout=60)
    check = json.loads(result)
    if not check["sqlite_vec"] or not check["migrations"]:
        raise RuntimeError("missing extension or migration resources")
    token = secrets.token_urlsafe(32)
    start = time.monotonic()
    with subprocess.Popen(
        [backend, "--token-stdin", "--watch-parent"],
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as child:
        try:
            if not child.stdin or not child.stdout:
                raise RuntimeError("missing sidecar pipes")
            child.stdin.write(f"{token}\n".encode())
            child.stdin.close()
            if not select.select([child.stdout], [], [], 20)[0]:
                raise TimeoutError("no handshake")
            port = json.loads(child.stdout.readline())["port"]
            for bearer, expected in [("", 401), (token, 200)]:
                while True:
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                    try:
                        conn.request(
                            "GET",
                            "/api/v1/ready",
                            headers={"Authorization": f"Bearer {bearer}"},
                        )
                        response = conn.getresponse()
                        body = json.loads(response.read())
                        break
                    except ConnectionRefusedError:
                        if child.poll() is not None or time.monotonic() - start > 30:
                            raise
                        time.sleep(0.05)
                    finally:
                        conn.close()
                if response.status != expected:
                    raise RuntimeError(f"unexpected ready status {response.status}")
                if bearer and not (
                    body["ready"]
                    and body["version"] == version
                    and body["database"]["vector_search"]
                ):
                    raise RuntimeError(
                        "packaged backend did not report matching ready state"
                    )
            elapsed_ms = round((time.monotonic() - start) * 1000)
            print(
                f"Ready in {elapsed_ms} ms, 401/200, sqlite-vec, {len(check['migrations'])} migrations"
            )
        finally:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                raise


def smoke(version: str) -> None:
    if os.geteuid() == 0:
        raise SystemExit("run package smoke tests as a regular user")
    base = Path.cwd() / f"jarvis-ai_{version}_amd64"
    subprocess.run(["sha256sum", "-c", "SHA256SUMS"], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        deb = work / "deb"
        subprocess.run(["dpkg-deb", "--extract", f"{base}.deb", deb], check=True)
        if not (deb / "usr/lib/systemd/user/jarvis-ai.service").is_file():
            raise RuntimeError("missing user service")
        check_backend(deb / "usr", version, work / "user1")
        subprocess.run(
            [f"{base}.AppImage", "--appimage-extract"],
            cwd=work,
            stdout=subprocess.DEVNULL,
            timeout=90,
            check=True,
        )
        image = work / "squashfs-root"
        if not os.access(image / "AppRun", os.X_OK):
            raise RuntimeError("missing AppRun")
        check_backend(image / "usr", version, work / "user2")


if __name__ == "__main__":
    smoke(sys.argv[1])
