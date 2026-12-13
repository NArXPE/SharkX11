"""Device discovery through sysfs (no udev dependency)."""

from __future__ import annotations

import glob
import os
from dataclasses import dataclass

from ..protocol import constants as c
from ..protocol import descriptor
from .errors import NoDeviceError

SYS = "/sys"
DEV = "/dev"


@dataclass
class DeviceInfo:
    path: str
    pid: int
    name: str
    transport: str
    serial: str
    interface: str = ""


def _read(path: str) -> bytes:
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError:
        return b""


def _uevent(path: str) -> dict[str, str]:
    text = _read(path).decode("utf-8", errors="replace")
    return dict(
        line.split("=", 1) for line in text.splitlines() if "=" in line
    )


def _settings_nodes() -> list[DeviceInfo]:
    found: list[DeviceInfo] = []
    for entry in sorted(glob.glob(f"{SYS}/class/hidraw/hidraw*")):
        base = os.path.basename(entry)
        uevent = _uevent(f"{entry}/device/uevent")
        hid_id = uevent.get("HID_ID", "")
        try:
            _, vid, pid = (int(part, 16) for part in hid_id.split(":"))
        except ValueError:
            continue
        if vid != c.VID or pid not in c.PIDS:
            continue
        raw = _read(f"{entry}/device/report_descriptor")
        if not descriptor.has_settings_collection(raw):
            continue
        interface = ""
        real = os.path.realpath(f"{entry}/device")
        parent = os.path.basename(os.path.dirname(real))
        if ":" in parent:
            interface = parent.rsplit(":", 1)[-1]
        found.append(
            DeviceInfo(
                path=f"{DEV}/{base}",
                pid=pid,
                name=uevent.get("HID_NAME", "Attack Shark X11").strip(),
                transport=c.PIDS[pid],
                serial=uevent.get("HID_UNIQ", ""),
                interface=interface,
            )
        )
    return found


def find_devices() -> list[DeviceInfo]:
    """Settings interfaces found in sysfs, receiver first."""
    nodes = _settings_nodes()
    return sorted(nodes, key=lambda node: node.pid != c.PID_RECEIVER)


def discover(path: str | None = None, prefer_wired: bool = False) -> DeviceInfo:
    nodes = _settings_nodes()
    if path:
        for node in nodes:
            if node.path == path:
                return node
        # allow an explicit hidraw node even when sysfs could not classify it
        return DeviceInfo(path=path, pid=c.PID_RECEIVER, name="explicit", transport="explicit", serial="")
    if not nodes:
        raise NoDeviceError(
            "No Attack Shark X11 found. Plug the 2.4G receiver or the USB cable and check `lsusb`."
        )
    preferred_pid = c.PID_WIRED if prefer_wired else c.PID_RECEIVER
    nodes.sort(key=lambda node: 0 if node.pid == preferred_pid else 1)
    return nodes[0]
