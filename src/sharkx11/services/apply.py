"""Apply settings by section, with the mandatory pre-write backup and read-back checks."""

from __future__ import annotations

import time

from ..device.errors import VerificationError
from ..device.session import Session
from ..model import backup as backup_model
from ..model.settings import Settings, settings_from_frames
from ..model.state import load_state, save_state
from ..protocol import constants as c
from ..protocol.reports import buttons as buttons_report
from ..protocol.reports import dpi as dpi_report
from ..protocol.reports import lighting as lighting_report
from ..protocol.reports import macros as macros_report
from ..protocol.reports import polling as polling_report

SECTIONS = ("dpi", "lighting", "polling", "buttons", "macros")


class Applier:
    def __init__(self, session: Session) -> None:
        self.session = session
        self._backed_up = False

    # ------------------------------------------------------------------ state
    def read_current(self) -> Settings:
        frames = self.session.raw_read_all()
        buttons, macros = load_state()
        model = self.session.model
        version = self.session.version.text if self.session.version else None
        return settings_from_frames(frames, buttons, macros, model, version)

    def _load_current(self, current: Settings | None) -> Settings:
        return current if current is not None else self.read_current()

    def _pre_write_backup(self, current: Settings) -> None:
        if self._backed_up:
            return
        backup_model.ensure_initial(self.session, current)
        self._backed_up = True

    # ------------------------------------------------------------------ writers
    def _write_dpi(self, dpi: dpi_report.DpiSettings) -> None:
        raw = dpi_report.encode(dpi)
        expected = dpi

        def verify(readback: bytes) -> None:
            actual = dpi_report.parse(readback)
            if (
                [s.dpi for s in actual.stages] != [s.dpi for s in expected.stages]
                or [s.enabled for s in actual.stages] != [s.enabled for s in expected.stages]
                or [s.color for s in actual.stages] != [s.color for s in expected.stages]
                or actual.active != expected.active
                or actual.angle_snap != expected.angle_snap
                or actual.ripple != expected.ripple
            ):
                raise VerificationError("DPI read-back differs from what was written")

        self.session.write_report(raw, verify)

    def _write_lighting(self, lighting: lighting_report.LightingSettings, dpi: dpi_report.DpiSettings) -> None:
        # The firmware ignores 0x05 unless 0x04 arrives first, even when DPI did not change.
        self._write_dpi(dpi)
        time.sleep(0.3)
        raw = lighting_report.encode(lighting)
        expected = lighting
        expected_brightness = (
            expected.brightness if expected.mode in c.BRIGHTNESS_MODES else c.BRIGHTNESS_MAX
        )

        def verify(readback: bytes) -> None:
            actual = lighting_report.parse(readback)
            if (
                actual.mode,
                actual.brightness,
                actual.speed,
                actual.color,
                actual.sleep,
                actual.deep_sleep,
                actual.debounce,
            ) != (
                expected.mode,
                expected_brightness,
                expected.speed,
                expected.color,
                expected.sleep,
                expected.deep_sleep,
                expected.debounce,
            ):
                raise VerificationError("lighting read-back differs from what was written")

        self.session.write_report(raw, verify)

    def _write_polling(self, polling: polling_report.PollingSettings) -> None:
        raw = polling_report.encode(polling)

        def verify(readback: bytes) -> None:
            if polling_report.parse(readback).rate != polling.rate:
                raise VerificationError("polling read-back differs from what was written")

        self.session.write_report(raw, verify)

    def _write_buttons(self, buttons: buttons_report.ButtonMap) -> None:
        self.session.write_report(buttons_report.encode(buttons))
        save_state(buttons, load_state()[1])

    def _write_macros(self, macros: macros_report.MacroSettings, buttons: buttons_report.ButtonMap) -> None:
        for index, action in enumerate(buttons.actions):
            if isinstance(action, tuple) and action and action[0] == "macro":
                if action[1] not in macros.macros:
                    raise ValueError(f"button {index} points to macro {action[1]}, which does not exist")
        save_state(buttons, macros)
        for slot, macro in sorted(macros.macros.items()):
            for packet in macros_report.encode_packets(macro, slot):
                self.session.write_report(packet)

    # ------------------------------------------------------------------ API
    def apply_section(
        self,
        section: str,
        settings: Settings,
        current: Settings | None = None,
        force: bool = False,
    ) -> bool:
        if section not in SECTIONS:
            raise ValueError(f"unknown section {section!r}")
        settings.validate()
        current = self._load_current(current)
        changed = {
            "dpi": dpi_report.diff(current.dpi, settings.dpi),
            "lighting": lighting_report.diff(current.lighting, settings.lighting),
            "polling": polling_report.diff(current.polling, settings.polling),
            "buttons": buttons_report.diff(current.buttons, settings.buttons),
            "macros": current.macros.as_json() != settings.macros.as_json(),
        }[section]
        if not changed and not force:
            return False
        if section == "dpi":
            self._pre_write_backup(current)
            self._write_dpi(settings.dpi)
        elif section == "lighting":
            self._pre_write_backup(current)
            self._write_lighting(settings.lighting, settings.dpi)
        elif section == "polling":
            self._pre_write_backup(current)
            self._write_polling(settings.polling)
        elif section == "buttons":
            self._pre_write_backup(current)
            self._write_buttons(settings.buttons)
        elif section == "macros":
            self._pre_write_backup(current)
            self._write_macros(settings.macros, settings.buttons)
        return True

    def apply_all(
        self,
        settings: Settings,
        force_full: bool = False,
        reason: str = "",
        current: Settings | None = None,
    ) -> list[str]:
        settings.validate()
        current = self._load_current(current)
        applied: list[str] = []
        for section in SECTIONS:
            if self.apply_section(section, settings, current=current, force=force_full):
                applied.append(section)
                current = self.read_current()
        return applied
