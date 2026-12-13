"""Frame helpers: 16-bit big-endian checksums, length checks and the read handshake."""

from __future__ import annotations

from . import constants as c


class FrameError(ValueError):
    """A report does not have the expected id, length or checksum."""


def checksum(data: bytes | bytearray) -> bytes:
    """16-bit sum, high byte first (the official app's checksum for every block)."""
    s = sum(data) & 0xFFFF
    return bytes((s >> 8, s & 0xFF))


def frame(body: bytes | bytearray, checksum_at: int) -> bytes:
    """Copy of ``body`` with the checksum of bytes 3..checksum_at-1 at ``checksum_at``."""
    if checksum_at + 2 > len(body):
        raise FrameError("checksum does not fit in the frame")
    out = bytearray(body)
    out[checksum_at:checksum_at + 2] = checksum(out[3:checksum_at])
    return bytes(out)


def validate(raw: bytes, report_id: int, checksum_at: int | None = None) -> bytes:
    """Return ``raw`` if it is a well-formed report, else raise :class:`FrameError`."""
    size = c.SIZES[report_id]
    if len(raw) < size:
        raise FrameError(f"report {report_id:#04x}: got {len(raw)} bytes, need {size}")
    raw = raw[:size]
    if raw[0] != report_id:
        raise FrameError(f"expected report {report_id:#04x}, got {raw[0]:#04x}")
    if raw[1] != size:
        raise FrameError(f"report {report_id:#04x}: length byte {raw[1]} != {size}")
    if checksum_at is not None and raw[checksum_at:checksum_at + 2] != checksum(raw[3:checksum_at]):
        raise FrameError(f"report {report_id:#04x}: bad checksum")
    return raw


def checksum_matches(raw: bytes, data_start: int, checksum_at: int) -> bool:
    return checksum_at + 2 <= len(raw) and raw[checksum_at:checksum_at + 2] == checksum(
        raw[data_start:checksum_at]
    )


def same_checksum_report(raw: bytes, report_id: int, checksum_at: int, data_start: int = 3) -> bool:
    """True when ``raw`` is a report of ``report_id`` with a valid checksum at the given place."""
    return (
        len(raw) >= checksum_at + 2
        and raw[0] == report_id
        and checksum_matches(raw, data_start, checksum_at)
    )


def build(report_id: int, payload: bytes | bytearray, checksum_at: int | None = None) -> bytes:
    """Build a report of exactly ``SIZES[report_id]`` bytes from its body."""
    size = c.SIZES[report_id]
    body = bytearray(size)
    body[: len(payload)] = payload
    body[0] = report_id
    body[1] = size
    if checksum_at is None:
        return bytes(body)
    return frame(body, checksum_at)


def read_request(report_id: int, flag: int | None = None) -> bytes:
    """The 0xA0 feature report that asks the mouse for ``report_id``.

    Layout confirmed in the official app: ``a0 id len 00 flag 00 00 00``.
    The version report uses flag 0.
    """
    if report_id not in c.SIZES:
        raise FrameError(f"unknown report {report_id:#04x}")
    if flag is None:
        flag = 0 if report_id == c.IDENT else 1
    return bytes((c.READ_REQ, report_id, c.SIZES[report_id], 0, flag, 0, 0, 0))


def parse_ack(raw: bytes) -> int | None:
    """Status of an input report ACK (``03 55 50 status``), or None."""
    if len(raw) >= 4 and raw[0] == 0x03 and raw[2] == c.EV_ACK:
        return raw[3]
    return None
