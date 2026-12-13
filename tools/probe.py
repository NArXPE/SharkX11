#!/usr/bin/env python3
"""Read-only probe for the Attack Shark X11.

Contract:
  * input: an optional hidraw path; otherwise autodetect interface 2;
  * effect: no writes except the documented 0xA0 read grant;
  * output: structured JSON (or text) with device identity, descriptor feature
    sizes, raw frames and consistency checks;
  * limits: never writes 0x0B or any settings report; a sleeping mouse is
    reported as such instead of retried forever.

Usage: ``tools/probe.py [--device /dev/hidraw2] [--json]``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sharkx11.device import discovery  # noqa: E402
from sharkx11.device.errors import NoDeviceError, SharkError  # noqa: E402
from sharkx11.device.session import Session  # noqa: E402
from sharkx11.protocol import constants as c  # noqa: E402
from sharkx11.protocol import descriptor  # noqa: E402


def descriptor_sizes(info: discovery.DeviceInfo) -> dict[int, int]:
    node = Path("/sys/class/hidraw") / Path(info.path).name / "device" / "report_descriptor"
    try:
        return descriptor.feature_sizes(node.read_bytes())
    except OSError:
        return {}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--device")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--no-frames", action="store_true")
    args = parser.parse_args()
    try:
        info = discovery.discover(args.device)
        sizes = descriptor_sizes(info)
        output: dict[str, object] = {
            "device": {
                "path": info.path,
                "pid": f"{info.pid:04x}",
                "transport": info.transport,
                "name": info.name,
                "serial": info.serial,
            },
            "descriptor_feature_sizes": {f"{key:#04x}": value for key, value in sizes.items()},
            "expected_sizes": {f"{key:#04x}": value for key, value in c.SIZES.items()},
        }
        try:
            with Session(path=info.path) as session:
                output["identity"] = session.identify()
                if not args.no_frames:
                    frames = session.raw_read_all()
                    output["frames"] = {f"{key:#04x}": value.hex(" ") for key, value in frames.items()}
        except SharkError as exc:
            # the descriptor and identity are still useful while the mouse sleeps
            output["asleep"] = True
            output["error"] = str(exc)
        if args.json:
            print(json.dumps(output, indent=2, ensure_ascii=False))
        else:
            device = output["device"]
            print(f"{device['path']}  {device['transport']}  {device['name']}")
            if "identity" in output:
                identity = output["identity"]
                print(f"model={identity['model_name']} fw={identity['version']} battery={identity['battery']}")
            if output.get("asleep"):
                print(f"asleep: {output['error']}")
            print("descriptor sizes:", output["descriptor_feature_sizes"])
            for key, value in output.get("frames", {}).items():
                print(f"{key}: {value}")
        return 0
    except NoDeviceError as exc:
        print(f"probe: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
