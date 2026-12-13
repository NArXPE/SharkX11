# Validation log

Date: 2026-12-12. Machine: Bazzite 45 (Fedora Atomic, KDE Wayland), kernel
`Linux`, Python 3.15 for development, Flatpak 1.18.6.

Bundle: `dist/SharkX11.flatpak`, 161 MB,
`sha256 3abfd7b2bcd6f34e2a86671af40fd590b9cd4fd7efa864b98a81b33f830b54e4`.

## Automated

| Check | Command | Result |
|---|---|---|
| Unit tests | `.venv/bin/pytest -q` | 56 passed, 4 hardware tests deselected |
| Lint | `.venv/bin/ruff check src tests tools` | clean |
| Types | `.venv/bin/mypy` | clean (Qt/CLI excluded by config) |
| Wheel | `pip wheel . --no-deps` | builds, includes QML, SVG and `en.qm` |
| QML smoke | `QT_QPA_PLATFORM=offscreen sharkx11 --qml-smoke` | all 9 pages load |
| CLI fake session | `tests/unit/test_cli_integration.py` | set/get/export/import/backup/profile/reset |
| Portable install | `HOME=/tmp/... ./packaging/install.sh --portable` | venv, wrappers, autostart and desktop file |
| Flatpak | `flatpak run --command=sharkx11ctl … list` | sees `/dev/hidraw2`, `1d57:fa60` |
| Flatpak GUI | `flatpak run --env=QT_QPA_PLATFORM=offscreen … --qml-smoke` | loads |
| Bundle | `./packaging/install.sh` from `dist/SharkX11.flatpak` | installs, wrappers and autostart created |
| Uninstall | `./packaging/uninstall.sh` then reinstall | removes app, wrappers, autostart and udev; reinstall clean |

## Hardware (real unit, 2.4G)

- Device: `1d57:fa60`, model `0x55`, firmware `1.12`, serial `LXD-001`.
- Battery event: `03 55 40 01 36` → 54 %, not charging.
- Full snapshot at 17:10: `0x0b`, `0x06`, `0x05`, `0x04` read with the grant
  and valid checksums. Snapshot: `tests/fixtures/captured-x11-live.json`.
- DPI read: 800 / 1200 / 2400 / 3200 / 5000 / 22000, active stage 3, angle snap
  off, ripple on, six stages enabled. The user’s stage 2 is 1200, not the
  documented 1600; the app respects the device.
- Lighting read: off, colour `#7f00ff`, brightness 8, speed 6, sleep 1,
  deep sleep 10, debounce 4.
- Polling read: 1000 Hz.
- Write test: the same values were rewritten section by section (DPI,
  lighting with the mandatory DPI prefix, polling). Every write was ACKed and
  the read-back matched. `tests/fixtures/hardware-write-validation.json`.
- Value change: DPI stage 1 was changed 800 → 1000, read back as 1000 and then
  restored to 800. `tests/fixtures/hardware-acceptance.json`.
- Initial backup: `~/.local/share/sharkx11/backups/20261212-171035-initial.json`.

## Not done on hardware

- A lighting value change and a polling value change were attempted in the same
  run; the mouse fell asleep between sections. Their same-value rewrites did
  pass earlier, so the codecs and ACK path are validated; a visible LED/rate
  change needs the mouse awake for longer.
- Button remapping was not written: the mouse cannot report its map back, and
  the local state only has defaults. Writing could destroy a custom map.
- Macros were not written for the same reason (onboard data, ACK-only).
- Cable `1d57:fa55` was not connected during the session.
- Suspend/resume, low-battery notification and clean reinstall after
  `rpm-ostree upgrade` remain in the manual checklist (`docs/INSTALL.md`).

## How to finish

```bash
sharkx11ctl info
sharkx11ctl diagnose
sharkx11ctl set polling 500   # and back to 1000
sharkx11ctl set light.mode static
sharkx11ctl set light.mode off
```

With the mouse awake, the GUI shows the real values and the Apply buttons
write and verify them. Follow the checklist in `docs/INSTALL.md`.
