"""Explicit one-time asset provisioning for local voice or the synthetic POC-04 suite."""

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

import httpx
from jarvis.config import load_settings

MANIFEST = Path(__file__).with_name("voice-models.json")


def install(root: Path, model: str) -> None:
    if os.geteuid() == 0:
        raise SystemExit("Run as your regular user.")
    if root.is_symlink():
        raise SystemExit("Refusing a symlink for model storage.")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    for item in json.loads(MANIFEST.read_text()):
        relative = Path(item["path"])
        if (
            relative.parts[0] == "whisper"
            and model != "all"
            and relative.parts[1] != model
        ):
            continue
        target = root / relative
        if (
            target.resolve() != root.resolve() / relative
            or ".." in relative.parts
            or relative.is_absolute()
        ):
            raise SystemExit("Invalid model storage path.")
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if target.exists():
            with target.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == item["sha256"]:
                    continue
            raise SystemExit(
                f"Unexpected content in {relative}. Refusing to replace it."
            )
        print(f"Downloading {relative} ({item['size']} bytes)")
        with tempfile.NamedTemporaryFile(dir=target.parent) as file:
            digest = hashlib.sha256()
            with httpx.stream(
                "GET", item["url"], timeout=120, follow_redirects=True
            ) as response:
                response.raise_for_status()
                for block in response.iter_bytes(65536):
                    if file.tell() + len(block) > item["size"]:
                        raise SystemExit(f"Unexpected length for {relative}.")
                    file.write(block)
                    digest.update(block)
            if digest.hexdigest() != item["sha256"]:
                raise SystemExit(f"Checksum mismatch for {relative}.")
            file.flush()
            os.link(file.name, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--poc",
        action="store_true",
        help="Install all three sizes under .jarvis/poc/models.",
    )
    parser.add_argument("--model", choices=["tiny", "base", "small"], default="small")
    args = parser.parse_args()
    if args.poc:
        install(MANIFEST.resolve().parents[1] / ".jarvis" / "poc" / "models", "all")
    else:
        install(load_settings().data_dir / "models", args.model)
