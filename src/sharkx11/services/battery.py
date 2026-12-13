"""Battery watchdog: 20 % and 10 % warnings with a single notification per threshold."""

from __future__ import annotations

from collections.abc import Callable

from ..device import events
from ..device.session import Session


class BatteryMonitor:
    def __init__(self, session: Session, on_warning: Callable[[int, bool, int], None] | None = None) -> None:
        self.session = session
        self.on_warning = on_warning
        self.warned: set[int] = set()
        session.add_listener(self._on_event)

    def _on_event(self, event: events.InputEvent) -> None:
        if not event.is_battery:
            return
        charging, percent = events.battery_from(event)
        if charging or percent > 25:
            self.warned.clear()
            return
        for threshold in (20, 10):
            if percent <= threshold and threshold not in self.warned:
                self.warned.add(threshold)
                if self.on_warning:
                    self.on_warning(threshold, charging, percent)

    @property
    def state(self) -> tuple[bool, int] | None:
        return self.session.battery
