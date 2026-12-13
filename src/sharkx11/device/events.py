"""Input report 0x03: model, battery, DPI change and write acknowledgements."""

from __future__ import annotations

from dataclasses import dataclass

from ..protocol import constants as c


@dataclass
class InputEvent:
    model: int
    kind: int
    value: int
    value2: int
    raw: bytes

    @property
    def is_battery(self) -> bool:
        return self.kind == c.EV_BATTERY

    @property
    def is_ack(self) -> bool:
        return self.kind == c.EV_ACK

    @property
    def charging(self) -> bool:
        return self.value == c.BATTERY_CHARGING

    @property
    def battery_percent(self) -> int:
        return min(max(self.value2, 0), 100)


def parse(raw: bytes) -> InputEvent | None:
    if len(raw) < 5 or raw[0] != 0x03:
        return None
    return InputEvent(model=raw[1], kind=raw[2], value=raw[3], value2=raw[4], raw=bytes(raw[:5]))


def battery_from(event: InputEvent) -> tuple[bool, int]:
    return event.charging, event.battery_percent
