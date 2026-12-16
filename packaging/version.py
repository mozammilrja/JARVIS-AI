"""Fail before building when the tag and embedded desktop/backend versions disagree."""

import json
import os
import re
import tomllib
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
desktop = repo / "apps/desktop"
tauri = desktop / "src-tauri"
version = json.loads((repo / "package.json").read_text())["version"]
if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
    raise SystemExit("expected MAJOR.MINOR.PATCH")

for file, value in {
    "desktop": json.loads((desktop / "package.json").read_text())["version"],
    "Tauri": json.loads((tauri / "tauri.conf.json").read_text())["version"],
    "Cargo": tomllib.loads((tauri / "Cargo.toml").read_text())["package"]["version"],
    "backend": tomllib.loads((repo / "apps/backend/pyproject.toml").read_text())[
        "project"
    ]["version"],
    "tag": os.environ.get("RELEASE_TAG", f"v{version}").removeprefix("v"),
}.items():
    if value != version:
        raise SystemExit(f"{file} has version {value}, expected {version}")
print(version)
