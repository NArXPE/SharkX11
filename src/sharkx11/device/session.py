"""One device session: lock, read grant, ACK wait, pacing, read-back verification.

Every write goes through :meth:`Session.write_report`, which enforces the safety
rules in docs/PROTOCOL.md: only known report ids, correct length and checksum,
X11 model present, at least one second between writes, ACK through the receiver
and a read-back check where the firmware supports reading.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable

from ..protocol import constants as c
from ..protocol import framing
from ..protocol.reports import buttons as buttons_report
from ..protocol.reports import dpi as dpi_report
from ..protocol.reports import lighting as lighting_report
from ..protocol.reports import version as version_report
from . import events
from .discovery import DeviceInfo, discover
from .errors import DeviceAsleepError, ProtocolError, WrongModelError
from .transport import HidrawTransport

READ_WAIT = {c.PID_RECEIVER: 0.5, c.PID_WIRED: 0.1}
ACK_WAIT = 0.5
ACK_TRIES = 10
WRITE_GAP = 1.0
AWAKE_WINDOW = 6.0


class Session:
    def __init__(self, path: str | None = None, prefer_wired: bool = False) -> None:
        self.info: DeviceInfo = discover(path, prefer_wired)
        self.transport = HidrawTransport(self.info)
        self.lock = threading.RLock()
        self.condition = threading.Condition(self.lock)
        self.acks: list[int] = []
        self.model: int | None = None
        self.battery: tuple[bool, int] | None = None
        self.last_event: float | None = None
        self.version: version_report.VersionInfo | None = None
        self.raw_snapshot: dict[int, bytes] = {}
        self.listeners: list[Callable[[events.InputEvent], None]] = []
        self.last_write = 0.0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._pump, name="sharkx11-events", daemon=True)
        self._thread.start()

    # ------------------------------------------------------------------ state
    @property
    def transport_name(self) -> str:
        return self.info.transport

    def close(self) -> None:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=1)
        self.transport.close()

    def __enter__(self) -> Session:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _pump(self) -> None:
        while not self._stop.is_set():
            try:
                data = self.transport.read(0.2)
            except OSError:
                break
            if not data:
                continue
            self._handle(data)

    def _handle(self, data: bytes) -> None:
        event = events.parse(data)
        if event is None:
            return
        with self.condition:
            self.model = event.model
            self.last_event = time.monotonic()
            if event.is_battery:
                self.battery = events.battery_from(event)
            if event.is_ack:
                self.acks.append(event.value)
                self.condition.notify_all()
        for listener in list(self.listeners):
            try:
                listener(event)
            except Exception:  # a listener must never kill the event pump
                pass

    def add_listener(self, listener: Callable[[events.InputEvent], None]) -> None:
        self.listeners.append(listener)

    def awake(self) -> bool:
        return self.last_event is not None and time.monotonic() - self.last_event < AWAKE_WINDOW

    def wait_model(self, timeout: float = 3.0) -> int:
        end = time.monotonic() + timeout
        with self.condition:
            while self.model is None and time.monotonic() < end:
                self.condition.wait(min(0.2, max(end - time.monotonic(), 0.01)))
            if self.model is None:
                raise DeviceAsleepError(
                    "The mouse did not answer. Wake it by moving it and try again."
                )
            return self.model

    def require_x11(self) -> None:
        model = self.wait_model()
        if model != c.MODEL_X11:
            name = c.MODELS.get(model, f"model {model:#04x}")
            raise WrongModelError(
                f"This is a {name}, not an Attack Shark X11 (model 0x55). Refusing to write."
            )

    def wait_awake(self, timeout: float = 3.0) -> None:
        end = time.monotonic() + timeout
        while not self.awake() and time.monotonic() < end:
            time.sleep(0.05)
        if not self.awake():
            raise DeviceAsleepError("The mouse is asleep. Move it and retry.")

    # ------------------------------------------------------------------ reads
    def _read_once(self, report_id: int) -> bytes:
        flag = 0 if report_id == c.IDENT else 1
        self.transport.send_feature(framing.read_request(report_id, flag))
        deadline = time.monotonic() + 1.0
        while time.monotonic() < deadline:
            time.sleep(0.05)
            answer = self.transport.get_feature(c.READ_REQ, c.SIZES[c.READ_REQ])
            if answer[1] == 0x01:
                size = c.SIZES[report_id]
                raw = self.transport.get_feature(report_id, size)
                if raw[0] != report_id:
                    raise ProtocolError(f"read {report_id:#04x}: got report {raw[0]:#04x}")
                return raw
        raise TimeoutError(f"no grant for report {report_id:#04x}")

    def read_report(self, report_id: int, attempts: int = 3) -> bytes:
        if report_id not in c.READABLE:
            raise ProtocolError(f"report {report_id:#04x} cannot be read")
        with self.lock:
            # fail fast while the mouse sleeps instead of holding the UI busy for seconds
            if not self.awake():
                self.wait_awake(3.0)
            wait = READ_WAIT[self.info.pid]
            for _ in range(attempts):
                try:
                    raw = self._read_once(report_id)
                except TimeoutError:
                    time.sleep(wait)
                    continue
                self.raw_snapshot[report_id] = raw
                return raw
            raise DeviceAsleepError(
                f"The mouse did not answer the read of report {report_id:#04x}. "
                "Move the mouse to wake it and retry."
            )

    def read_version(self) -> version_report.VersionInfo:
        raw = self.read_report(c.IDENT)
        self.version = version_report.parse(raw)
        return self.version

    # ------------------------------------------------------------------ writes
    @staticmethod
    def _validate_write(raw: bytes) -> None:
        report_id = raw[0]
        if report_id == c.DPI:
            framing.validate(raw, c.DPI, dpi_report.CHECKSUM_AT)
        elif report_id == c.LIGHT:
            framing.validate(raw, c.LIGHT, lighting_report.CHECKSUM_AT)
        elif report_id == c.POLLING:
            if raw[3] not in c.POLLING_CODES.values() or raw[4] != raw[3] ^ 0xFF:
                raise ProtocolError("report 0x06: invalid polling code or complement")
        elif report_id == c.BUTTONS:
            framing.validate(raw, c.BUTTONS, buttons_report.CHECKSUM_AT)
            buttons_report.parse(raw).validate()
        elif report_id == c.MACRO:
            if raw[1] not in (0x40, 0x0C) or raw[3] > 2:
                raise ProtocolError("report 0x09: invalid macro packet header")

    def write_report(
        self,
        raw: bytes,
        verify: Callable[[bytes], None] | None = None,
        skip_gap: bool = False,
    ) -> None:
        report_id = raw[0] if raw else -1
        if report_id in c.FORBIDDEN:
            raise ProtocolError(f"report {report_id:#04x} is forbidden")
        if report_id not in c.WRITABLE:
            raise ProtocolError(f"report {report_id:#04x} is not writable")
        if len(raw) != c.SIZES[report_id]:
            raise ProtocolError(f"report {report_id:#04x} must be {c.SIZES[report_id]} bytes")
        self._validate_write(raw)
        self.require_x11()
        self.wait_awake()
        with self.lock:
            gap = time.monotonic() - self.last_write
            if not skip_gap and gap < WRITE_GAP:
                time.sleep(WRITE_GAP - gap)
            if self.info.pid == c.PID_WIRED:
                self.transport.send_feature(raw)
                if verify is not None:
                    verify(self.read_report(report_id))
                self.last_write = time.monotonic()
                return
            with self.condition:
                self.acks.clear()
            for _ in range(ACK_TRIES):
                self.transport.send_feature(raw)
                deadline = time.monotonic() + ACK_WAIT
                with self.condition:
                    while time.monotonic() < deadline:
                        if self.acks:
                            status = self.acks.pop(0)
                            if status != 0:
                                raise ProtocolError(f"mouse rejected report {report_id:#04x} (status {status})")
                            break
                        self.condition.wait(max(0.01, min(0.1, deadline - time.monotonic())))
                    else:
                        status = None
                if status == 0:
                    self.last_write = time.monotonic()
                    if verify is not None:
                        verify(self.read_report(report_id))
                    return
            raise DeviceAsleepError(
                f"No confirmation for report {report_id:#04x}. The mouse is asleep or out of range."
            )

    # ------------------------------------------------------------------ diagnostics
    def identify(self) -> dict[str, object]:
        version = self.read_version()
        model = self.model if self.model is not None else self.wait_model()
        return {
            "path": self.info.path,
            "name": self.info.name,
            "transport": self.info.transport,
            "serial": self.info.serial,
            "pid": f"{self.info.pid:04x}",
            "model": f"{model:#04x}",
            "model_name": c.MODELS.get(model, "unknown"),
            "version": version.text,
            "battery": self.battery,
        }

    def raw_read_all(self) -> dict[int, bytes]:
        result: dict[int, bytes] = {}
        for report_id in (c.IDENT, c.POLLING, c.LIGHT, c.DPI):
            result[report_id] = self.read_report(report_id)
        return result
