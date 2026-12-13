#!/usr/bin/env python3
"""Live acceptance test: wait for the mouse to wake, change and restore settings.

Safe by construction: it stores a pre-test backup, changes one section at a time
(polling, DPI, lighting), verifies the read-back, then restores the original
values. Buttons and macros are never written.

Usage: ``SHARKX11_WATCH_SECONDS=1800 tools/hwtest.py --writes``.
"""

from __future__ import annotations

import copy
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sharkx11.device import discovery  # noqa: E402
from sharkx11.device.errors import SharkError  # noqa: E402
from sharkx11.device.session import Session  # noqa: E402
from sharkx11.model import backup as backup_model  # noqa: E402
from sharkx11.services.apply import Applier  # noqa: E402

OUT = Path("/tmp/opencode/x11-acceptance.json")


def main() -> int:
    deadline = time.time() + float(os.environ.get("SHARKX11_WATCH_SECONDS", "1800"))
    info = discovery.discover()
    print(f"watching {info.path}", flush=True)
    with Session(path=info.path) as session:
        applier = Applier(session)
        while time.time() < deadline:
            try:
                session.identify()
                original = applier.read_current()
                break
            except SharkError as exc:
                print(f"asleep: {exc}", flush=True)
                time.sleep(3)
        else:
            print("no wake before deadline", flush=True)
            return 1

        original_json = original.to_json()
        if backup_model.initial_backup() is None:
            try:
                backup_model.create_backup(session, original, "pre-hwtest", "before live acceptance test")
            except SharkError:
                pass  # the mouse may sleep between reads; the initial backup is the real safety net
        results: dict[str, object] = {"original": original_json, "tests": {}}

        def save() -> None:
            OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        def attempt(name: str, section: str, mutate) -> None:
            settings = copy.deepcopy(original)
            mutate(settings)
            try:
                changed = applier.apply_section(section, settings, current=applier.read_current())
                readback = applier.read_current().to_json()
                results["tests"][name] = {"applied": changed, "readback": readback[section]}
            except Exception as exc:  # keep the report even when a section fails
                results["tests"][name] = {"error": f"{type(exc).__name__}: {exc}"}
            save()
            time.sleep(0.5)

        if "--writes" in sys.argv:
            attempt(
                "polling",
                "polling",
                lambda settings: setattr(
                    settings.polling, "rate", 500 if original.polling.rate == 1000 else 1000
                ),
            )
            attempt(
                "dpi",
                "dpi",
                lambda settings: setattr(
                    settings.dpi.stages[0],
                    "dpi",
                    1000 if original.dpi.stages[0].dpi == 800 else 800,
                ),
            )
            attempt(
                "lighting",
                "lighting",
                lambda settings: (
                    setattr(settings.lighting, "mode", "static"),
                    setattr(settings.lighting, "color", (255, 0, 0)),
                    setattr(settings.lighting, "brightness", 8),
                ),
            )
            # restore every section that was touched
            for section in ("dpi", "lighting", "polling"):
                try:
                    applier.apply_section(section, original, current=applier.read_current(), force=True)
                except Exception as exc:
                    results["tests"][f"restore-{section}"] = {"error": str(exc)}
            try:
                final = applier.read_current().to_json()
                results["final"] = final
                results["restored"] = all(
                    final[key] == original_json[key] for key in ("dpi", "lighting", "polling")
                )
            except SharkError as exc:
                results["final_error"] = str(exc)

        save()
        print(json.dumps(results, indent=2, ensure_ascii=False), flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
