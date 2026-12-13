"""Report 0x04: DPI stages, per-stage colours, angle snap and ripple.

Two layouts are involved. The official app *writes* 56 bytes with a fixed
``0x01`` at index 2; the mouse *reads back* the same block without that byte, so
every later field is one position earlier. ``normalize`` accepts both (the
checksum tells them apart) and returns the write layout, which is the one this
module uses everywhere.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .. import constants as c
from ..framing import FrameError, build, checksum, same_checksum_report

CHECKSUM_AT = 50
READ_CHECKSUM_AT = 49

#: sensor code table T[n] (n = 0..220) from AttackShark.exe @0x4ec024; T[n] ~ round(50n / 42.55)
T = (
    0xFFFFFF,
    1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 21, 22, 23,
    24, 25, 27, 28, 29, 30, 31, 32, 34, 35, 36, 37, 38, 39, 41, 42, 43, 44, 45, 47,
    48, 49, 50, 51, 52, 54, 55, 56, 57, 58, 59, 61, 62, 63, 64, 65, 67, 68, 69, 70,
    71, 72, 74, 75, 76, 77, 78, 79, 81, 82, 83, 84, 85, 87, 88, 89, 90, 91, 92, 94,
    95, 96, 97, 98, 99, 101, 102, 103, 104, 105, 107, 108, 109, 110, 111, 112, 114, 115, 116, 117,
    118, 119, 121, 122, 123, 124, 125, 127, 128, 129, 130, 131, 132, 134, 135, 136, 137, 138, 139, 141,
    142, 143, 144, 145, 147, 148, 149, 150, 151, 152, 154, 155, 156, 157, 158, 159, 161, 162, 163, 164,
    165, 167, 168, 169, 170, 171, 172, 174, 175, 176, 177, 178, 179, 181, 182, 183, 184, 185, 187, 188,
    189, 190, 191, 192, 194, 195, 196, 197, 198, 199, 201, 202, 203, 204, 205, 207, 208, 209, 210, 211,
    212, 214, 215, 216, 217, 218, 219, 221, 222, 223, 224, 225, 227, 228, 229, 230, 231, 232, 234, 235,
    118, 119, 121, 122, 123, 124, 125, 127, 128, 129, 130, 131, 132, 134, 135, 136, 137, 138, 139, 141,
)

DEFAULT_COLORS = (
    (0xFF, 0x00, 0x00),
    (0x00, 0xFF, 0x00),
    (0x00, 0x00, 0xFF),
    (0xFF, 0xFF, 0x00),
    (0x00, 0xFF, 0xFF),
    (0xFF, 0x00, 0xFF),
    (0xFF, 0x40, 0x00),
    (0xFF, 0xFF, 0xFF),
)
DEFAULT_DPI = (800, 1600, 2400, 3200, 5000, 22000, 800, 800)


def dpi_to_step(dpi: int) -> int:
    """Slider position n (1..320) for a DPI value."""
    if not c.DPI_MIN <= dpi <= c.DPI_MAX:
        raise ValueError(f"DPI must be {c.DPI_MIN}..{c.DPI_MAX}, not {dpi}")
    step = 50 if dpi <= 10000 else 100
    if dpi % step:
        # shortcut: above 10000 DPI the sensor only has 100 DPI steps; the next lower valid value is used
        dpi -= dpi % step
    return dpi // 50 if dpi <= 10000 else dpi // 100 + 100


def step_to_dpi(step: int) -> int:
    return 50 * step if step <= 200 else 100 * (step - 100)


def encode_step(step: int) -> tuple[int, int, int]:
    """``(sensor code, low flag, high flag)`` for slider step ``n``."""
    if not 1 <= step <= 320:
        raise ValueError(f"DPI step must be 1..320, not {step}")
    if step <= 200:
        return T[step], 0, 0
    if step <= 220:
        return T[step], 1, 0
    if step <= 300:
        return T[step - 100], 0, 1
    return round(step_to_dpi(step) / (42.55 * 4)), 1, 1


_DECODE: dict[tuple[int, int, int], int] = {}
for _n in range(1, 321):
    _DECODE[encode_step(_n)] = _n


def decode_step(code: int, low: int, high: int) -> int:
    step = _DECODE.get((code, low, high))
    if step is not None:
        return step
    dpi = code * 42.55 * 2 ** (low + high)
    return min(range(1, 321), key=lambda k: abs(step_to_dpi(k) - dpi))


def valid_dpi(dpi: int) -> bool:
    return c.DPI_MIN <= dpi <= c.DPI_MAX


@dataclass
class DpiStage:
    dpi: int
    enabled: bool = True
    color: tuple[int, int, int] = (0xFF, 0xFF, 0xFF)
    #: raw (code, low, high) as read, so an untouched stage is written back unchanged
    read_code: tuple[int, int, int] | None = None


@dataclass
class DpiSettings:
    stages: list[DpiStage] = field(default_factory=list)
    active: int = 2
    angle_snap: bool = False
    ripple: bool = True
    raw: bytes | None = None

    def __post_init__(self) -> None:
        if not self.stages:
            self.stages = default().stages

    def validate(self) -> None:
        if not 1 <= self.active <= len(self.stages):
            raise ValueError(f"active DPI stage must be 1..{len(self.stages)}")
        if not any(stage.enabled for stage in self.stages):
            raise ValueError("at least one DPI stage must be enabled")
        for stage in self.stages:
            if not valid_dpi(stage.dpi):
                raise ValueError(f"DPI must be {c.DPI_MIN}..{c.DPI_MAX}, not {stage.dpi}")
            r, g, b = stage.color
            if not all(0 <= value <= 255 for value in (r, g, b)):
                raise ValueError("colours must be RGB 0..255")


def default() -> DpiSettings:
    stages = []
    for i, (dpi, color) in enumerate(zip(DEFAULT_DPI, DEFAULT_COLORS, strict=True)):
        stages.append(DpiStage(dpi=dpi, enabled=i < c.DPI_STEPS, color=color))
    return DpiSettings(stages=stages, active=2, angle_snap=False, ripple=True)


def normalize(raw: bytes) -> bytes:
    """Return the 56-byte write layout for a report read from either firmware layout."""
    raw = bytes(raw)
    if same_checksum_report(raw, c.DPI, CHECKSUM_AT):
        return raw[: c.SIZES[c.DPI]]
    if same_checksum_report(raw, c.DPI, READ_CHECKSUM_AT, data_start=2):
        # read layout: insert the fixed 0x01 byte the app writes at index 2
        body = raw[:2] + b"\x01" + raw[2:]
        return frame_checksum(body, c.SIZES[c.DPI])
    raise FrameError("report 0x04: unknown layout or bad checksum")


def frame_checksum(body: bytes, size: int) -> bytes:
    out = bytearray(body[:size])
    if len(out) < size:
        out.extend(b"\x00" * (size - len(out)))
    out[0] = c.DPI
    out[1] = size
    out[CHECKSUM_AT:CHECKSUM_AT + 2] = checksum(out[3:CHECKSUM_AT])
    return bytes(out)


def parse(raw: bytes) -> DpiSettings:
    raw = normalize(raw)
    positions = []
    for i in range(c.STAGE_COUNT):
        code = raw[8 + i]
        low = raw[16 + i]
        high = (raw[6] >> i) & 1
        if code == 0:
            dpi = DEFAULT_DPI[i]
            read_code = (0, low, high)
        else:
            dpi = step_to_dpi(decode_step(code, low, high))
            read_code = (code, low, high)
        positions.append(
            DpiStage(
                dpi=dpi,
                enabled=bool((raw[5] >> i) & 1),
                color=(raw[25 + 3 * i], raw[26 + 3 * i], raw[27 + 3 * i]),
                read_code=read_code,
            )
        )
    active = raw[24] or 1
    return DpiSettings(
        stages=positions,
        active=min(max(active, 1), c.STAGE_COUNT),
        angle_snap=bool(raw[3]),
        ripple=bool(raw[4]),
        raw=raw,
    )


def encode(settings: DpiSettings) -> bytes:
    settings.validate()
    body = bytearray(c.SIZES[c.DPI])
    body[0:3] = (c.DPI, c.SIZES[c.DPI], 0x01)
    body[3] = int(settings.angle_snap)
    body[4] = int(settings.ripple)
    high_mask = 0
    for i, stage in enumerate(settings.stages[: c.STAGE_COUNT]):
        step = dpi_to_step(stage.dpi)
        read_code = stage.read_code
        if not stage.enabled and read_code is not None:
            # the hidden/disabled stages keep the exact code read from the mouse
            code, low, high = read_code
        elif read_code and read_code[0] and step_to_dpi(decode_step(*read_code)) == stage.dpi:
            code, low, high = read_code
        elif not stage.enabled:
            # a stage that was never set stays unset instead of gaining a value
            code, low, high = 0, 0, 0
        else:
            code, low, high = encode_step(step)
        if stage.enabled:
            body[5] |= 1 << i
        high_mask |= high << i
        body[8 + i] = code
        body[16 + i] = low
        r, g, b = stage.color
        body[25 + 3 * i : 28 + 3 * i] = bytes((r, g, b))
    body[6] = body[7] = high_mask
    body[24] = settings.active
    body[49] = 0x02  # confirmation flash, same as the official app
    return build(c.DPI, body, CHECKSUM_AT)


def diff(old: DpiSettings | None, new: DpiSettings) -> bool:
    if old is None:
        return True
    return (
        [s.dpi for s in old.stages] != [s.dpi for s in new.stages]
        or [s.enabled for s in old.stages] != [s.enabled for s in new.stages]
        or [s.color for s in old.stages] != [s.color for s in new.stages]
        or old.active != new.active
        or old.angle_snap != new.angle_snap
        or old.ripple != new.ripple
    )
