"""Macro recorder over Linux evdev, using the standard library only.

Reads ``/dev/input/event*`` with ``struct`` instead of python-evdev (which does
not build on newer Python versions and is not needed here). Only the SharkX11
keyboard and receiver are opened, and only EV_KEY events are recorded; pointer
movement is ignored because the macro protocol has no movement codes.
"""

from __future__ import annotations

import glob
import os
import select
import struct
import threading
import time
from collections.abc import Callable

from ...protocol.reports.macros import Macro, MacroEvent

EV_KEY = 0x01

#: Linux input key codes -> HID keyboard usage
KEY_MAP: dict[int, int] = {
    **{30 + i: 0x04 + i for i in range(26)},  # KEY_A..KEY_Z
    **{2 + i: 0x1E + i for i in range(9)},  # KEY_1..KEY_9
    11: 0x27,  # KEY_0
    28: 0x28,  # Enter
    1: 0x29,  # Esc
    14: 0x2A,  # Backspace
    15: 0x2B,  # Tab
    57: 0x2C,  # Space
    12: 0x2D,  # Minus
    13: 0x2E,  # Equal
    26: 0x2F,  # Left brace
    27: 0x30,  # Right brace
    43: 0x31,  # Backslash
    39: 0x33,  # Semicolon
    40: 0x34,  # Apostrophe
    41: 0x35,  # Grave
    51: 0x36,  # Comma
    52: 0x37,  # Dot
    53: 0x38,  # Slash
    58: 0x39,  # Caps lock
    **{59 + i: 0x3A + i for i in range(10)},  # F1..F10
    87: 0x45,  # F11
    88: 0x46,  # F12
    99: 0x46,  # Print screen (same usage family)
    70: 0x47,  # Scroll lock
    119: 0x48,  # Pause
    110: 0x49,  # Insert
    102: 0x4A,  # Home
    104: 0x4B,  # Page up
    111: 0x4C,  # Delete
    107: 0x4D,  # End
    109: 0x4E,  # Page down
    106: 0x4F,  # Right
    105: 0x50,  # Left
    108: 0x51,  # Down
    103: 0x52,  # Up
    69: 0x53,  # Num lock
    98: 0x54,  # KP /
    55: 0x55,  # KP *
    74: 0x56,  # KP -
    78: 0x57,  # KP +
    96: 0x58,  # KP enter
    29: 0xE0,  # Left ctrl
    42: 0xE1,  # Left shift
    56: 0xE2,  # Left alt
    125: 0xE3,  # Left meta
    97: 0xE4,  # Right ctrl
    54: 0xE5,  # Right shift
    100: 0xE6,  # Right alt
    126: 0xE7,  # Right meta
}

MOUSE_MAP: dict[int, int] = {
    0x110: 0xF1,  # BTN_LEFT
    0x111: 0xF2,  # BTN_RIGHT
    0x112: 0xF3,  # BTN_MIDDLE
    0x113: 0xF4,  # BTN_SIDE (back)
    0x114: 0xF5,  # BTN_EXTRA (forward)
    0x115: 0xF5,  # BTN_FORWARD
    0x116: 0xF4,  # BTN_BACK
}

EVENT_SIZE = struct.calcsize("@llHHi")
VENDORS = {(0x1D57, 0xFA60), (0x258A, 0x0190)}


class RecorderError(RuntimeError):
    pass


def _read_text(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def find_devices() -> list[str]:
    """Event nodes of the X11 receiver and the documented keyboard."""
    found = []
    for node in sorted(glob.glob("/sys/class/input/event*")):
        device = f"{node}/device"
        try:
            vendor = int(_read_text(f"{device}/id/vendor"), 16)
            product = int(_read_text(f"{device}/id/product"), 16)
        except ValueError:
            continue
        if (vendor, product) in VENDORS:
            found.append(f"/dev/input/{os.path.basename(node)}")
    return found


class Recorder:
    """Records key/button events until :meth:`stop` is called."""

    def __init__(self, on_event: Callable[[MacroEvent], None] | None = None) -> None:
        self.on_event = on_event
        self.events: list[MacroEvent] = []
        self.last_error: str | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._fds: list[int] = []
        self._last = 0.0

    @property
    def recording(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.recording:
            return
        nodes = find_devices()
        if not nodes:
            raise RecorderError(
                "No X11 receiver or documented keyboard found. Install the udev rule and reconnect."
            )
        opened = []
        try:
            for node in nodes:
                try:
                    opened.append(os.open(node, os.O_RDONLY | os.O_NONBLOCK))
                except PermissionError:
                    continue
        except OSError as exc:
            self.last_error = str(exc)
        if not opened:
            raise RecorderError("Permission denied on /dev/input; install the udev uaccess rules")
        self._fds = opened
        self.events.clear()
        self.last_error = None
        self._stop.clear()
        self._last = time.monotonic()
        self._thread = threading.Thread(target=self._run, name="sharkx11-recorder", daemon=True)
        self._thread.start()

    def stop(self) -> list[MacroEvent]:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None
        for fd in self._fds:
            try:
                os.close(fd)
            except OSError:
                pass
        self._fds.clear()
        return list(self.events)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                ready, _, _ = select.select(self._fds, [], [], 0.1)
            except (OSError, ValueError):
                return
            for fd in ready:
                try:
                    data = os.read(fd, EVENT_SIZE * 64)
                except OSError as exc:
                    self.last_error = str(exc)
                    continue
                for offset in range(0, len(data) - EVENT_SIZE + 1, EVENT_SIZE):
                    _, _, event_type, code, value = struct.unpack_from("@llHHi", data, offset)
                    self._handle(event_type, code, value)

    def _handle(self, event_type: int, code: int, value: int) -> None:
        if event_type != EV_KEY or value == 2:
            return
        key = KEY_MAP.get(code) or MOUSE_MAP.get(code)
        if key is None:
            return
        now = time.monotonic()
        delay = 0 if not self.events else int(round((now - self._last) * 100)) * 10
        self._last = now
        macro_event = MacroEvent(key=key, delay_ms=max(0, min(delay, 50000)), press=value == 1)
        self.events.append(macro_event)
        if self.on_event:
            self.on_event(macro_event)

    def to_macro(self, name: str, mode: str = "repeat", loops: int = 1) -> Macro:
        macro = Macro(name=name, mode=mode, loops=loops, events=list(self.events))
        macro.validate()
        return macro
