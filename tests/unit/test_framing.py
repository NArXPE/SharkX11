"""Framing, checksums and report normalisation."""

from __future__ import annotations

import pytest

from sharkx11.protocol import constants as c
from sharkx11.protocol import descriptor, framing
from sharkx11.protocol.reports import dpi, lighting, polling

REAL_DESCRIPTOR = bytes.fromhex(
    "0501 0980 a101 8501 0501 1981 2983 1500 2501 9503 7501 8106 9501 7505 8101 c005"
    "0c09 01a1 0185 0215 0026 8003 1900 2a80 0375 1095 0181 00c0 050a 0900 a101 8503"
    "19a0 29a0 1500 2500 7508 9504 8102 c005 0b09 00a1 0185 0419 0129 0195 37b1 0285"
    "0519 0229 0295 0eb1 0285 0619 0329 0395 08b1 0285 0719 0429 0495 07b1 0285 0819"
    "0529 0595 3ab1 0285 0919 0629 0695 3fb1 0285 0a19 0729 0795 07b1 0285 0b19 0829"
    "0895 07b1 0285 0c19 0929 0995 09b1 0285 1019 0a29 0a95 07b1 0285 a019 0b29 0b95"
    "07b1 0285 2219 0c29 0c95 3fb1 02c0"
)


def test_checksum_is_big_endian() -> None:
    assert framing.checksum(b"\x01\x02\x03") == b"\x00\x06"
    assert framing.checksum(b"\xff\xff") == b"\x01\xfe"


def test_read_request_layout() -> None:
    assert framing.read_request(0x04) == bytes((0xA0, 0x04, 0x38, 0, 1, 0, 0, 0))
    assert framing.read_request(0x0B) == bytes((0xA0, 0x0B, 0x08, 0, 0, 0, 0, 0))


def test_descriptor_matches_real_sizes() -> None:
    sizes = descriptor.feature_sizes(REAL_DESCRIPTOR)
    assert sizes[0x04] == 56
    assert sizes[0x05] == 15
    assert sizes[0x06] == 9
    assert sizes[0x08] == 59
    assert sizes[0x09] == 64
    assert sizes[0x0B] == 8
    assert sizes[0xA0] == 8
    assert descriptor.has_settings_collection(REAL_DESCRIPTOR)


def test_validate_rejects_bad_length_and_checksum() -> None:
    good = dpi.encode(dpi.default())
    assert framing.validate(good, c.DPI, dpi.CHECKSUM_AT) == good
    bad = bytearray(good)
    bad[10] ^= 0xFF
    with pytest.raises(framing.FrameError):
        framing.validate(bytes(bad), c.DPI, dpi.CHECKSUM_AT)
    with pytest.raises(framing.FrameError):
        framing.validate(good[:30], c.DPI, dpi.CHECKSUM_AT)


def test_normalize_read_layout(captured) -> None:
    from conftest import frame_bytes

    raw = frame_bytes(captured, "0x04_read")
    canonical = dpi.normalize(raw)
    assert len(canonical) == 56
    assert canonical[0:3] == b"\x04\x38\x01"
    assert framing.checksum_matches(canonical, 3, dpi.CHECKSUM_AT)
    # reading it twice is stable
    assert dpi.normalize(canonical) == canonical


def test_lighting_normalize_read_layout() -> None:
    canonical = lighting.encode(lighting.default())
    read_layout = canonical[:2] + canonical[3:] + b"\x00"
    parsed = lighting.parse(read_layout)
    assert parsed.mode == "off"
    assert parsed.debounce == 4
    assert parsed.deep_sleep == 10


def test_polling_normalize_read_layout() -> None:
    canonical = polling.encode(polling.default())
    read_layout = canonical[:2] + canonical[3:]
    assert polling.parse(read_layout).rate == 1000
