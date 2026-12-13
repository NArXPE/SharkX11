"""PC profiles: versioned JSON in the XDG config directory, import/export and diff."""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

from .settings import SCHEMA, Settings


def config_dir() -> Path:
    root = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(root) / "sharkx11"


def data_dir() -> Path:
    root = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(root) / "sharkx11"


def documents_dir() -> Path:
    for name in ("Documentos", "Documents"):
        candidate = Path.home() / name
        if candidate.is_dir():
            return candidate
    return Path.home()


def profiles_dir() -> Path:
    return config_dir() / "profiles"


def backups_dir() -> Path:
    return data_dir() / "backups"


def slug(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", name.strip()).strip("-.")
    return cleaned or "profile"


@dataclass
class Profile:
    name: str
    settings: Settings
    created: str
    path: Path | None = None

    def to_json(self) -> dict:
        return {
            "schema": SCHEMA,
            "name": self.name,
            "created": self.created,
            "settings": self.settings.to_json(),
        }

    @classmethod
    def from_json(cls, data: dict, path: Path | None = None) -> Profile:
        schema = int(data.get("schema", 0))
        if schema not in (0, SCHEMA):
            raise ValueError(f"unsupported profile schema {schema}")
        raw = data.get("settings", data)
        return cls(
            name=str(data.get("name") or (path.stem if path else "profile")),
            settings=Settings.from_json(raw),
            created=str(data.get("created", "")),
            path=path,
        )


def list_profiles() -> list[Profile]:
    result = []
    for file in sorted(profiles_dir().glob("*.json")):
        try:
            result.append(load_profile(file.stem))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return result


def load_profile(name: str | Path) -> Profile:
    path = Path(name)
    if path.suffix != ".json":
        path = profiles_dir() / f"{slug(str(name))}.json"
    with open(path, encoding="utf-8") as handle:
        return Profile.from_json(json.load(handle), path)


def save_profile(name: str, settings: Settings) -> Profile:
    settings.validate()
    profiles_dir().mkdir(parents=True, exist_ok=True)
    path = profiles_dir() / f"{slug(name)}.json"
    profile = Profile(name=name, settings=settings, created=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(profile.to_json(), handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    profile.path = path
    return profile


def delete_profile(name: str) -> bool:
    path = profiles_dir() / f"{slug(name)}.json"
    if path.exists():
        path.unlink()
        return True
    return False


def active_profile_name() -> str | None:
    try:
        data = json.loads((config_dir() / "active.json").read_text(encoding="utf-8"))
        return data.get("name")
    except (OSError, ValueError):
        return None


def set_active_profile(name: str | None) -> None:
    config_dir().mkdir(parents=True, exist_ok=True)
    path = config_dir() / "active.json"
    path.write_text(json.dumps({"name": name}) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ diff
def diff_sections(profile: Settings, current: Settings) -> dict[str, list[str]]:
    """Section -> list of changed fields, comparing a profile with the live state."""
    changes: dict[str, list[str]] = {}

    def add(section: str, fields: list[str]) -> None:
        if fields:
            changes[section] = fields

    dpi_fields = []
    for index, (old, new) in enumerate(zip(profile.dpi.stages, current.dpi.stages, strict=False), start=1):
        if old.dpi != new.dpi:
            dpi_fields.append(f"dpi.{index}")
        if old.enabled != new.enabled:
            dpi_fields.append(f"dpi.{index}.enabled")
        if old.color != new.color:
            dpi_fields.append(f"dpi.{index}.color")
    if profile.dpi.active != current.dpi.active:
        dpi_fields.append("dpi.active")
    if profile.dpi.angle_snap != current.dpi.angle_snap:
        dpi_fields.append("dpi.angle_snap")
    if profile.dpi.ripple != current.dpi.ripple:
        dpi_fields.append("dpi.ripple")
    add("dpi", dpi_fields)

    light_fields = [
        f"lighting.{field}"
        for field in ("mode", "brightness", "speed", "color", "sleep", "deep_sleep", "debounce")
        if getattr(profile.lighting, field) != getattr(current.lighting, field)
    ]
    add("lighting", light_fields)
    add("polling", [] if profile.polling.rate == current.polling.rate else ["polling.rate"])
    add("buttons", ["buttons"] if profile.buttons.actions != current.buttons.actions else [])
    if profile.macros.as_json() != current.macros.as_json():
        add("macros", ["macros"])
    return changes


def changed_sections(profile: Settings, current: Settings) -> list[str]:
    order = ["dpi", "lighting", "polling", "buttons", "macros"]
    changes = diff_sections(profile, current)
    return [section for section in order if section in changes]


# ------------------------------------------------------------------ export / import
def export_profile(name: str, destination: Path | None = None) -> Path:
    profile = load_profile(name)
    target_dir = destination or (documents_dir() / "SharkX11")
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{slug(profile.name)}.json"
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(profile.to_json(), handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    return target


def import_profile(path: str | Path) -> Profile:
    source = Path(path)
    with open(source, encoding="utf-8") as handle:
        data = json.load(handle)
    profile = Profile.from_json(data, source)
    return save_profile(profile.name or source.stem, profile.settings)
