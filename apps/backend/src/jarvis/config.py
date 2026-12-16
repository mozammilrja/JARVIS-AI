"""Runtime configuration resolved from XDG base directories and environment."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

APP_ID = "jarvis-ai"


def _xdg(var: str, default: str) -> Path:
    value = os.environ.get(var)
    base = Path(value) if value and Path(value).is_absolute() else Path.home() / default
    return base / APP_ID


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    config_dir: Path
    cache_dir: Path
    state_dir: Path
    host: str = "127.0.0.1"
    port: int = 0
    dev_mode: bool = False
    ollama_url: str = "http://127.0.0.1:11434"
    allowed_origins: tuple[str, ...] = ("tauri://localhost", "http://tauri.localhost")
    metrics_interval_s: float = 2.0
    metrics_persist_every: int = 15
    approval_ttl_s: int = 300
    max_body_bytes: int = 2 * 1024 * 1024
    mutating_rate_per_min: int = 60
    approved_fs_roots: tuple[Path, ...] = field(default_factory=tuple)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "jarvis.db"

    def ensure_dirs(self) -> None:
        for d in (self.data_dir, self.config_dir, self.cache_dir, self.state_dir):
            d.mkdir(parents=True, exist_ok=True, mode=0o700)


def load_settings() -> Settings:
    dev = os.environ.get("JARVIS_DEV", "0") == "1"
    origins: tuple[str, ...] = ("tauri://localhost", "http://tauri.localhost")
    if dev:
        origins = (*origins, "http://localhost:1420", "http://127.0.0.1:1420")
    roots = tuple(
        Path(p).expanduser().resolve() for p in os.environ.get("JARVIS_FS_ROOTS", "").split(os.pathsep) if p.strip()
    )
    data_override = os.environ.get("JARVIS_DATA_DIR")
    data_dir = Path(data_override) if data_override else _xdg("XDG_DATA_HOME", ".local/share")
    return Settings(
        data_dir=data_dir,
        config_dir=_xdg("XDG_CONFIG_HOME", ".config"),
        cache_dir=_xdg("XDG_CACHE_HOME", ".cache"),
        state_dir=_xdg("XDG_STATE_HOME", ".local/state"),
        port=int(os.environ.get("JARVIS_PORT", "0")),
        dev_mode=dev,
        ollama_url=os.environ.get("JARVIS_OLLAMA_URL", "http://127.0.0.1:11434"),
        allowed_origins=origins,
        approved_fs_roots=roots,
    )
