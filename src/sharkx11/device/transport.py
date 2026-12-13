"""hidraw transport: feature reports through ioctl and input reports through read()."""

from __future__ import annotations

import fcntl
import os
import select
from collections.abc import Iterator

from .discovery import DeviceInfo
from .errors import PermissionDeniedError


def _ioc(direction: int, nr: int, size: int) -> int:
    return (direction << 30) | (size << 16) | (ord("H") << 8) | nr


HIDIOCGFEATURE = 0x07
HIDIOCSFEATURE = 0x06
READ_WRITE = 3


class HidrawTransport:
    def __init__(self, info: DeviceInfo) -> None:
        self.info = info
        try:
            self.fd = os.open(info.path, os.O_RDWR | os.O_NONBLOCK)
        except PermissionError as exc:
            raise PermissionDeniedError(
                f"Permission denied on {info.path}. Install the udev rule "
                "(packaging/udev/70-sharkx11.rules) and reconnect the mouse."
            ) from exc
        except OSError as exc:
            raise PermissionDeniedError(f"Cannot open {info.path}: {exc}") from exc

    def close(self) -> None:
        if self.fd >= 0:
            os.close(self.fd)
            self.fd = -1

    def get_feature(self, report_id: int, size: int) -> bytes:
        buf = bytearray(size)
        buf[0] = report_id
        fcntl.ioctl(self.fd, _ioc(READ_WRITE, HIDIOCGFEATURE, size), buf)
        return bytes(buf)

    def send_feature(self, data: bytes) -> None:
        fcntl.ioctl(self.fd, _ioc(READ_WRITE, HIDIOCSFEATURE, len(data)), bytearray(data))

    def read(self, timeout: float = 0.0) -> bytes | None:
        if not select.select([self.fd], [], [], timeout)[0]:
            return None
        try:
            return os.read(self.fd, 64)
        except BlockingIOError:
            return None

    def events(self, timeout: float) -> Iterator[bytes]:
        """Yield raw input reports until ``timeout`` expires."""
        import time

        end = time.monotonic() + timeout
        while (left := end - time.monotonic()) > 0:
            data = self.read(left)
            if data is None:
                return
            yield data
