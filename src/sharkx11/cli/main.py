"""``sharkx11ctl``: diagnostics and configuration without the GUI."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

from .. import __version__
from ..device import discovery
from ..device.errors import DeviceAsleepError, NoDeviceError, SharkError, WrongModelError
from ..device.session import Session
from ..model import backup as backup_model
from ..model import profiles as profile_model
from ..model.settings import Settings, factory_defaults
from ..model.state import load_state
from ..protocol import constants as c
from ..protocol.reports import buttons as buttons_report
from ..protocol.reports import dpi as dpi_report
from ..protocol.reports import macros as macros_report
from ..services.apply import Applier
from ..services.i18n import tr


def _open(args: argparse.Namespace) -> Session:
    return Session(path=getattr(args, "device", None), prefer_wired=getattr(args, "wired", False))


def _print_json(data: object) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def _human_settings(settings: Settings) -> str:
    lines = [f"{tr('app.name')} — {settings.firmware or '?'}"]
    dpi = ", ".join(f"{s.dpi}{'' if s.enabled else ' (off)'}" for s in settings.dpi.stages)
    lines.append(f"DPI: {dpi}  active={settings.dpi.active}  angle_snap={settings.dpi.angle_snap}  ripple={settings.dpi.ripple}")
    light = settings.lighting
    lines.append(
        f"Light: {light.mode}  brightness={light.brightness}  speed={light.speed}  "
        f"color=#{light.color[0]:02x}{light.color[1]:02x}{light.color[2]:02x}"
    )
    lines.append(f"Polling: {settings.polling.rate} Hz  Debounce: {light.debounce}  Sleep: {light.sleep} min")
    for name in c.VISIBLE_BUTTONS:
        action = settings.buttons.get(name)
        if isinstance(action, tuple) and action[0] == "key":
            value = f"key:{buttons_report.shortcut_text(action)}"
        elif isinstance(action, tuple) and action[0] == "macro":
            value = f"macro:{action[1]}"
        else:
            value = str(action)
        lines.append(f"Button {name}: {value}")
    if settings.macros.macros:
        lines.append("Macros: " + ", ".join(f"{slot}={m.name}" for slot, m in settings.macros.macros.items()))
    return "\n".join(lines)


# ------------------------------------------------------------------ commands
def cmd_list(args: argparse.Namespace) -> int:
    devices = discovery.find_devices()
    if args.json:
        _print_json([node.__dict__ for node in devices])
        return 0
    if not devices:
        print(tr("device.none"))
        return 1
    for node in devices:
        print(f"{node.path}  {node.transport}  {node.name}  {node.serial}")
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    with _open(args) as session:
        info = session.identify()
        model = session.model
        if not args.json:
            print(f"Modelo: {info['model_name']} ({info['model']})")
            print(f"Firmware: {info['version']}")
            print(f"Transporte: {info['transport']}  ({info['path']})")
            if session.battery is not None:
                charging, percent = session.battery
                print(f"Batería: {percent} %{' (cargando)' if charging else ''}")
            else:
                print("Batería: sin datos (mueve el ratón)")
            if model != c.MODEL_X11:
                print("AVISO: no es un X11; las escrituras están bloqueadas.", file=sys.stderr)
        else:
            _print_json(info)
    return 0


def cmd_get(args: argparse.Namespace) -> int:
    with _open(args) as session:
        applier = Applier(session)
        settings = applier.read_current()
        if args.json or not args.key:
            _print_json(settings.to_json())
            return 0
        key = args.key
        data = settings.to_json()
        value = data
        for part in key.split("."):
            if isinstance(value, dict):
                if part not in value:
                    print(f"unknown key {key}", file=sys.stderr)
                    return 2
                value = value[part]
            elif isinstance(value, list) and part.isdigit():
                value = value[int(part) - 1]
            else:
                print(f"unknown key {key}", file=sys.stderr)
                return 2
        print(json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value)
    return 0


def _parse_bool(text: str) -> bool:
    if text.lower() in ("1", "on", "true", "yes", "si", "sí"):
        return True
    if text.lower() in ("0", "off", "false", "no"):
        return False
    raise ValueError(f"expected on/off, not {text!r}")


def _parse_color(text: str) -> tuple[int, int, int]:
    value = text.lstrip("#")
    if len(value) != 6:
        raise ValueError("colour must be rrggbb or #rrggbb")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _parse_button_value(text: str) -> buttons_report.Action:
    if text.startswith("key:"):
        return buttons_report.parse_shortcut(text[4:])
    if text.startswith("macro:"):
        return ("macro", int(text[6:]))
    if text.startswith("raw:"):
        parts = [int(part, 0) for part in text[4:].split(",")]
        if len(parts) != 3:
            raise ValueError("raw action needs three bytes")
        return ("raw", parts[0], parts[1], parts[2])
    return text


def _apply_set(settings: Settings, key: str, value: str) -> str:
    """Mutate ``settings`` and return the section that must be written."""
    if key == "dpi":
        values = [int(part) for part in value.split(",")]
        for index, dpi in enumerate(values):
            settings.dpi.stages[index].dpi = dpi
        return "dpi"
    if key.startswith("dpi."):
        part = key[4:]
        if part == "active":
            settings.dpi.active = int(value)
        elif part in ("angle_snap", "ripple"):
            setattr(settings.dpi, part, _parse_bool(value))
        elif part.isdigit() and 1 <= int(part) <= 8:
            stage = settings.dpi.stages[int(part) - 1]
            if value.isdigit():
                stage.dpi = int(value)
            else:
                raise ValueError("DPI must be a number")
        elif part.endswith(".color") and part[:-6].isdigit():
            settings.dpi.stages[int(part[:-6]) - 1].color = _parse_color(value)
        elif part.endswith(".enabled") and part[:-8].isdigit():
            settings.dpi.stages[int(part[:-8]) - 1].enabled = _parse_bool(value)
        else:
            raise ValueError(f"unknown DPI key {key}")
        return "dpi"
    mapping = {
        "polling": ("polling", "rate", int),
        "debounce": ("lighting", "debounce", int),
        "light.mode": ("lighting", "mode", str),
        "light.brightness": ("lighting", "brightness", int),
        "light.speed": ("lighting", "speed", int),
        "light.color": ("lighting", "color", _parse_color),
        "light.sleep": ("lighting", "sleep", int),
        "light.deep_sleep": ("lighting", "deep_sleep", int),
    }
    if key in mapping:
        section, field, convert = mapping[key]
        target = settings.lighting if section == "lighting" else settings.polling
        setattr(target, field, convert(value))
        return section
    if key.startswith("button."):
        settings.buttons.set(key[7:], _parse_button_value(value))
        return "buttons"
    raise ValueError(f"unknown setting {key!r}")


def cmd_set(args: argparse.Namespace) -> int:
    with _open(args) as session:
        applier = Applier(session)
        current = applier.read_current()
        settings = copy.deepcopy(current)
        section = _apply_set(settings, args.key, args.value)
        settings.validate()
        if args.dry_run:
            print(json.dumps(settings.to_json(), indent=2, ensure_ascii=False))
            print(f"(dry run: would write {section})", file=sys.stderr)
            return 0
        changed = applier.apply_section(section, settings, current=current)
        print(tr("apply.done") if changed else tr("apply.nothing"), file=sys.stderr)
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    with _open(args) as session:
        settings = Applier(session).read_current()
        target = Path(args.file) if args.file else profile_model.documents_dir() / "SharkX11" / "export.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(settings.to_json(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{target}")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    path = Path(args.file)
    data = json.loads(path.read_text(encoding="utf-8"))
    settings = Settings.from_json(data.get("settings", data))
    with _open(args) as session:
        applier = Applier(session)
        current = applier.read_current()
        applied = applier.apply_all(settings, force_full=args.force_full, current=current)
        print(", ".join(applied) if applied else tr("apply.nothing"))
    return 0


def cmd_diagnose(args: argparse.Namespace) -> int:
    with _open(args) as session:
        info = session.identify()
        frames = session.raw_read_all()
        report = {
            "device": info,
            "battery": session.battery,
            "frames": {f"{key:#04x}": value.hex(" ") for key, value in frames.items()},
            "checks": {},
        }
        checks = report["checks"]
        try:
            dpi = dpi_report.parse(frames[c.DPI])
            checks["dpi"] = {
                "ok": True,
                "stages": [stage.dpi for stage in dpi.stages],
                "enabled": [stage.enabled for stage in dpi.stages],
                "active": dpi.active,
                "angle_snap": dpi.angle_snap,
                "ripple": dpi.ripple,
            }
        except Exception as exc:  # diagnostics must report, not crash
            checks["dpi"] = {"ok": False, "error": str(exc)}
        try:
            from ..protocol.reports import lighting as lighting_report
            from ..protocol.reports import polling as polling_report

            lighting = lighting_report.parse(frames[c.LIGHT])
            checks["lighting"] = {"ok": True, **{k: v for k, v in lighting.__dict__.items() if k != "raw"}}
            polling = polling_report.parse(frames[c.POLLING])
            checks["polling"] = {"ok": True, "rate": polling.rate}
        except Exception as exc:
            checks["lighting"] = {"ok": False, "error": str(exc)}
        try:
            raw = frames[c.IDENT]
            checks["version"] = {
                "ok": True,
                "bytes": raw.hex(" "),
                "note": "0x0b is read-only; writing it can unpair the receiver",
            }
        except Exception as exc:
            checks["version"] = {"ok": False, "error": str(exc)}
        if args.json:
            _print_json(report)
        else:
            print(f"Device: {info['model_name']} ({info['model']}) fw {info['version']} via {info['transport']}")
            for key, value in frames.items():
                print(f"{key}: {value.hex(' ')}")
            for name, check in checks.items():
                print(f"{name}: {'ok' if check.get('ok') else 'FAIL'}")
        return 0


def cmd_raw(args: argparse.Namespace) -> int:
    with _open(args) as session:
        if args.read is None and args.write is None:
            print("use --read <id> or --write <hex>", file=sys.stderr)
            return 2
        if args.read is not None:
            raw = session.read_report(int(args.read, 0))
            print(raw.hex(" "))
            return 0
        data = bytes.fromhex(args.write.replace(" ", ""))
        session.write_report(data)
        print("written")
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    profile = profile_model.load_profile(args.profile)
    with _open(args) as session:
        applier = Applier(session)
        current = applier.read_current()
        applied = applier.apply_all(profile.settings, force_full=args.force_full, current=current)
        if applied:
            profile_model.set_active_profile(profile.name)
            print(tr("profile.applied", name=profile.name, sections=", ".join(applied)), file=sys.stderr)
        else:
            print(tr("apply.nothing"))
    return 0


def cmd_profile(args: argparse.Namespace) -> int:
    if args.action == "list":
        profiles = profile_model.list_profiles()
        active = profile_model.active_profile_name()
        if args.json:
            _print_json([{"name": p.name, "active": p.name == active, "path": str(p.path)} for p in profiles])
        else:
            for profile in profiles:
                print(f"{'*' if profile.name == active else ' '} {profile.name}")
        return 0
    if args.action == "save":
        if not args.name:
            print("profile save needs a name", file=sys.stderr)
            return 2
        with _open(args) as session:
            settings = Applier(session).read_current()
        profile = profile_model.save_profile(args.name, settings)
        print(tr("profile.saved", name=profile.name), file=sys.stderr)
        return 0
    if args.action == "delete":
        if not args.name:
            print("profile delete needs a name", file=sys.stderr)
            return 2
        if profile_model.delete_profile(args.name):
            print(tr("profile.deleted", name=args.name), file=sys.stderr)
            return 0
        print(f"profile {args.name!r} not found", file=sys.stderr)
        return 1
    if args.action == "export":
        if not args.name:
            print("profile export needs a name", file=sys.stderr)
            return 2
        print(profile_model.export_profile(args.name))
        return 0
    if args.action == "import":
        if not args.name:
            print("profile import needs a file", file=sys.stderr)
            return 2
        print(tr("profile.saved", name=profile_model.import_profile(args.name).name))
        return 0
    return 2


def cmd_backup(args: argparse.Namespace) -> int:
    if args.action == "list":
        backups = backup_model.list_backups()
        if args.json:
            _print_json(
                [
                    {"kind": b.kind, "created": b.created, "path": str(b.path), "note": b.note}
                    for b in backups
                ]
            )
        else:
            for item in backups:
                print(f"{item.created}  {item.kind:12}  {item.path}")
        return 0
    if args.action == "now":
        with _open(args) as session:
            settings = Applier(session).read_current()
            item = backup_model.create_backup(session, settings, "manual", args.note or "")
            print(tr("backup.saved", path=item.path), file=sys.stderr)
        return 0
    if args.action == "restore":
        if not args.file:
            print("backup restore needs a file", file=sys.stderr)
            return 2
        item = backup_model.load_backup(args.file)
        with _open(args) as session:
            applier = Applier(session)
            current = applier.read_current()
            backup_model.create_backup(session, current, "pre-restore", f"before restoring {item.kind}")
            applied = applier.apply_all(item.settings, force_full=True, current=current)
            print(tr("backup.restored", kind=item.kind) + " " + ", ".join(applied), file=sys.stderr)
        return 0
    return 2


def cmd_reset(args: argparse.Namespace) -> int:
    if not args.yes:
        print("reset writes the mouse; pass --yes to confirm", file=sys.stderr)
        return 2
    with _open(args) as session:
        applier = Applier(session)
        current = applier.read_current()
        backup_model.create_backup(session, current, "pre-reset", f"before reset ({args.kind})")
        if args.kind == "initial":
            initial = backup_model.initial_backup()
            if initial is None:
                print("no initial snapshot; using documented factory values", file=sys.stderr)
                target = factory_defaults()
            else:
                target = initial.settings
        else:
            target = factory_defaults()
        applied = applier.apply_all(target, force_full=True, current=current)
        print(", ".join(applied), file=sys.stderr)
    return 0


def cmd_macro(args: argparse.Namespace) -> int:
    if args.action == "list":
        buttons, macros = load_state()
        if args.json:
            _print_json(macros.as_json())
        else:
            for slot, macro in macros.macros.items():
                print(f"{slot}: {macro.name}  {len(macro.events)} eventos  modo={macro.mode} loops={macro.loops}")
        return 0
    if args.action == "delete":
        buttons, macros = load_state()
        if args.slot is None or args.slot not in macros.macros:
            print("macro delete needs an existing --slot", file=sys.stderr)
            return 2
        del macros.macros[args.slot]
        for index, action in enumerate(buttons.actions):
            if isinstance(action, tuple) and action and action[0] == "macro" and action[1] == args.slot:
                buttons.actions[index] = "off"
        from ..model.state import save_state

        save_state(buttons, macros)
        with _open(args) as session:
            applier = Applier(session)
            current = applier.read_current()
            applier.apply_all(Settings(
                dpi=current.dpi,
                lighting=current.lighting,
                polling=current.polling,
                buttons=buttons,
                macros=macros,
            ), current=current)
        print(f"macro {args.slot} deleted", file=sys.stderr)
        return 0
    if args.action == "record":
        from ..services.macros.recorder import Recorder

        if args.slot is None:
            print("macro record needs --slot", file=sys.stderr)
            return 2
        buttons, macros = load_state()
        recorder = Recorder()
        recorder.start()
        print(tr("macro.recording"))
        import time

        try:
            time.sleep(args.seconds)
        except KeyboardInterrupt:
            pass
        events = recorder.stop()
        macro = macros_report.Macro(
            name=args.name or f"Macro {args.slot}",
            mode=args.mode,
            loops=args.loops,
            events=events,
        )
        macro.validate()
        macros.macros[args.slot] = macro
        buttons.set(args.button or "forward", ("macro", args.slot))
        from ..model.state import save_state

        save_state(buttons, macros)
        with _open(args) as session:
            applier = Applier(session)
            current = applier.read_current()
            applier.apply_all(Settings(
                dpi=current.dpi,
                lighting=current.lighting,
                polling=current.polling,
                buttons=buttons,
                macros=macros,
            ), current=current)
        print(tr("macro.saved", name=macro.name, button=args.button or "forward"), file=sys.stderr)
        return 0
    return 2


# ------------------------------------------------------------------ parser
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sharkx11ctl", description="Attack Shark X11 control tool")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--device", help="hidraw path (default: autodetect interface 2)")
    parser.add_argument("--wired", action="store_true", help="prefer the USB cable")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list", help="list detected devices")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("info", help="model, firmware, transport and battery")
    p.set_defaults(func=cmd_info)

    p = sub.add_parser("get", help="read the current settings")
    p.add_argument("key", nargs="?")
    p.set_defaults(func=cmd_get)

    p = sub.add_parser("set", help="change one setting and verify it")
    p.add_argument("key")
    p.add_argument("value")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_set)

    p = sub.add_parser("export", help="export the current settings to JSON")
    p.add_argument("file", nargs="?")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("import", help="apply a JSON export")
    p.add_argument("file")
    p.add_argument("--force-full", action="store_true")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("diagnose", help="read every report and show structured checks (no writes)")
    p.set_defaults(func=cmd_diagnose)

    p = sub.add_parser("raw", help="read or write a raw feature report")
    p.add_argument("--read", metavar="ID")
    p.add_argument("--write", metavar="HEX")
    p.set_defaults(func=cmd_raw)

    p = sub.add_parser("apply", help="apply a saved profile")
    p.add_argument("profile")
    p.add_argument("--force-full", action="store_true")
    p.set_defaults(func=cmd_apply)

    p = sub.add_parser("profile", help="list, save, delete, export or import profiles")
    p.add_argument("action", choices=["list", "save", "delete", "export", "import"])
    p.add_argument("name", nargs="?")
    p.set_defaults(func=cmd_profile)

    p = sub.add_parser("backup", help="list, create or restore backups")
    p.add_argument("action", choices=["list", "now", "restore"])
    p.add_argument("file", nargs="?")
    p.add_argument("--note")
    p.set_defaults(func=cmd_backup)

    p = sub.add_parser("restore", help="restore a backup file")
    p.add_argument("file")
    p.set_defaults(func=lambda args: cmd_restore_alias(args))

    p = sub.add_parser("reset", help="reset to the initial snapshot or factory values")
    p.add_argument("kind", choices=["initial", "factory"], nargs="?", default="factory")
    p.add_argument("--yes", action="store_true")
    p.set_defaults(func=cmd_reset)

    p = sub.add_parser("macro", help="record, list or delete onboard macros")
    p.add_argument("action", choices=["record", "list", "delete"])
    p.add_argument("--slot", type=int)
    p.add_argument("--name")
    p.add_argument("--seconds", type=float, default=10.0)
    p.add_argument("--mode", choices=list(macros_report.MODES), default="repeat")
    p.add_argument("--loops", type=int, default=1)
    p.add_argument("--button", choices=list(c.VISIBLE_BUTTONS), default="forward")
    p.set_defaults(func=cmd_macro)

    return parser


def cmd_restore_alias(args: argparse.Namespace) -> int:
    args.action = "restore"
    args.file = args.file
    return cmd_backup(args)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except DeviceAsleepError as exc:
        print(f"error: {tr('device.asleep')} ({exc})", file=sys.stderr)
        return 1
    except NoDeviceError:
        print(f"error: {tr('device.none')}", file=sys.stderr)
        return 1
    except WrongModelError:
        print(f"error: {tr('device.wrong_model')}", file=sys.stderr)
        return 1
    except SharkError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
