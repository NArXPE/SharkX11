"""Report 0x09: onboard macros (131 logical bytes sent as 3 feature reports).

Layout confirmed against the official Windows application and independent
reverse-engineering: page 0 carries mode, gun RGB, loops, name, action count and
the first 34 action bytes; page 1 carries 60 more; page 2 carries the last 6 and
a 16-bit checksum. Mouse buttons are encoded as 0xF1..0xF5.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .. import constants as c

NAME_MAX = 20
ACTION_BYTES_MAX = 100
MOUSE_CODES = {
    "mouse_left": 0xF1,
    "mouse_right": 0xF2,
    "mouse_middle": 0xF3,
    "mouse_back": 0xF4,
    "mouse_forward": 0xF5,
}
MOUSE_NAMES = {value: name for name, value in MOUSE_CODES.items()}
MODES = ("repeat", "until_press", "hold")
MODE_CODES = {name: i for i, name in enumerate(MODES)}


@dataclass
class MacroEvent:
    key: int
    delay_ms: int = 0
    press: bool = True

    def validate(self) -> None:
        if not 1 <= self.key <= 0xFF:
            raise ValueError("macro key code must be 1..255")
        if not 0 <= self.delay_ms <= 50000:
            raise ValueError("macro delay must be 0..50000 ms")


@dataclass
class Macro:
    name: str = "Macro"
    mode: str = "repeat"
    loops: int = 1
    gun_color: tuple[int, int, int] = (0xFF, 0, 0)
    events: list[MacroEvent] = field(default_factory=list)

    def validate(self) -> None:
        if not self.name or len(self.name) > NAME_MAX:
            raise ValueError(f"macro name must be 1..{NAME_MAX} characters")
        if self.mode not in MODES:
            raise ValueError(f"macro mode must be one of {', '.join(MODES)}")
        if not 1 <= self.loops <= 255:
            raise ValueError("macro loops must be 1..255")
        if not all(0 <= value <= 255 for value in self.gun_color):
            raise ValueError("gun colour must be RGB 0..255")
        for event in self.events:
            event.validate()
        if len(self.encoded_actions()) > ACTION_BYTES_MAX:
            raise ValueError("macro is too long (max 100 encoded bytes)")

    def encoded_actions(self) -> bytes:
        out = bytearray()
        for event in self.events:
            direction = 0x00 if event.press else 0x80
            if event.delay_ms <= 1270:
                out.extend((direction | (event.delay_ms // 10), event.key))
            else:
                blocks = min(event.delay_ms // 200, 250)
                remainder = event.delay_ms % 200
                out.extend((direction | (remainder // 10), event.key, blocks, 0x03))
        return bytes(out)

    def action_count(self) -> int:
        return sum(1 if event.delay_ms <= 1270 else 2 for event in self.events)

    def as_json(self) -> dict:
        return {
            "name": self.name,
            "mode": self.mode,
            "loops": self.loops,
            "gun_color": list(self.gun_color),
            "events": [{"key": e.key, "delay_ms": e.delay_ms, "press": e.press} for e in self.events],
        }

    @classmethod
    def from_json(cls, data: dict) -> Macro:
        return cls(
            name=data.get("name", "Macro"),
            mode=data.get("mode", "repeat"),
            loops=int(data.get("loops", 1)),
            gun_color=tuple(data.get("gun_color", (0xFF, 0, 0))),
            events=[MacroEvent(int(e["key"]), int(e.get("delay_ms", 0)), bool(e.get("press", True)))
                    for e in data.get("events", [])],
        )


@dataclass
class MacroSettings:
    macros: dict[int, Macro] = field(default_factory=dict)

    def validate(self) -> None:
        for slot, macro in self.macros.items():
            if not 1 <= slot <= 18:
                raise ValueError("macro slot must be 1..18")
            macro.validate()

    def as_json(self) -> dict:
        return {str(slot): macro.as_json() for slot, macro in self.macros.items()}

    @classmethod
    def from_json(cls, data: dict | None) -> MacroSettings:
        return cls({int(slot): Macro.from_json(value) for slot, value in (data or {}).items()})


def default() -> MacroSettings:
    return MacroSettings()


def encode_packets(macro: Macro, slot: int) -> list[bytes]:
    """The three 64-byte feature reports for ``macro`` in ``slot`` (1..18)."""
    macro.validate()
    if not 1 <= slot <= 18:
        raise ValueError("macro slot must be 1..18")
    actions = macro.encoded_actions()
    if len(actions) > ACTION_BYTES_MAX:
        raise ValueError("macro is too long (max 100 encoded bytes)")
    name = macro.name.encode("utf-8")[:NAME_MAX].ljust(NAME_MAX, b"\x00")
    p1 = bytearray(64)
    p1[0:4] = bytes((c.MACRO, 0x40, slot, 0))
    p1[4] = MODE_CODES[macro.mode]
    p1[5:8] = bytes(macro.gun_color)
    p1[8] = macro.loops
    p1[9:29] = name
    p1[29] = macro.action_count()
    p1[30:64] = actions[:34].ljust(34, b"\x00")
    p2 = bytearray(64)
    p2[0:4] = bytes((c.MACRO, 0x40, slot, 1))
    p2[4:64] = actions[34:94].ljust(60, b"\x00")
    p3 = bytearray(64)
    p3[0:4] = bytes((c.MACRO, 0x0C, slot, 2))
    p3[4:10] = actions[94:100].ljust(6, b"\x00")
    total = sum(p1[4:64]) + sum(p2[4:64]) + sum(p3[4:9])
    p3[10] = (total >> 8) & 0xFF
    p3[11] = total & 0xFF
    return [bytes(p1), bytes(p2), bytes(p3)]


def decode_logical(raw: bytes) -> tuple[int, Macro]:
    """Decode the 131-byte read response (or the three pages concatenated) into a macro."""
    if len(raw) < 131:
        raise ValueError("macro response must be 131 bytes")
    raw = raw[:131]
    slot = raw[2]
    mode_code = raw[3]
    mode = MODES[mode_code] if mode_code < len(MODES) else "repeat"
    name = raw[8:28].split(b"\x00", 1)[0].decode("utf-8", errors="replace")
    events = []
    i = 29
    while i + 1 < 129:
        first, key = raw[i], raw[i + 1]
        if first == 0 and key == 0:
            break
        press = not bool(first & 0x80)
        delay = (first & 0x7F) * 10
        if i + 3 < 129 and raw[i + 3] == 0x03:
            delay += raw[i + 2] * 200
            i += 2
        events.append(MacroEvent(key=key, delay_ms=delay, press=press))
        i += 2
    macro = Macro(
        name=name or "Macro",
        mode=mode,
        loops=raw[7] or 1,
        gun_color=(raw[4], raw[5], raw[6]),
        events=events,
    )
    return slot, macro


def verify_checksum(raw: bytes) -> bool:
    if len(raw) < 131:
        return False
    expected = raw[129] | (raw[130] << 8)
    return (sum(raw[3:129]) & 0xFFFF) == expected


def event_label(key: int) -> str:
    if key in MOUSE_NAMES:
        labels = {
            "mouse_left": "Clic izquierdo",
            "mouse_right": "Clic derecho",
            "mouse_middle": "Clic medio",
            "mouse_back": "Atrás",
            "mouse_forward": "Adelante",
        }
        return labels[MOUSE_NAMES[key]]
    from .buttons import KEYS

    for name, usage in KEYS.items():
        if usage == key:
            return name
    return f"0x{key:02x}"


def key_from_name(name: str) -> int:
    """HID usage for a key name, or a mouse pseudo-code."""
    if name in MOUSE_CODES:
        return MOUSE_CODES[name]
    from .buttons import KEYS

    try:
        return KEYS[name.lower()]
    except KeyError:
        raise ValueError(f"unknown key {name!r}") from None
