"""Report 0x08: the button map.

The mouse never reports its button map back, so the local JSON profile is the
source of truth (same as the official app). The firmware still refuses a map
without a left click, which :func:`encode` enforces.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from .. import constants as c
from ..framing import build

CHECKSUM_AT = 57
SLOTS = c.BUTTON_SLOTS

#: named action -> firmware bytes (table 0x4ec3b8)
ACTIONS: dict[str, tuple[int, int, int]] = {
    "off": (0x01, 0, 0),
    "left": (0x02, 0, 0),
    "right": (0x03, 0, 0),
    "middle": (0x04, 0, 0),
    "back": (0x05, 0, 0),
    "forward": (0x06, 0, 0),
    "double_click": (0x07, 0, 0),
    "fire": (0x08, 0, 0),
    "scroll_up": (0x09, 0, 0),
    "scroll_down": (0x0A, 0, 0),
    "tilt_left": (0x0B, 0, 0),
    "tilt_right": (0x0C, 0, 0),
    "dpi_cycle": (0x0D, 0, 0),
    "dpi_up": (0x0E, 0, 0),
    "dpi_down": (0x0F, 0, 0),
    "easy_aim": (0x10, 0, 3),
    "media_player": (0x15, 0, 0),
    "prev_track": (0x16, 0, 0),
    "next_track": (0x17, 0, 0),
    "play_pause": (0x18, 0, 0),
    "stop": (0x19, 0, 0),
    "mute": (0x1A, 0, 0),
    "volume_up": (0x1B, 0, 0),
    "volume_down": (0x1C, 0, 0),
    "calculator": (0x1D, 0, 0),
    "email": (0x1E, 0, 0),
    "browser_forward": (0x20, 0, 0),
    "browser_back": (0x21, 0, 0),
    "browser_stop": (0x22, 0, 0),
    "my_computer": (0x23, 0, 0),
    "browser_refresh": (0x24, 0, 0),
    "browser_home": (0x25, 0, 0),
    "browser_search": (0x26, 0, 0),
}

MODS = {"ctrl": 1, "shift": 2, "alt": 4, "win": 8}

KEYS = {
    **{chr(ord("a") + i): 0x04 + i for i in range(26)},
    **{str((i + 1) % 10): 0x1E + i for i in range(10)},
    "enter": 0x28,
    "esc": 0x29,
    "backspace": 0x2A,
    "tab": 0x2B,
    "space": 0x2C,
    "minus": 0x2D,
    "equal": 0x2E,
    **{f"f{i + 1}": 0x3A + i for i in range(12)},
    "printscreen": 0x46,
    "insert": 0x49,
    "home": 0x4A,
    "pageup": 0x4B,
    "delete": 0x4C,
    "end": 0x4D,
    "pagedown": 0x4E,
    "right": 0x4F,
    "left": 0x50,
    "down": 0x51,
    "up": 0x52,
}

DEFAULT_MAP = (
    ["left", "right", "middle", "off", "off", "dpi_cycle", "forward", "back"]
    + ["off"] * 8
    + ["scroll_up", "scroll_down"]
)

#: action shown first in menus
ACTION_LABELS = {
    "off": "Desactivado",
    "left": "Clic izquierdo",
    "right": "Clic derecho",
    "middle": "Clic medio",
    "forward": "Adelante",
    "back": "Atrás",
    "double_click": "Doble clic",
    "fire": "Botón de fuego",
    "scroll_up": "Rueda arriba",
    "scroll_down": "Rueda abajo",
    "dpi_cycle": "Ciclo DPI",
    "dpi_up": "Subir DPI",
    "dpi_down": "Bajar DPI",
    "easy_aim": "Apuntar fácil",
    "volume_up": "Volumen +",
    "volume_down": "Volumen −",
    "mute": "Silencio",
    "play_pause": "Reproducir/Pausa",
    "prev_track": "Pista anterior",
    "next_track": "Pista siguiente",
    "media_player": "Reproductor",
    "calculator": "Calculadora",
    "email": "Correo",
    "browser_back": "Atrás (navegador)",
    "browser_forward": "Adelante (navegador)",
    "browser_home": "Inicio (navegador)",
    "browser_refresh": "Recargar",
    "my_computer": "Mi equipo",
}


Action = str | tuple


def action_bytes(action: Action) -> tuple[int, int, int]:
    if isinstance(action, str):
        try:
            return ACTIONS[action]
        except KeyError:
            raise ValueError(f"unknown action {action!r}") from None
    if not isinstance(action, tuple) or len(action) < 2:
        raise ValueError(f"invalid action {action!r}")
    kind = action[0]
    if kind == "key":
        if len(action) != 3:
            raise ValueError("key action needs three values")
        _, mods, usage = action
        if not (0 <= mods <= 15 and 0 < usage <= 0xFF):
            raise ValueError("key action needs modifiers 0..15 and HID usage 1..255")
        return c.KEY_ACTION, mods, usage
    if kind == "macro":
        if len(action) != 2:
            raise ValueError("macro action needs a slot")
        _, slot = action
        if not 1 <= slot <= SLOTS:
            raise ValueError(f"macro slot must be 1..{SLOTS}")
        return c.MACRO_ACTION, 0, slot
    if kind == "raw":
        if len(action) != 4:
            raise ValueError("raw action needs three bytes")
        _, b0, b1, b2 = action
        return int(b0), int(b1), int(b2)
    raise ValueError(f"unknown action {action!r}")


def action_from_bytes(entry: tuple[int, int, int]) -> Action:
    b0, b1, b2 = entry
    if b0 == c.MACRO_ACTION:
        return ("macro", b2)
    if b0 == c.KEY_ACTION:
        return ("key", b1, b2)
    for name, value in ACTIONS.items():
        if value == entry:
            return name
    return ("raw", b0, b1, b2)


def parse_shortcut(text: str) -> tuple[str, int, int]:
    *mods, key = text.lower().split("+")
    if key not in KEYS or any(mod not in MODS for mod in mods):
        raise ValueError(f"unknown shortcut {text!r}")
    return "key", sum(MODS[m] for m in set(mods)), KEYS[key]


def shortcut_text(action: tuple) -> str:
    if action[0] != "key":
        return ""
    mods = [name for name, bit in MODS.items() if action[1] & bit]
    key = next((name for name, usage in KEYS.items() if usage == action[2]), f"0x{action[2]:02x}")
    return "+".join([*mods, key])


@dataclass
class ButtonMap:
    actions: list[Action] = field(default_factory=lambda: list(DEFAULT_MAP))
    raw: bytes | None = None
    source: str = "default"

    def __post_init__(self) -> None:
        if len(self.actions) != SLOTS:
            raise ValueError(f"the map needs {SLOTS} slots")

    def validate(self) -> None:
        if len(self.actions) != SLOTS:
            raise ValueError(f"the map needs {SLOTS} slots")
        if "left" not in self.actions:
            raise ValueError("at least one button must stay a left click")
        for action in self.actions:
            action_bytes(action)

    def get(self, button: str) -> Action:
        return self.actions[c.VISIBLE_BUTTONS[button]]

    def set(self, button: str, action: Action) -> None:
        if button not in c.VISIBLE_BUTTONS:
            raise ValueError(f"unknown button {button!r}")
        self.actions[c.VISIBLE_BUTTONS[button]] = action

    def as_json(self) -> list:
        return [list(action) if isinstance(action, tuple) else action for action in self.actions]


def default() -> ButtonMap:
    return ButtonMap()


def parse(raw: bytes) -> ButtonMap:
    """Decode a map (mostly useful for diagnostics; the mouse cannot read it back)."""
    if len(raw) < c.SIZES[c.BUTTONS] or raw[0] != c.BUTTONS:
        raise ValueError("report 0x08: wrong report")
    actions = [action_from_bytes((raw[3 + 3 * i], raw[4 + 3 * i], raw[5 + 3 * i])) for i in range(SLOTS)]
    return ButtonMap(actions=actions, raw=bytes(raw[: c.SIZES[c.BUTTONS]]), source="device")


def encode(buttons: ButtonMap) -> bytes:
    buttons.validate()
    body = bytearray(c.SIZES[c.BUTTONS])
    body[0:3] = (c.BUTTONS, c.SIZES[c.BUTTONS], 0x01)
    for i, action in enumerate(buttons.actions):
        body[3 + 3 * i : 6 + 3 * i] = bytes(action_bytes(action))
    return build(c.BUTTONS, body, CHECKSUM_AT)


def diff(old: ButtonMap | None, new: ButtonMap) -> bool:
    if old is None:
        return True
    return [json.dumps(a) for a in old.actions] != [json.dumps(a) for a in new.actions]
