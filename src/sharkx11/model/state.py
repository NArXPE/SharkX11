"""Local source of truth for the button map and macros (the mouse cannot read them back)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from ..protocol.reports import buttons as buttons_report
from ..protocol.reports import macros as macros_report
from .profiles import config_dir


def state_path() -> Path:
    return config_dir() / "state.json"


def load_state() -> tuple[buttons_report.ButtonMap, macros_report.MacroSettings]:
    try:
        data = json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return buttons_report.default(), macros_report.default()
    actions = data.get("buttons") or buttons_report.DEFAULT_MAP
    mapping = [tuple(action) if isinstance(action, list) else action for action in actions]
    try:
        button_map = buttons_report.ButtonMap(actions=mapping, source="local")
        button_map.validate()
        macros = macros_report.MacroSettings.from_json(data.get("macros"))
        macros.validate()
        return button_map, macros
    except (ValueError, TypeError, KeyError):
        return buttons_report.default(), macros_report.default()


def save_state(buttons: buttons_report.ButtonMap, macros: macros_report.MacroSettings) -> None:
    buttons.validate()
    macros.validate()
    directory = config_dir()
    directory.mkdir(parents=True, exist_ok=True)
    path = state_path()
    temporary = path.with_suffix(".tmp")
    payload = {"schema": 1, "buttons": buttons.as_json(), "macros": macros.as_json()}
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)
