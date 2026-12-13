"""Report 0x0B: firmware/version block (read-only).

Never write this report: it is the receiver identification/control block and a
write unpairs the 2.4G dongle on documented units.
"""

from __future__ import annotations

from dataclasses import dataclass

from .. import constants as c
from ..framing import FrameError


@dataclass
class VersionInfo:
    major: int
    minor: int
    raw: bytes

    @property
    def text(self) -> str:
        return f"{self.major}.{self.minor:02x}"


def parse(raw: bytes) -> VersionInfo:
    if len(raw) < 4 or raw[0] != c.IDENT:
        raise FrameError("report 0x0b: wrong report")
    return VersionInfo(major=raw[2], minor=raw[3], raw=bytes(raw[: c.SIZES[c.IDENT]]))
