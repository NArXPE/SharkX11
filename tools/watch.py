#!/usr/bin/env python3
"""Wait for the mouse to wake, capture a full snapshot and (optionally) verify a same-value rewrite.

Read-only until ``SHARKX11_ALLOW_WRITE=1``. The write pass rewrites the DPI,
lighting and polling blocks with the values just read, checking each read-back;
it never touches buttons or macros, so a user button map is not overwritten.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sharkx11.device import discovery  # noqa: E402
from sharkx11.device.errors import SharkError  # noqa: E402
from sharkx11.device.session import Session  # noqa: E402
from sharkx11.protocol import constants as c  # noqa: E402
from sharkx11.protocol.reports import dpi, lighting, polling  # noqa: E402
from sharkx11.services.apply import Applier  # noqa: E402


def snapshot(session: Session) -> dict:
    info = session.identify()
    frames = session.raw_read_all()
    return {
        "info": info,
        "battery": session.battery,
        "frames": {f"{key:#04x}": value.hex(" ") for key, value in frames.items()},
        "decoded": {
            "dpi": {
                "stages": [
                    {"dpi": stage.dpi, "enabled": stage.enabled, "color": list(stage.color)}
                    for stage in dpi.parse(frames[c.DPI]).stages
                ],
                "active": dpi.parse(frames[c.DPI]).active,
                "angle_snap": dpi.parse(frames[c.DPI]).angle_snap,
                "ripple": dpi.parse(frames[c.DPI]).ripple,
            },
            "lighting": {k: v for k, v in lighting.parse(frames[c.LIGHT]).__dict__.items() if k != "raw"},
            "polling": polling.parse(frames[c.POLLING]).rate,
        },
    }


def main() -> int:
    deadline = time.time() + float(os.environ.get("SHARKX11_WATCH_SECONDS", "3600"))
    info = discovery.discover()
    print(f"watching {info.path} ({info.transport})", flush=True)
    with Session(path=info.path) as session:
        while time.time() < deadline:
            try:
                session.identify()
                before = snapshot(session)
                print(json.dumps({"captured": before}, indent=2, ensure_ascii=False), flush=True)
                Path("/tmp/opencode/x11-snapshot.json").write_text(
                    json.dumps(before, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
                )
                if os.environ.get("SHARKX11_ALLOW_WRITE") != "1":
                    return 0
                applier = Applier(session)
                current = applier.read_current()
                print("writing DPI block with the values just read...", flush=True)
                applier.apply_section("dpi", current, current=current, force=True)
                print("writing lighting block with the values just read...", flush=True)
                applier.apply_section("lighting", current, current=current, force=True)
                print("writing polling block with the values just read...", flush=True)
                applier.apply_section("polling", current, current=current, force=True)
                after = applier.read_current()
                result = {
                    "before": before,
                    "after": after.to_json(),
                    "initial_backup": str(next(iter(Path.home().glob(".local/share/sharkx11/backups/*initial*")), "")),
                }
                Path("/tmp/opencode/x11-write-validation.json").write_text(
                    json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
                )
                print("write pass verified", flush=True)
                return 0
            except SharkError as exc:
                print(f"asleep: {exc}", flush=True)
                time.sleep(3)
    print("deadline reached without a wake", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
