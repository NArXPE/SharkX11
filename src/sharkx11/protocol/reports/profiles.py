"""Report 0x0C: onboard profile slots (diagnostic only).

The X11 does not use onboard profiles; the official page reads nothing from
here. We never write it. ``parse`` is only used by ``sharkx11ctl diagnose``.
"""

from __future__ import annotations

from dataclasses import dataclass

from .. import constants as c


@dataclass
class ProfileBlobInfo:
    length: int
    first_bytes: bytes
    raw: bytes


def parse(raw: bytes) -> ProfileBlobInfo:
    if not raw or raw[0] != 0x0C:
        raise ValueError("report 0x0c: wrong report")
    length = (raw[1] if len(raw) > 1 else 0) | ((raw[2] << 8) if len(raw) > 2 else 0)
    return ProfileBlobInfo(length=length, first_bytes=bytes(raw[:16]), raw=bytes(raw))


__all__ = ["ProfileBlobInfo", "parse", "c"]
