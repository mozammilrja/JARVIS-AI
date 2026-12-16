"""Build Python zip applications for the local JARVIS plugin registry (PLUG-006)."""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import io
import json
import os
import re
import stat
import zipfile
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from jarvis.developer.mcp import slug
from jarvis.plugins.manager import (
    MANIFEST,
    MAX_FILE_BYTES,
    MAX_MANIFEST_BYTES,
    Manifest,
    canonical_bytes,
    fingerprint,
    verify_dir,
)
from jarvis.security.keyring import KeyringStore

ROOT = Path(__file__).resolve().parent
APP = "server.pyz"


def schema() -> str:
    return json.dumps(Manifest.model_json_schema(), sort_keys=True, indent=2)


def public_key(key: Ed25519PrivateKey) -> str:
    return base64.b64encode(key.public_key().public_bytes_raw()).decode("ascii")


async def publisher(store: KeyringStore, alias: str, *, create: bool) -> Ed25519PrivateKey:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", alias):
        raise ValueError("Use 1-48 lowercase letters, digits and hyphens in the publisher alias")
    ref = f"plugin-publisher:{alias}"
    existing = await store.get(ref)
    if create:
        if existing is not None:
            raise ValueError("Alias already exists. Choose a different alias.")
        key = Ed25519PrivateKey.generate()
        await store.set(ref, base64.b64encode(key.private_bytes_raw()).decode("ascii"))
        return key
    if existing is None:
        raise ValueError("Publisher not found in keyring. Run keygen first.")
    return Ed25519PrivateKey.from_private_bytes(base64.b64decode(existing, validate=True))


def read_source(folder: Path, name: str, limit: int) -> bytes:
    fd = os.open(folder / name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit or info.st_nlink != 1:
            raise ValueError(f"{name} must be a single regular file within the size limit")
        data = source.read(limit + 1)
        if len(data) > limit:
            raise ValueError(f"{name} exceeds the size limit")
        return data


def build(source: Path, output: Path, key: Ed25519PrivateKey) -> str:
    """Only package explicitly enumerated, reviewed source files. Never import author code."""
    metadata = json.loads(read_source(source, "plugin.json", MAX_MANIFEST_BYTES))
    if not isinstance(metadata, dict) or set(metadata) & {"runtime", "files", "signature"}:
        raise ValueError("The builder owns the runtime, files and signature fields")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        # Fixed ZipInfo timestamps make a build reproducible across hosts.
        archive.writestr(zipfile.ZipInfo("__main__.py"), read_source(source, "server.py", MAX_FILE_BYTES))
        archive.writestr(zipfile.ZipInfo("jarvis_sdk.py"), read_source(ROOT, "jarvis_sdk.py", MAX_FILE_BYTES))
    payload = buffer.getvalue()
    if len(payload) > MAX_FILE_BYTES:
        raise ValueError("Plugin application exceeds the size limit")
    pub = public_key(key)
    manifest: dict[str, Any] = {
        **metadata,
        "runtime": {"command": "python3", "args": [APP]},
        "files": {APP: hashlib.sha256(payload).hexdigest()},
        "signature": {"algorithm": "ed25519", "public_key": pub, "value": ""},
    }
    parsed = Manifest.model_validate(manifest)
    if len({slug(t.name) for t in parsed.tools}) != len(parsed.tools):
        raise ValueError("Duplicate public tool names")
    manifest["signature"]["value"] = base64.b64encode(key.sign(canonical_bytes(manifest))).decode("ascii")
    data = json.dumps(manifest, indent=2, sort_keys=True).encode("utf-8")
    if len(data) > MAX_MANIFEST_BYTES:
        raise ValueError("Manifest exceeds the size limit")
    output.mkdir(mode=0o700)
    for filename, content in [(APP, payload), (MANIFEST, data)]:
        with (output / filename).open("xb") as dest:
            dest.write(content)
    fp = fingerprint(pub)
    if not verify_dir(output, {fp}).ok:
        raise ValueError("Host verification failed. Check min_jarvis_version and the signed files.")
    return fp


def workspace_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Use a relative path under the working directory")
    target = Path.cwd()
    for part in path.parts:
        target = target / part
        if target.is_symlink():
            raise ValueError("Symlinks are not supported")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("schema")
    actions.add_parser("keygen").add_argument("alias")
    package = actions.add_parser("build")
    package.add_argument("alias")
    package.add_argument("source")
    package.add_argument("output")
    args = parser.parse_args()
    if args.action == "schema":
        print(schema())
        return
    if os.geteuid() == 0:
        parser.error("Use a normal user account")
    try:
        key = asyncio.run(publisher(KeyringStore(), args.alias, create=args.action == "keygen"))
    except ValueError as exc:
        parser.error(str(exc))
    except Exception:
        parser.error("Could not access Secret Service. Unlock your OS keyring and retry.")
    try:
        fp = (
            build(workspace_path(args.source), workspace_path(args.output), key)
            if args.action == "build"
            else fingerprint(public_key(key))
        )
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"Publisher fingerprint  {fp}")


if __name__ == "__main__":
    main()
