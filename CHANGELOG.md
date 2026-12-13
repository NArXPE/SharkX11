# Changelog

All notable changes to SharkX11 are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/).

## [0.1.1] — 2026-12-13

### Fixed

- Clear the last model, transport, battery and diagnostics when the mouse
  disconnects, so the header no longer shows “Sin dispositivo” next to stale
  device data.
- Show “Sin datos” for an unknown battery in the sidebar and the summary, and
  reset the footer status on disconnect instead of keeping “El ratón está
  dormido” while no device is present.
- Label offline DPI, lighting and stage values as selected instead of
  active/current, matching the disabled Apply buttons.

## [0.1.0] — 2026-12-12

### Added

- Protocol layer for the Attack Shark X11: framing, checksums, report descriptor
  parser, read grant and codecs for DPI (`0x04`), lighting/power (`0x05`),
  polling (`0x06`), buttons (`0x08`), macros (`0x09`), version (`0x0B`) and the
  diagnostic profile blob (`0x0C`).
- Device layer: sysfs discovery of the interface-2 hidraw node, hidraw
  transport, event pump, typed errors, one-second write pacing, ACK waiting and
  read-back verification.
- PC profiles (versioned JSON), section diff, force-full rewrite, backup before
  the first write, export/import and initial/factory reset.
- Button remapping with the left-click safety rule and keyboard shortcuts.
- Onboard macro recorder over evdev (standard library) and the 3-report macro
  codec with 100-byte action buffer.
- PySide6/QML GUI: summary, DPI, lighting, polling, buttons, macros, power,
  profiles, settings/diagnostics; dark gaming theme with a vector mouse
  illustration; per-section Apply and Apply All; tray icon; autostart;
  battery warnings at 20 % and 10 %; Spanish/English translations.
- Sleep handling: the UI distinguishes “mouse asleep” from “no device”, shows a
  move-it banner, and retries the last change automatically when the mouse wakes.
- `sharkx11ctl` CLI: list, info, get, set, export, import, backup, restore,
  reset, diagnose, raw, apply, profile and macro commands.
- Flatpak manifest for `org.kde.Platform` + `io.qt.PySide.BaseApp` 6.11,
  metainfo, desktop entry, udev rules with the `70-` prefix, `install.sh`,
  `uninstall.sh`, `build.sh` and a portable install path.
- Documentation: PROTOCOL, HARDWARE, ARCHITECTURE, INSTALL and the original
  reverse-engineering report.
- Unit tests with a real captured frame, fake transport tests for apply/diff,
  and hardware markers for the live checklist.

### Notes

- Bluetooth, firmware/DFU, other Attack Shark models and onboard profiles are
  intentionally out of scope.
- Report `0x0B` is read-only; writing it can unpair the 2.4G receiver.
- Buttons and macros have no reliable read-back; the local JSON is the source
  of truth and a failed verification is never reported as success.
