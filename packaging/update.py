"""Verify an offline package, optionally replacing a user-owned AppImage after the app exits."""

from __future__ import annotations

import argparse
import base64
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def check_version(filename: str, installed: str, rollback: bool) -> None:
    version = r"([0-9]+\.[0-9]+\.[0-9]+)"
    candidate = re.fullmatch(rf"jarvis-ai_{version}_amd64\.(deb|AppImage)", filename)
    if not candidate or not re.fullmatch(version, installed):
        raise ValueError("expected a JARVIS release and semantic version")
    current = tuple(map(int, installed.split(".")))
    target = tuple(map(int, candidate[1].split(".")))
    if current == target or (target < current) != rollback:
        raise ValueError(
            "version must advance unless explicitly rolling back to an older release"
        )


def verify_digest(file: Path, checksums: Path) -> None:
    with file.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if f"{digest}  {file.name}" not in checksums.read_text("ascii").splitlines():
        raise ValueError("package not listed in signed checksums or content changed")


def verify_signatures(
    file: Path, source: Path, keyring: Path, public_key: Path | None
) -> None:
    checksums = file.parent / "SHA256SUMS"
    shutil.copyfile(source.parent / "SHA256SUMS", checksums)
    subprocess.run(
        [
            "gpgv",
            "--keyring",
            keyring.resolve(strict=True),
            source.parent / "SHA256SUMS.asc",
            checksums,
        ],
        check=True,
    )
    verify_digest(file, checksums)
    if file.suffix == ".AppImage":
        if not public_key:
            raise ValueError(
                "the trusted Tauri public key is required for AppImage verification"
            )
        signature, key = file.parent / "signature", file.parent / "key"
        for original, dest in [
            (source.with_suffix(".AppImage.sig"), signature),
            (public_key, key),
        ]:
            dest.write_bytes(
                base64.b64decode(original.read_bytes().strip(), validate=True)
            )
        subprocess.run(
            ["minisign", "-Vm", file, "-p", key, "-x", signature], check=True
        )


def validate_install_path(target: Path) -> None:
    if (
        target.name != "jarvis-ai.AppImage"
        or target.is_symlink()
        or not target.is_file()
    ):
        raise ValueError("expected an existing, regular jarvis-ai.AppImage")
    for path in (target, target.parent):
        info = path.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o022:
            raise ValueError(
                "the installed AppImage and directory must be user owned and private to writes"
            )


def swap(staged: Path, target: Path, rollback: bool) -> None:
    validate_install_path(target)
    previous = target.with_suffix(".AppImage.failed" if rollback else ".AppImage.prev")
    # A hard link keeps the old inode available even across a power loss. Refuse to overwrite a previous backup.
    staged.chmod(0o755)
    os.link(target, previous, follow_symlinks=False)
    os.replace(staged, target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument(
        "--installed", required=True, help="installed MAJOR.MINOR.PATCH"
    )
    parser.add_argument(
        "--keyring", type=Path, required=True, help="trusted GPG release keyring"
    )
    parser.add_argument("--updater-key", type=Path, help="trusted Tauri .pub file")
    parser.add_argument(
        "--apply-appimage", type=Path, help="replace this existing jarvis-ai.AppImage"
    )
    parser.add_argument(
        "--rollback",
        action="store_true",
        help="explicitly allow an older signed candidate",
    )
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.error("run as a regular user")
    source = args.artifact.absolute()
    target = args.apply_appimage
    check_version(source.name, args.installed, args.rollback)
    if target:
        if source.suffix != ".AppImage":
            parser.error("install .deb files with your system package manager")
        validate_install_path(target)
    with tempfile.TemporaryDirectory(dir=target.parent if target else None) as tmp:
        staged = Path(tmp) / source.name
        shutil.copyfile(source, staged)
        verify_signatures(staged, source, args.keyring, args.updater_key)
        if target:
            swap(staged, target, args.rollback)
            print(f"Updated {target}")
        else:
            print(f"Verified {source.name}")


if __name__ == "__main__":
    main()
