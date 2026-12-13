#!/usr/bin/env python3
"""Capture settings frames and input events into a fixture file.

Read-only: uses the 0xA0 read grant and reads input reports. Writes nothing to
the mouse. Usage: ``tools/capture.py --out tests/fixtures/unit-name.json``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sharkx11.device import discovery  # noqa: E402
from sharkx11.device.errors import SharkError  # noqa: E402
from sharkx11.device.session import Session  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--device")
    parser.add_argument("--out", required=True)
    parser.add_argument("--events", type=float, default=3.0)
    args = parser.parse_args()
    try:
        info = discovery.discover(args.device)
        with Session(path=info.path) as session:
            events = []
            session.add_listener(lambda event: events.append(event.raw.hex(" ")))
            frames = session.raw_read_all()
            time.sleep(args.events)
            payload = {
                "captured": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "device": {
                    "pid": f"{info.pid:04x}",
                    "transport": info.transport,
                    "name": info.name,
                    "serial": info.serial,
                },
                "model": session.model,
                "battery": session.battery,
                "frames": {f"{key:#04x}": value.hex(" ") for key, value in frames.items()},
                "events": events,
            }
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(target)
        return 0
    except SharkError as exc:
        print(f"capture: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
