"""Apply service logic with a fake device (no hardware)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from sharkx11.model import backup as backup_model
from sharkx11.model.settings import Settings
from sharkx11.protocol import constants as c
from sharkx11.protocol.reports import dpi, lighting, polling
from sharkx11.services.apply import Applier


class FakeSession:
    """Stores feature reports and answers read-backs in the read layout."""

    def __init__(self) -> None:
        self.written: list[tuple[int, bytes]] = []
        self.model = c.MODEL_X11
        self.version = SimpleNamespace(text="1.12")
        self.battery = (False, 80)

    def raw_read_all(self) -> dict[int, bytes]:
        frames = {
            c.DPI: dpi.encode(dpi.default()),
            c.LIGHT: lighting.encode(lighting.default()),
            c.POLLING: polling.encode(polling.default()),
        }
        for report_id, value in list(frames.items()):
            frames[report_id] = self._read_layout(report_id, value)
        return frames

    @staticmethod
    def _read_layout(report_id: int, raw: bytes) -> bytes:
        if report_id == c.DPI:
            return raw[:2] + raw[3:]
        if report_id == c.LIGHT:
            return raw[:2] + raw[3:]
        if report_id == c.POLLING:
            return raw[:2] + raw[3:]
        return raw

    def write_report(self, raw: bytes, verify=None, skip_gap: bool = False) -> None:
        self.written.append((raw[0], raw))
        if verify is not None:
            verify(self._read_layout(raw[0], raw))


@pytest.fixture()
def applier(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    session = FakeSession()
    return Applier(session), session


def test_apply_polling_only(applier) -> None:
    applier, session = applier
    settings = applier.read_current()
    settings.polling.rate = 500
    applied = applier.apply_all(settings)
    assert applied == ["polling"]
    assert [report[0] for report in session.written] == [c.POLLING]
    assert backup_model.initial_backup() is not None


def test_apply_lighting_primes_dpi(applier) -> None:
    applier, session = applier
    settings = applier.read_current()
    settings.lighting.mode = "static"
    settings.lighting.color = (255, 0, 0)
    applied = applier.apply_all(settings)
    assert applied == ["lighting"]
    assert [report[0] for report in session.written] == [c.DPI, c.LIGHT]


def test_force_full_rewrites_everything(applier) -> None:
    applier, session = applier
    settings = applier.read_current()
    applied = applier.apply_all(settings, force_full=True)
    assert applied == ["dpi", "lighting", "polling", "buttons", "macros"]
    ids = [report[0] for report in session.written]
    assert ids[:4] == [c.DPI, c.DPI, c.LIGHT, c.POLLING]
    assert ids[4] == c.BUTTONS


def test_verification_failure_is_not_confirmed(applier) -> None:
    applier, session = applier
    settings = applier.read_current()
    settings.polling.rate = 500

    def broken(raw: bytes, verify=None, skip_gap: bool = False) -> None:
        session.written.append((raw[0], raw))
        if verify is not None:
            verify(polling.encode(polling.PollingSettings(rate=125)))

    session.write_report = broken  # type: ignore[method-assign]
    with pytest.raises(Exception, match="read-back"):
        applier.apply_section("polling", settings)


def test_settings_default_values() -> None:
    settings = Settings()
    assert settings.polling.rate == 1000
    assert settings.lighting.debounce == 4
    assert [stage.dpi for stage in settings.dpi.stages[:6]] == [800, 1600, 2400, 3200, 5000, 22000]
    assert settings.dpi.active == 2
