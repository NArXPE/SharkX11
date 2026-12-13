# Fixtures

- `captured-x11.json` — frames used by the unit tests. `0x04`, `0x05`, `0x06`
  and `0x0b` come from the live unit (2026-12-12 17:10); `0x04_read` keeps the
  shifted layout returned when the host asks for a larger buffer.
- `captured-x11-live.json` — the complete snapshot of that moment: identity,
  battery, raw frames and decoded DPI/lighting/polling.
- The battery event `03 55 40 01 36` (54 %) is in the `events` list of
  `captured-x11.json`.

No frames are invented: if a report was not captured, the tests encode and
decode it locally instead of pretending it came from the device. The hardware
tests in `tests/hardware/` are the ones that need the real mouse.
