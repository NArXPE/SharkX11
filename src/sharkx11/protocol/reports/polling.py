"""Report 0x06: polling rate."""

from __future__ import annotations

from dataclasses import dataclass

from .. import constants as c
from ..framing import FrameError, build

INVERSE = {code: rate for rate, code in c.POLLING_CODES.items()}


@dataclass
class PollingSettings:
    rate: int = 1000
    raw: bytes | None = None

    def validate(self) -> None:
        if self.rate not in c.POLLING_RATES:
            raise ValueError(f"polling rate must be one of {', '.join(map(str, c.POLLING_RATES))} Hz")


def default() -> PollingSettings:
    return PollingSettings(rate=1000)


def normalize(raw: bytes) -> bytes:
    """Accept the 9-byte report and the 8-byte read-back (no fixed byte)."""
    raw = bytes(raw)
    if len(raw) >= 9 and raw[0] == c.POLLING and raw[1] == c.SIZES[c.POLLING]:
        return raw[:9]
    if len(raw) >= 3 and raw[0] == c.POLLING and raw[2] in INVERSE:
        body = raw[:2] + b"\x01" + raw[2:]
        return bytes(body[:9]).ljust(9, b"\x00")
    raise FrameError("report 0x06: unknown layout")


def parse(raw: bytes) -> PollingSettings:
    raw = normalize(raw)
    rate = INVERSE.get(raw[3])
    if rate is None:
        raise FrameError(f"report 0x06: unknown rate code {raw[3]:#04x}")
    return PollingSettings(rate=rate, raw=raw)


def encode(settings: PollingSettings) -> bytes:
    settings.validate()
    code = c.POLLING_CODES[settings.rate]
    return build(c.POLLING, bytes((c.POLLING, c.SIZES[c.POLLING], 0x01, code, code ^ 0xFF, 0, 0, 0, 0)))


def diff(old: PollingSettings | None, new: PollingSettings) -> bool:
    return old is None or old.rate != new.rate
