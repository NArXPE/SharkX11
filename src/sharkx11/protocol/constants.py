"""Protocol constants for the Attack Shark X11 (model page MS_4).

All values come from the official Windows application (AttackShark.exe, see
docs/research/Informe_X11_MS4.md) and were checked against the live unit where
possible. Read docs/PROTOCOL.md before changing any of them.
"""

from __future__ import annotations

VID = 0x1D57
PID_RECEIVER = 0xFA60
PID_WIRED = 0xFA55
PIDS = {PID_RECEIVER: "2.4G", PID_WIRED: "USB"}

#: byte 1 of every input report 0x03 identifies the model
MODELS = {
    0x85: "X6",
    0x4D: "X3",
    0x10: "R1",
    0x55: "X11",
    0x4E: "X3MAX",
    0xB1: "X1",
    0xBE: "X11PRO",
    0x01: "X3PRO",
    0x03: "V5SE",
    0x07: "X11SE",
    0x02: "X8SE",
    0x06: "X8 Plus",
    0x08: "X8 PRO",
    0x04: "G3",
    0x0E: "G3 PRO",
    0xE5: "V3 PRO",
    0x24: "V6",
    0xEA: "V3",
}
MODEL_X11 = 0x55

#: feature report id -> total size including the report id
SIZES = {0x04: 56, 0x05: 15, 0x06: 9, 0x08: 59, 0x09: 64, 0x0B: 8, 0xA0: 8}

DPI = 0x04
LIGHT = 0x05
POLLING = 0x06
BUTTONS = 0x08
MACRO = 0x09
IDENT = 0x0B
READ_REQ = 0xA0

#: The only report ids this tool ever writes. 0x0B is read-only: writing it
#: unpairs the 2.4G receiver in at least one documented unit.
WRITABLE = (DPI, LIGHT, POLLING, BUTTONS, MACRO)
READABLE = (DPI, LIGHT, POLLING, IDENT)

#: bootloader and other ids that must never be sent
FORBIDDEN = (0x10, 0x07, 0x0A, 0x0C, 0x22)

#: input report 0x03 event classes (byte 2)
EV_DPI = 0x10
EV_STAGE_COLOR = 0x20
EV_BATTERY = 0x40
EV_ACK = 0x50
EV_INTERNAL = 0x60
EV_LIGHT = 0x70
EV_KEY = 0x80

#: wired units report battery state 2 = full, otherwise charging
BATTERY_CHARGING = 3

POLLING_RATES = (125, 250, 500, 1000)
POLLING_CODES = {1000: 0x01, 500: 0x02, 250: 0x04, 125: 0x08}

DPI_MIN = 50
DPI_MAX = 22000
DPI_STEPS = 6
STAGE_COUNT = 8

LIGHT_MODES = (
    "off",
    "static",
    "breathing",
    "neon",
    "color_breathing",
    "static_dpi",
    "breathing_dpi",
)
BRIGHTNESS_MODES = ("static", "static_dpi")
SPEED_MIN, SPEED_MAX = 4, 8
BRIGHTNESS_MIN, BRIGHTNESS_MAX = 1, 8
DELAY_MIN, DELAY_MAX = 1, 60
DEBOUNCE_MIN, DEBOUNCE_MAX = 2, 25

#: button slots the X11 page exposes (left, right, middle, forward, back)
VISIBLE_BUTTONS = {"left": 0, "right": 1, "middle": 2, "forward": 6, "back": 7}
BUTTON_SLOTS = 18
WHEEL_UP, WHEEL_DOWN = 16, 17
MACRO_ACTION = 0x12
KEY_ACTION = 0x11
