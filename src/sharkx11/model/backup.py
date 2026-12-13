"""Backups: initial factory snapshot, pre-write backup and JSON restore."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

from .profiles import backups_dir
from .settings import SCHEMA, Settings

INITIAL = "initial"


@dataclass
class Backup:
    kind: str
    created: str
    settings: Settings
    frames: dict[str, str]
    path: Path | None = None
    note: str = ""

    def to_json(self) -> dict:
        return {
            "schema": SCHEMA,
            "kind": self.kind,
            "created": self.created,
            "note": self.note,
            "settings": self.settings.to_json(),
            "frames": self.frames,
        }

    @classmethod
    def from_json(cls, data: dict, path: Path | None = None) -> Backup:
        schema = int(data.get("schema", 0))
        if schema not in (0, SCHEMA):
            raise ValueError(f"unsupported backup schema {schema}")
        return cls(
            kind=str(data.get("kind", "manual")),
            created=str(data.get("created", "")),
            settings=Settings.from_json(data.get("settings", data)),
            frames=dict(data.get("frames", {})),
            path=path,
            note=str(data.get("note", "")),
        )


def _filename(kind: str) -> str:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{kind}.json"


def create_backup(session, settings: Settings, kind: str = "manual", note: str = "") -> Backup:
    frames = session.raw_read_all()
    backup = Backup(
        kind=kind,
        created=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        settings=settings,
        frames={f"{key:#04x}": value.hex() for key, value in frames.items()},
        note=note,
    )
    directory = backups_dir()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / _filename(kind)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(backup.to_json(), handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    backup.path = path
    return backup


def initial_backup() -> Backup | None:
    for path in sorted(backups_dir().glob(f"*-{INITIAL}.json")):
        try:
            return load_backup(path)
        except (OSError, ValueError, KeyError):
            continue
    return None


def ensure_initial(session, settings: Settings) -> Backup | None:
    """Save the initial snapshot once, before the first write."""
    existing = initial_backup()
    if existing is not None:
        return None
    return create_backup(session, settings, INITIAL, "first snapshot before any write")


def load_backup(path: str | Path) -> Backup:
    file = Path(path)
    if file.suffix != ".json":
        file = backups_dir() / f"{path}.json"
    with open(file, encoding="utf-8") as handle:
        return Backup.from_json(json.load(handle), file)


def list_backups() -> list[Backup]:
    result = []
    for file in sorted(backups_dir().glob("*.json"), reverse=True):
        try:
            result.append(load_backup(file))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return result
