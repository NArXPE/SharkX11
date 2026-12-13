"""Session safety rules with a fake transport (no hardware)."""

from __future__ import annotations

import threading
import time
from types import SimpleNamespace

import pytest

from sharkx11.device import session as session_module
from sharkx11.device.errors import DeviceAsleepError, ProtocolError, WrongModelError
from sharkx11.device.session import Session
from sharkx11.protocol import constants as c
from sharkx11.protocol.reports import polling


class FakeTransport:
    def __init__(self) -> None:
        self.sent: list[bytes] = []
        self.session: Session | None = None
        self.report = polling.encode(polling.default())

    def send_feature(self, data: bytes) -> None:
        self.sent.append(bytes(data))
        if data[0] == c.POLLING and self.session is not None:
            self.session.acks.append(0)

    def get_feature(self, report_id: int, size: int) -> bytes:
        if report_id == c.READ_REQ:
            return bytes((c.READ_REQ, 1, 0, 0, 0, 0, 0, 0))
        return self.report[:size].ljust(size, b"\x00")

    def read(self, timeout: float = 0.0) -> bytes | None:
        return None

    def close(self) -> None:
        pass


def make_session(model: int = c.MODEL_X11, pid: int = c.PID_RECEIVER) -> Session:
    session = Session.__new__(Session)
    session.info = SimpleNamespace(pid=pid, transport="2.4G")
    session.transport = FakeTransport()
    session.transport.session = session
    session.lock = threading.RLock()
    session.condition = threading.Condition(session.lock)
    session.acks = []
    session.model = model
    session.battery = None
    session.last_event = time.monotonic()
    session.version = None
    session.raw_snapshot = {}
    session.listeners = []
    session.last_write = 0.0
    return session


def test_refuses_forbidden_report_before_touching_device() -> None:
    session = make_session()
    with pytest.raises(ProtocolError, match="forbidden"):
        session.write_report(bytes((0x10, 8, 1, 0, 0, 0, 0, 0)))
    assert session.transport.sent == []


def test_refuses_unknown_report() -> None:
    session = make_session()
    with pytest.raises(ProtocolError):
        session.write_report(bytes((0x22, 8, 1, 0, 0, 0, 0, 0)))


def test_refuses_wrong_model() -> None:
    session = make_session(model=0xBE)
    with pytest.raises(WrongModelError):
        session.write_report(polling.encode(polling.default()))
    assert session.transport.sent == []


def test_refuses_asleep_mouse() -> None:
    session = make_session()
    session.last_event = time.monotonic() - 20
    with pytest.raises(DeviceAsleepError):
        session.write_report(polling.encode(polling.default()))


def test_write_waits_for_ack(monkeypatch) -> None:
    monkeypatch.setattr(session_module, "ACK_WAIT", 0.01)
    monkeypatch.setattr(session_module, "ACK_TRIES", 2)
    monkeypatch.setattr(session_module, "WRITE_GAP", 0)
    session = make_session()
    calls = []
    session.write_report(polling.encode(polling.default()), verify=lambda raw: calls.append(raw))
    assert calls and calls[0][0] == c.POLLING
    assert session.transport.sent[0][0] == c.POLLING


def test_write_requires_ack(monkeypatch) -> None:
    monkeypatch.setattr(session_module, "ACK_WAIT", 0.01)
    monkeypatch.setattr(session_module, "ACK_TRIES", 2)
    monkeypatch.setattr(session_module, "WRITE_GAP", 0)
    session = make_session()
    session.transport.send_feature = lambda data: session.transport.sent.append(bytes(data))  # type: ignore[method-assign]
    with pytest.raises(DeviceAsleepError):
        session.write_report(polling.encode(polling.default()))


def test_rejects_bad_checksum() -> None:
    session = make_session()
    raw = bytearray(polling.encode(polling.default()))
    raw[4] ^= 0xFF
    with pytest.raises(ProtocolError, match="polling"):
        session.write_report(bytes(raw))


def test_rejects_bad_length() -> None:
    session = make_session()
    with pytest.raises(ProtocolError, match="must be"):
        session.write_report(bytes((c.POLLING, 9, 1, 1, 0xFE)))


def test_read_uses_exact_size_and_flag() -> None:
    session = make_session()
    raw = session.read_report(c.POLLING)
    assert raw[0] == c.POLLING
    first = session.transport.sent[0]
    assert first == bytes((0xA0, c.POLLING, 9, 0, 1, 0, 0, 0))
