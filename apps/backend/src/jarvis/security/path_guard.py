"""PathGuard: canonical path resolution confined to approved roots (SEC-004, POL-03).

Rules: reject NUL bytes and '..' segments before resolving, resolve with realpath
(following every symlink), and require the resolved path to be inside an approved
root. A symlink whose target escapes the root is therefore rejected.
"""

from __future__ import annotations

import os
from pathlib import Path

from jarvis.errors import PathOutsideRoot

SENSITIVE_NAMES = {
    ".ssh",
    ".gnupg",
    ".aws",
    ".kube",
    ".docker",
    ".password-store",
    ".netrc",
    ".pgpass",
    "id_rsa",
    "id_ed25519",
    ".env",
    "credentials.json",
    "secrets.json",
    ".git-credentials",
}


class PathGuard:
    def __init__(self, roots: list[Path] | tuple[Path, ...]) -> None:
        self._roots: list[Path] = [Path(os.path.realpath(r)) for r in roots]

    @property
    def roots(self) -> list[Path]:
        return list(self._roots)

    def set_roots(self, roots: list[Path]) -> None:
        self._roots = [Path(os.path.realpath(r)) for r in roots]

    def resolve(self, raw: str | os.PathLike[str], *, allow_sensitive: bool = False) -> Path:
        text = os.fspath(raw)
        if "\x00" in text:
            raise PathOutsideRoot("Path contains a NUL byte.", details={"policy": "SEC-004"})
        if any(part == ".." for part in Path(text).parts):
            raise PathOutsideRoot("Path traversal ('..') is not allowed.", details={"policy": "SEC-004"})
        candidate = Path(text).expanduser()
        if not candidate.is_absolute():
            raise PathOutsideRoot("Path must be absolute.", details={"policy": "SEC-004"})
        resolved = Path(os.path.realpath(candidate))
        root = self.root_for(resolved)
        if root is None:
            raise PathOutsideRoot(
                "Requested file path lies outside approved roots.",
                details={"policy": "SEC-004", "path": str(resolved)},
            )
        if not allow_sensitive and any(p in SENSITIVE_NAMES for p in resolved.relative_to(root).parts):
            raise PathOutsideRoot(
                "Path refers to a credential or secret location that is excluded by default.",
                details={"policy": "SEC-004"},
            )
        return resolved

    def root_for(self, resolved: Path) -> Path | None:
        for root in self._roots:
            if resolved == root or resolved.is_relative_to(root):
                return root
        return None
