"""Report 0x05: continuous lighting, sleep timers and debounce.

Like 0x04, the read-back from the mouse may come one byte shorter (the fixed
``0x01`` at index 2 is only present in writes); ``normalize`` checks the
checksum and restores the write layout.
"""

from __future__ import annotations

from dataclasses import dataclass

from .. import constants as c
from ..framing import FrameError, build, checksum, same_checksum_report

CHECKSUM_AT = 11
READ_CHECKSUM_AT = 10

MODES = c.LIGHT_MODES


@dataclass
class LightingSettings:
    mode: str = "off"
    brightness: int = 8
    speed: int = 6
    color: tuple[int, int, int] = (0x00, 0xFF, 0x00)
    sleep: int = 1
    deep_sleep: int = 10
    debounce: int = 4
    raw: bytes | None = None

    def validate(self) -> None:
        if self.mode not in MODES:
            raise ValueError(f"lighting mode must be one of {', '.join(MODES)}")
        if not c.BRIGHTNESS_MIN <= self.brightness <= c.BRIGHTNESS_MAX:
            raise ValueError(f"brightness must be {c.BRIGHTNESS_MIN}..{c.BRIGHTNESS_MAX}")
        if not c.SPEED_MIN <= self.speed <= c.SPEED_MAX:
            raise ValueError(f"speed must be {c.SPEED_MIN}..{c.SPEED_MAX}")
        if not c.DELAY_MIN <= self.sleep <= c.DELAY_MAX:
            raise ValueError(f"sleep must be {c.DELAY_MIN}..{c.DELAY_MAX} minutes")
        if not c.DELAY_MIN <= self.deep_sleep <= c.DELAY_MAX:
            raise ValueError(f"deep sleep must be {c.DELAY_MIN}..{c.DELAY_MAX} minutes")
        if not c.DEBOUNCE_MIN <= self.debounce <= c.DEBOUNCE_MAX:
            raise ValueError(f"debounce must be {c.DEBOUNCE_MIN}..{c.DEBOUNCE_MAX} ms")
        if not all(0 <= value <= 255 for value in self.color):
            raise ValueError("colour must be RGB 0..255")


def default() -> LightingSettings:
    return LightingSettings(raw=None)


def normalize(raw: bytes) -> bytes:
    raw = bytes(raw)
    if same_checksum_report(raw, c.LIGHT, CHECKSUM_AT):
        return raw[: c.SIZES[c.LIGHT]]
    if same_checksum_report(raw, c.LIGHT, READ_CHECKSUM_AT, data_start=2):
        body = raw[:2] + b"\x01" + raw[2:]
        return _rechecksum(body)
    raise FrameError("report 0x05: unknown layout or bad checksum")


def _rechecksum(body: bytes) -> bytes:
    out = bytearray(body[: c.SIZES[c.LIGHT]])
    out.extend(b"\x00" * (c.SIZES[c.LIGHT] - len(out)))
    out[0], out[1] = c.LIGHT, c.SIZES[c.LIGHT]
    out[CHECKSUM_AT:CHECKSUM_AT + 2] = checksum(out[3:CHECKSUM_AT])
    return bytes(out)


def parse(raw: bytes) -> LightingSettings:
    raw = normalize(raw)
    mode_index = (raw[3] >> 4) & 0x0F
    mode = MODES[mode_index] if mode_index < len(MODES) else "off"
    hardware_speed = raw[4] & 0x0F
    speed = 9 - hardware_speed if 1 <= hardware_speed <= 5 else 6
    return LightingSettings(
        mode=mode,
        brightness=(raw[5] & 0x0F) or 8,
        speed=min(max(speed, c.SPEED_MIN), c.SPEED_MAX),
        color=(raw[6], raw[7], raw[8]),
        sleep=raw[9] or 1,
        deep_sleep=((raw[4] & 0xF0) | (raw[5] >> 4)) or 10,
        debounce=raw[10] or 4,
        raw=raw,
    )


def encode(settings: LightingSettings) -> bytes:
    settings.validate()
    body = bytearray(c.SIZES[c.LIGHT])
    body[0:3] = (c.LIGHT, c.SIZES[c.LIGHT], 0x01)
    mode = MODES.index(settings.mode)
    body[3] = (mode << 4) | (body[3] & 0x0F)
    deep = settings.deep_sleep
    body[4] = (deep & 0xF0) | (9 - settings.speed)
    brightness = settings.brightness if settings.mode in c.BRIGHTNESS_MODES else 8
    body[5] = ((deep << 4) & 0xF0) | brightness
    body[6:9] = bytes(settings.color)
    body[9], body[10] = settings.sleep, settings.debounce
    return build(c.LIGHT, body, CHECKSUM_AT)


def diff(old: LightingSettings | None, new: LightingSettings) -> bool:
    if old is None:
        return True
    return (
        (old.mode, old.brightness, old.speed, old.color, old.sleep, old.deep_sleep, old.debounce)
        != (new.mode, new.brightness, new.speed, new.color, new.sleep, new.deep_sleep, new.debounce)
    )
