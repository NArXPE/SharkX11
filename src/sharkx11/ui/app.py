"""SharkX11 GUI entry point: QQmlApplicationEngine, device worker, tray and autostart."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from PySide6.QtCore import (
    Property,
    QObject,
    QSettings,
    QThread,
    QTimer,
    QUrl,
    Signal,
    Slot,
)
from PySide6.QtGui import QAction, QColor, QIcon, QPalette
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from .. import APP_ID, APP_NAME, __version__
from ..device import discovery
from ..device.errors import (
    DeviceAsleepError,
    NoDeviceError,
    PermissionDeniedError,
    SharkError,
    WrongModelError,
)
from ..device.session import Session
from ..model import backup as backup_model
from ..model import profiles as profile_model
from ..model.settings import Settings, factory_defaults, set_path
from ..protocol import constants as c
from ..services.apply import Applier
from ..services.battery import BatteryMonitor
from ..services.i18n import tr
from ..services.macros.recorder import Recorder, RecorderError


def _json(data: object) -> str:
    return json.dumps(data, ensure_ascii=False)


def _settings_map(settings: Settings) -> dict:
    return settings.to_json()


class Worker(QObject):
    result = Signal(str, str)
    status = Signal(str, str)
    busy = Signal(bool)
    failed = Signal(str)
    deviceUnavailable = Signal()
    deviceAsleep = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.session: Session | None = None
        self.applier: Applier | None = None
        self.current: Settings | None = None

    # ------------------------------------------------------------------ session
    def _ensure_session(self) -> Session:
        if self.session is not None:
            return self.session
        self.session = Session()
        self.session.add_listener(self._on_device_event)
        self.battery_monitor = BatteryMonitor(
            self.session,
            on_warning=lambda threshold, _charging, percent: self.result.emit(
                "battery_warning", _json([threshold, percent])
            ),
        )
        self.applier = Applier(self.session)
        return self.session

    def _on_device_event(self, event) -> None:
        self.result.emit("device_event", "{}")
        if event.is_battery:
            self.result.emit("battery", _json([event.charging, event.battery_percent]))
        elif event.kind == c.EV_DPI:
            self.result.emit("dpi_stage", _json(event.value))

    def _drop_session(self) -> None:
        if self.session is not None:
            self.session.close()
        self.session = None
        self.applier = None

    def _read(self) -> Settings:
        session = self._ensure_session()
        if not session.awake():
            raise DeviceAsleepError(tr("device.asleep"))
        assert self.applier is not None
        self.current = self.applier.read_current()
        return self.current

    def _emit_all(self) -> None:
        session = self.session
        if session is None or self.current is None:
            return
        battery = session.battery
        info = {
            "model": session.model,
            "model_name": c.MODELS.get(session.model or 0, "?"),
            "version": session.version.text if session.version else self.current.firmware,
            "transport": session.transport_name,
            "path": session.info.path,
            "battery": list(battery) if battery else None,
        }
        self.result.emit("settings", _json(_settings_map(self.current)))
        self.result.emit("info", _json(info))

    # ------------------------------------------------------------------ commands
    @Slot(str, str)
    def run(self, command: str, payload: str) -> None:
        self.busy.emit(True)
        try:
            self._dispatch(command, payload)
        except NoDeviceError:
            self._drop_session()
            self.deviceUnavailable.emit()
            self.failed.emit(tr("device.none"))
        except DeviceAsleepError:
            self.deviceAsleep.emit()
            self.failed.emit(tr("device.asleep"))
        except PermissionDeniedError:
            self.deviceUnavailable.emit()
            self.failed.emit(tr("device.permission"))
        except WrongModelError:
            self.failed.emit(tr("device.wrong_model"))
        except (SharkError, ValueError, OSError) as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # never let a worker exception kill the thread silently
            self.failed.emit(f"{type(exc).__name__}: {exc}")
        finally:
            self.busy.emit(False)

    def _dispatch(self, command: str, payload: str) -> None:
        data = json.loads(payload) if payload else {}
        if command == "refresh":
            session = self._ensure_session()
            session.identify()
            self._read()
            self._emit_all()
            self.result.emit("profiles", _json(self._profiles()))
            self.result.emit("backups", _json(self._backups()))
            self.status.emit(tr("status.connected"), "success")
        elif command == "apply_section":
            settings = Settings.from_json(data["settings"])
            assert self.applier is not None
            current = self.applier.read_current()
            changed = self.applier.apply_section(data["section"], settings, current=current)
            self.current = self.applier.read_current()
            self._emit_all()
            self.status.emit(tr("apply.done") if changed else tr("apply.nothing"), "success")
        elif command == "apply_all" or command == "apply_macro":
            settings = Settings.from_json(data["settings"])
            assert self.applier is not None
            current = self.applier.read_current()
            applied = self.applier.apply_all(settings, force_full=bool(data.get("force")), current=current)
            self.current = self.applier.read_current()
            self._emit_all()
            self.status.emit(
                tr("apply.done") if applied else tr("apply.nothing"), "success"
            )
        elif command == "save_profile":
            settings = Settings.from_json(data["settings"])
            profile_model.save_profile(data["name"], settings)
            self.result.emit("profiles", _json(self._profiles()))
            self.status.emit(tr("profile.saved", name=data["name"]), "success")
        elif command == "apply_profile":
            profile = profile_model.load_profile(data["name"])
            assert self.applier is not None
            current = self.applier.read_current()
            applied = self.applier.apply_all(profile.settings, force_full=bool(data.get("force")), current=current)
            profile_model.set_active_profile(profile.name)
            self.current = self.applier.read_current()
            self._emit_all()
            self.status.emit(
                tr("profile.applied", name=profile.name, sections=", ".join(applied) or "—"),
                "success",
            )
        elif command == "delete_profile":
            profile_model.delete_profile(data["name"])
            self.result.emit("profiles", _json(self._profiles()))
            self.status.emit(tr("profile.deleted", name=data["name"]), "success")
        elif command == "export_profile":
            path = profile_model.export_profile(data["name"])
            self.status.emit(tr("backup.saved", path=str(path)), "success")
        elif command == "import_profile":
            profile = profile_model.import_profile(data["path"])
            self.result.emit("profiles", _json(self._profiles()))
            self.status.emit(tr("profile.saved", name=profile.name), "success")
        elif command == "create_backup":
            assert self.session is not None and self.applier is not None
            settings = self.applier.read_current()
            item = backup_model.create_backup(self.session, settings, "manual", data.get("note", ""))
            self.result.emit("backups", _json(self._backups()))
            self.status.emit(tr("backup.saved", path=str(item.path)), "success")
        elif command == "restore_backup":
            item = backup_model.load_backup(data["path"])
            assert self.applier is not None and self.session is not None
            current = self.applier.read_current()
            backup_model.create_backup(self.session, current, "pre-restore", f"before {item.kind}")
            applied = self.applier.apply_all(item.settings, force_full=True, current=current)
            self.current = self.applier.read_current()
            self._emit_all()
            self.status.emit(tr("backup.restored", kind=item.kind) + " " + ", ".join(applied), "success")
        elif command == "delete_backup":
            Path(data["path"]).unlink(missing_ok=True)
            self.result.emit("backups", _json(self._backups()))
        elif command == "reset":
            assert self.applier is not None and self.session is not None
            current = self.applier.read_current()
            backup_model.create_backup(self.session, current, "pre-reset", f"reset {data['kind']}")
            if data["kind"] == "initial" and (initial := backup_model.initial_backup()) is not None:
                target = initial.settings
            else:
                target = factory_defaults()
            applied = self.applier.apply_all(target, force_full=True, current=current)
            self.current = self.applier.read_current()
            self._emit_all()
            self.status.emit(tr("apply.done") + " " + ", ".join(applied), "success")
        elif command == "diagnostics":
            session = self._ensure_session()
            frames = session.raw_read_all()
            from ..protocol.reports import dpi as dpi_report
            from ..protocol.reports import lighting as lighting_report
            from ..protocol.reports import polling as polling_report

            checks: dict[str, object] = {}
            try:
                dpi = dpi_report.parse(frames[c.DPI])
                checks["dpi"] = {
                    "ok": True,
                    "values": [stage.dpi for stage in dpi.stages],
                    "active": dpi.active,
                    "angle_snap": dpi.angle_snap,
                    "ripple": dpi.ripple,
                }
            except Exception as exc:
                checks["dpi"] = {"ok": False, "error": str(exc)}
            try:
                lighting = lighting_report.parse(frames[c.LIGHT])
                checks["lighting"] = {"ok": True, **{k: v for k, v in lighting.__dict__.items() if k != "raw"}}
            except Exception as exc:
                checks["lighting"] = {"ok": False, "error": str(exc)}
            try:
                checks["polling"] = {"ok": True, "rate": polling_report.parse(frames[c.POLLING]).rate}
            except Exception as exc:
                checks["polling"] = {"ok": False, "error": str(exc)}
            self.result.emit(
                "diagnostics",
                _json(
                    {
                        "frames": {f"{key:#04x}": value.hex(" ") for key, value in frames.items()},
                        "checks": checks,
                        "model": session.model,
                        "version": session.version.text if session.version else None,
                        "transport": session.transport_name,
                    }
                ),
            )
            self.status.emit(tr("status.diagnostics"), "success")
        elif command == "list":
            self._probe_devices()
        else:
            raise ValueError(f"unknown command {command}")

    def _probe_devices(self) -> None:
        nodes = [node.__dict__ for node in discovery.find_devices()]
        self.result.emit("devices", _json(nodes))

    def _profiles(self) -> list[dict]:
        active = profile_model.active_profile_name()
        return [
            {"name": profile.name, "active": profile.name == active, "path": str(profile.path or "")}
            for profile in profile_model.list_profiles()
        ]

    def _backups(self) -> list[dict]:
        return [
            {"kind": item.kind, "created": item.created, "path": str(item.path or ""), "note": item.note}
            for item in backup_model.list_backups()
        ]

    @Slot(str, str)
    def apply_macro(self, settings_json: str, macro_json: str) -> None:
        # kept for API compatibility; work runs through the worker command "apply_macro"
        self._call("apply_macro", {"settings": json.loads(settings_json), "macro": json.loads(macro_json)})


class Backend(QObject):
    settingsChanged = Signal()
    infoChanged = Signal()
    profilesChanged = Signal()
    backupsChanged = Signal()
    diagnosticsChanged = Signal()
    statusChanged = Signal()
    busyChanged = Signal()
    batteryChanged = Signal()
    deviceChanged = Signal()
    macroChanged = Signal()
    languageChanged = Signal()
    autostartChanged = Signal()
    batteryWarning = Signal(int, int)
    draftChanged = Signal()
    dirtyChanged = Signal()
    pageRequested = Signal(int)
    task = Signal(str, str)
    toast = Signal(str, str)

    def __init__(self, engine: QQmlApplicationEngine) -> None:
        super().__init__()
        self.engine = engine
        self.settings_data: dict = factory_defaults().to_json()
        self.info_data: dict = {}
        self.profiles_data: list = []
        self.backups_data: list = []
        self.diagnostics_data: dict = {}
        self._status = tr("status.ready")
        self._status_kind = "neutral"
        self._busy = False
        self._connected = False
        self._asleep = False
        self._battery = -1
        self._charging = False
        self._language = self._initial_language()
        self._autostart = self.autostart_file().exists()
        self._draft: dict = factory_defaults().to_json()
        self._dirty = False
        self.recorder = Recorder()
        self.recorded = 0
        self._recording = False
        self.session_ref: Session | None = None
        self._battery_monitor: BatteryMonitor | None = None
        self._last_action: tuple[str, dict] | None = None
        self._action_attempts = 0

        self.worker = Worker()
        self.thread = QThread(self)
        self.worker.moveToThread(self.thread)
        self.thread.start()
        self.task.connect(self.worker.run)
        self.worker.result.connect(self._on_result)
        self.worker.status.connect(self._on_status)
        self.worker.busy.connect(self.set_busy)
        self.worker.failed.connect(self._on_failed)
        self.worker.deviceUnavailable.connect(self._on_unavailable)
        self.worker.deviceAsleep.connect(self._on_asleep)

        self._retry = QTimer(self)
        self._retry.setInterval(6000)
        self._retry.timeout.connect(self.refresh)
        self._retry.start()
        self._action_retry = QTimer(self)
        self._action_retry.setInterval(1500)
        self._action_retry.timeout.connect(self._retry_pending_action)
        QTimer.singleShot(200, self.refresh)

    # ------------------------------------------------------------------ properties
    def _get_settings(self) -> dict:
        return self.settings_data

    settings = Property(dict, lambda self: self.settings_data, notify=settingsChanged)

    def _get_info(self) -> dict:
        return self.info_data

    info = Property(dict, lambda self: self.info_data, notify=infoChanged)

    def _get_profiles(self) -> list:
        return self.profiles_data

    profiles = Property(list, lambda self: self.profiles_data, notify=profilesChanged)

    def _get_backups(self) -> list:
        return self.backups_data

    backups = Property(list, lambda self: self.backups_data, notify=backupsChanged)

    def _get_diagnostics(self) -> dict:
        return self.diagnostics_data

    diagnostics = Property(dict, lambda self: self.diagnostics_data, notify=diagnosticsChanged)

    def _get_status(self) -> str:
        return self._status

    status = Property(str, lambda self: self._status, notify=statusChanged)

    def _get_status_kind(self) -> str:
        return self._status_kind

    statusKind = Property(str, lambda self: self._status_kind, notify=statusChanged)

    def _get_busy(self) -> bool:
        return self._busy

    busy = Property(bool, lambda self: self._busy, notify=busyChanged)

    def _get_connected(self) -> bool:
        return self._connected

    connected = Property(bool, lambda self: self._connected, notify=deviceChanged)
    asleep = Property(bool, lambda self: self._asleep, notify=deviceChanged)
    ready = Property(bool, lambda self: self._connected and not self._asleep, notify=deviceChanged)

    def _get_battery(self) -> int:
        return self._battery

    battery = Property(int, lambda self: self._battery, notify=batteryChanged)

    def _get_charging(self) -> bool:
        return self._charging

    charging = Property(bool, lambda self: self._charging, notify=batteryChanged)

    def _get_language(self) -> str:
        return self._language

    language = Property(str, lambda self: self._language, notify=languageChanged)

    def _get_autostart(self) -> bool:
        return self._autostart

    autostart = Property(bool, lambda self: self._autostart, notify=autostartChanged)

    def _get_recording(self) -> bool:
        return self._recording

    recording = Property(bool, lambda self: self._recording, notify=macroChanged)

    def _get_recorded(self) -> int:
        return self.recorded

    recordedEvents = Property(int, lambda self: self.recorded, notify=macroChanged)

    version = Property(str, lambda self: __version__, constant=True)
    draft = Property(dict, lambda self: self._draft, notify=draftChanged)
    dirty = Property(bool, lambda self: self._dirty, notify=dirtyChanged)

    @Slot(str, result=QUrl)
    def asset(self, name: str) -> QUrl:
        return QUrl.fromLocalFile(str(Path(__file__).parent.parent / "resources" / "icons" / name))

    # ------------------------------------------------------------------ worker plumbing
    RETRYABLE = {"apply_section", "apply_all", "apply_macro", "reset", "restore_backup", "save_profile"}

    def _call(self, command: str, data: dict | None = None) -> None:
        if command in self.RETRYABLE:
            self._last_action = (str(command), dict(data or {}))
            self._action_attempts = 0
        self.task.emit(str(command), _json(data or {}))

    @Slot(str, str)
    def _on_result(self, kind: str, payload: str) -> None:
        data = json.loads(payload)
        if kind == "settings":
            self.settings_data = data
            self.settingsChanged.emit()
            if not self._dirty:
                self._draft = json.loads(payload)
                self.draftChanged.emit()
        elif kind == "info":
            self.info_data = data
            battery = data.get("battery")
            if battery:
                self._charging, self._battery = bool(battery[0]), int(battery[1])
                self.batteryChanged.emit()
            elif self._battery != -1 or self._charging:
                self._battery = -1
                self._charging = False
                self.batteryChanged.emit()
            changed = not self._connected or self._asleep
            self._connected = True
            self._asleep = False
            if changed:
                self.deviceChanged.emit()
            self.infoChanged.emit()
        elif kind == "profiles":
            self.profiles_data = data
            self.profilesChanged.emit()
        elif kind == "backups":
            self.backups_data = data
            self.backupsChanged.emit()
        elif kind == "diagnostics":
            self.diagnostics_data = data
            self.diagnosticsChanged.emit()
        elif kind == "devices":
            self._retry.stop()
        elif kind == "battery":
            charging, percent = bool(data[0]), int(data[1])
            self._charging, self._battery = charging, percent
            self.batteryChanged.emit()
        elif kind == "battery_warning":
            self.batteryWarning.emit(int(data[0]), int(data[1]))
        elif kind == "device_event":
            if self._busy:
                return
            if self._last_action is not None and self._asleep:
                QTimer.singleShot(150, self._retry_pending_action)
            elif self._asleep or not self._connected:
                QTimer.singleShot(150, self.refresh)

    @Slot(str, str)
    def _on_status(self, message: str, kind: str) -> None:
        if kind == "success":
            self._action_retry.stop()
            self._last_action = None
            self._action_attempts = 0
        self._status = message
        self._status_kind = kind
        self.statusChanged.emit()
        self._retry.stop()
        if kind == "success" and self._dirty:
            self._dirty = False
            self.dirtyChanged.emit()
            self._draft = json.loads(_json(self.settings_data))
            self.draftChanged.emit()

    @Slot(str)
    def _on_failed(self, message: str) -> None:
        self._status = message
        self._status_kind = "error"
        if message == tr("device.asleep") and self._last_action is not None:
            self._status = tr("device.asleep_retry")
            self._status_kind = "warning"
            self._action_retry.start()
        elif message != tr("device.asleep"):
            self._action_retry.stop()
            self._last_action = None
            self._action_attempts = 0
        self.statusChanged.emit()
        if not self._connected:
            self._retry.start()

    @Slot()
    def _on_unavailable(self) -> None:
        changed = self._connected or self._asleep
        self._connected = False
        self._asleep = False
        if self.info_data:
            self.info_data = {}
            self.infoChanged.emit()
        if self.diagnostics_data:
            self.diagnostics_data = {}
            self.diagnosticsChanged.emit()
        if self._battery != -1 or self._charging:
            self._battery = -1
            self._charging = False
            self.batteryChanged.emit()
        # El pie no puede seguir diciendo "ratón dormido" cuando ya no hay dispositivo.
        self._status = tr("device.none")
        self._status_kind = "neutral"
        self.statusChanged.emit()
        if changed:
            self.deviceChanged.emit()

    @Slot()
    def _on_asleep(self) -> None:
        self._asleep = True
        self.deviceChanged.emit()

    def _retry_pending_action(self) -> None:
        if self._last_action is None:
            self._action_retry.stop()
            return
        if self._busy:
            return
        if self._action_attempts >= 20:
            self._action_retry.stop()
            self._status = tr("device.asleep")
            self._status_kind = "error"
            self.statusChanged.emit()
            return
        command, data = self._last_action
        self._action_attempts += 1
        self._status = tr("device.retrying")
        self._status_kind = "warning"
        self.statusChanged.emit()
        self._action_retry.stop()
        self.task.emit(command, _json(data))

    @Slot(bool)
    def set_busy(self, value: bool) -> None:
        if self._busy != value:
            self._busy = value
            self.busyChanged.emit()

    # ------------------------------------------------------------------ public slots
    @Slot()
    def refresh(self) -> None:
        if self._busy:
            return
        self._call("refresh")

    @Slot(str, str)
    def applySection(self, section: str, settings_json: str) -> None:
        self._call("apply_section", {"section": section, "settings": json.loads(settings_json)})

    @Slot(str)
    def applySectionNow(self, section: str) -> None:
        self._call("apply_section", {"section": section, "settings": self._draft})

    @Slot(bool)
    def applyAllNow(self, force: bool) -> None:
        self._call("apply_all", {"settings": self._draft, "force": force})

    @Slot(str, "QVariant")
    def edit(self, path: str, value) -> None:
        draft = json.loads(_json(self._draft))
        set_path(draft, path, value)
        self._draft = draft
        self._dirty = True
        self.draftChanged.emit()
        self.dirtyChanged.emit()

    @Slot()
    def discard(self) -> None:
        self._draft = json.loads(_json(self.settings_data))
        self._dirty = False
        self.draftChanged.emit()
        self.dirtyChanged.emit()

    @Slot(int)
    def gotoPage(self, index: int) -> None:
        self.pageRequested.emit(index)

    @Slot(str, bool)
    def applyAll(self, settings_json: str, force: bool) -> None:
        self._call("apply_all", {"settings": json.loads(settings_json), "force": force})

    @Slot(str, "QVariant")
    def saveProfile(self, name: str, settings) -> None:
        data = json.loads(settings) if isinstance(settings, str) else dict(settings)
        self._call("save_profile", {"name": name, "settings": data})

    @Slot(str)
    def applyProfile(self, name: str) -> None:
        self._call("apply_profile", {"name": name})

    @Slot(str)
    def deleteProfile(self, name: str) -> None:
        self._call("delete_profile", {"name": name})

    @Slot(str)
    def exportProfile(self, name: str) -> None:
        self._call("export_profile", {"name": name})

    @Slot(str)
    def importProfile(self, path: str) -> None:
        if path.startswith("file://"):
            path = QUrl(path).toLocalFile()
        self._call("import_profile", {"path": path})

    @Slot()
    def createBackup(self) -> None:
        self._call("create_backup", {"note": ""})

    @Slot(str)
    def restoreBackup(self, path: str) -> None:
        self._call("restore_backup", {"path": path})

    @Slot(str)
    def deleteBackup(self, path: str) -> None:
        self._call("delete_backup", {"path": path})

    @Slot(str)
    def reset(self, kind: str) -> None:
        self._call("reset", {"kind": kind})

    @Slot()
    def runDiagnostics(self) -> None:
        self._call("diagnostics")

    @Slot(str)
    def saveMacro(self, name: str, mode: str, loops: int, slot: int, button: str) -> None:
        try:
            macro = self.recorder.to_macro(name, mode, loops)
        except (RecorderError, ValueError) as exc:
            self._on_failed(str(exc))
            return
        settings_json = json.loads(_json(self._draft))
        macros = settings_json.setdefault("macros", {})
        macros[str(slot)] = macro.as_json()
        buttons = settings_json.setdefault("buttons", list(self.settings_data.get("buttons", [])))
        index = c.VISIBLE_BUTTONS.get(button)
        if index is not None:
            buttons[index] = ["macro", slot]
        self._call("apply_macro", {"settings": settings_json, "macro": macro.as_json()})

    @Slot(int)
    def deleteMacro(self, slot: int) -> None:
        settings_json = json.loads(_json(self._draft))
        macros = settings_json.setdefault("macros", {})
        macros.pop(str(slot), None)
        buttons = settings_json.setdefault("buttons", list(self.settings_data.get("buttons", [])))
        for index, action in enumerate(buttons):
            if isinstance(action, list) and action and action[0] == "macro" and action[1] == slot:
                buttons[index] = "off"
        self._call("apply_all", {"settings": settings_json, "force": False})

    @Slot()
    def recordStart(self) -> None:
        try:
            self.recorded = 0
            self._recording = True
            self.recorder = Recorder(on_event=self._recorded_event)
            self.recorder.start()
            self.macroChanged.emit()
            self._status = tr("macro.recording")
            self._status_kind = "info"
            self.statusChanged.emit()
        except (RecorderError, OSError) as exc:
            self._recording = False
            self._on_failed(str(exc))

    def _recorded_event(self, _event: object) -> None:
        self.recorded += 1
        self.macroChanged.emit()

    @Slot()
    def recordStop(self) -> None:
        self.recorder.stop()
        self._recording = False
        self.recorded = len(self.recorder.events)
        self.macroChanged.emit()
        self._status = tr("macro.recorded", count=self.recorded)
        self._status_kind = "success"
        self.statusChanged.emit()

    @Slot()
    def quit(self) -> None:
        self.recorder.stop()
        QApplication.quit()

    # ------------------------------------------------------------------ language
    @staticmethod
    def _initial_language() -> str:
        settings = QSettings("SharkX11", "SharkX11")
        stored = settings.value("language", "")
        if stored in ("es", "en"):
            return str(stored)
        lang = (os.environ.get("LANGUAGE") or os.environ.get("LANG") or "es").lower()
        return "en" if lang.startswith("en") else "es"

    @Slot(str)
    def setLanguage(self, code: str) -> None:
        if code not in ("es", "en"):
            return
        self._language = code
        QSettings("SharkX11", "SharkX11").setValue("language", code)
        install_translator(self.engine, code)
        self.engine.retranslate()
        self.languageChanged.emit()

    # ------------------------------------------------------------------ autostart
    @staticmethod
    def autostart_file() -> Path:
        if os.environ.get("FLATPAK_ID"):
            # the host autostart directory is mounted by --filesystem=xdg-config/autostart
            return Path.home() / ".config" / "autostart" / f"{APP_ID}.desktop"
        root = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
        return Path(root) / "autostart" / f"{APP_ID}.desktop"

    @Slot(bool)
    def setAutostart(self, enabled: bool) -> None:
        path = self.autostart_file()
        if enabled:
            path.parent.mkdir(parents=True, exist_ok=True)
            if os.environ.get("FLATPAK_ID"):
                exec_line = f"flatpak run --command=sharkx11 {APP_ID} --minimized"
            else:
                exec_line = "sharkx11 --minimized"
            path.write_text(
                "[Desktop Entry]\n"
                "Type=Application\n"
                f"Name={APP_NAME}\n"
                f"Comment={tr('app.name')} — Attack Shark X11\n"
                f"Exec={exec_line}\n"
                "Icon=io.github.carlos.SharkX11\n"
                "Terminal=false\n"
                "X-GNOME-Autostart-enabled=true\n",
                encoding="utf-8",
            )
        else:
            path.unlink(missing_ok=True)
        self._autostart = enabled
        self.autostartChanged.emit()


def install_translator(engine: QQmlApplicationEngine, language: str) -> None:
    from PySide6.QtCore import QTranslator

    app = QApplication.instance()
    for translator in getattr(app, "_shark_translators", []):
        app.removeTranslator(translator)  # type: ignore[attr-defined]
    app._shark_translators = []  # type: ignore[attr-defined]
    if language == "es":
        return  # Spanish is the source language
    translator = QTranslator(app)
    path = Path(__file__).parent.parent / "resources" / "translations" / f"{language}.qm"
    if translator.load(str(path)):
        app.installTranslator(translator)
        app._shark_translators.append(translator)  # type: ignore[attr-defined]


class Tray(QObject):
    def __init__(self, app: QApplication, backend: Backend, window) -> None:
        super().__init__()
        self.backend = backend
        self.window = window
        icon = QIcon(str(Path(__file__).parent.parent / "resources" / "icons" / "app.svg"))
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip(APP_NAME)
        menu = self.tray.contextMenu()
        from PySide6.QtWidgets import QMenu

        menu = QMenu()
        self.battery_action = QAction(tr("tray.battery", percent="—"), menu)
        self.battery_action.setEnabled(False)
        self.profile_action = QAction(tr("tray.profile", name="—"), menu)
        self.profile_action.setEnabled(False)
        menu.addAction(self.battery_action)
        menu.addAction(self.profile_action)
        menu.addSeparator()
        self.open_action = QAction(tr("tray.open"), menu)
        self.open_action.triggered.connect(self.show)
        self.quit_action = QAction(tr("tray.quit"), menu)
        self.quit_action.triggered.connect(backend.quit)
        menu.addAction(self.open_action)
        menu.addAction(self.quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._activated)
        self.tray.show()
        backend.batteryChanged.connect(self._update)
        backend.infoChanged.connect(self._update)
        backend.profilesChanged.connect(self._update)
        backend.languageChanged.connect(self._update)
        self._update()

    def _activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show()

    def show(self) -> None:
        self.window.show()
        self.window.raise_()
        self.window.requestActivate()

    def _update(self) -> None:
        self.open_action.setText(tr("tray.open"))
        self.quit_action.setText(tr("tray.quit"))
        if self.backend.battery >= 0:
            suffix = " ⚡" if self.backend.charging else ""
            self.battery_action.setText(tr("tray.battery", percent=f"{self.backend.battery}{suffix}"))
        active = profile_model.active_profile_name() or "—"
        self.profile_action.setText(tr("tray.profile", name=active))

    def notify(self, title: str, message: str) -> None:
        self.tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 8000)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    minimized = "--minimized" in argv
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName("SharkX11")
    app.setDesktopFileName(APP_ID)
    app.setWindowIcon(QIcon(str(Path(__file__).parent.parent / "resources" / "icons" / "app.svg")))
    palette = app.palette()
    for role, color in (
        (QPalette.ColorRole.Window, "#14181e"),
        (QPalette.ColorRole.WindowText, "#eef1f6"),
        (QPalette.ColorRole.Base, "#1a1f26"),
        (QPalette.ColorRole.AlternateBase, "#20262f"),
        (QPalette.ColorRole.Text, "#eef1f6"),
        (QPalette.ColorRole.Button, "#1a1f26"),
        (QPalette.ColorRole.ButtonText, "#eef1f6"),
        (QPalette.ColorRole.Highlight, "#e2211c"),
        (QPalette.ColorRole.HighlightedText, "#ffffff"),
        (QPalette.ColorRole.PlaceholderText, "#8b95a3"),
        (QPalette.ColorRole.ToolTipBase, "#1a1f26"),
        (QPalette.ColorRole.ToolTipText, "#eef1f6"),
    ):
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    from PySide6.QtQuickControls2 import QQuickStyle

    QQuickStyle.setStyle("Material")

    engine = QQmlApplicationEngine()
    backend = Backend(engine)
    install_translator(engine, backend.language)
    engine.rootContext().setContextProperty("backend", backend)
    qml = Path(__file__).parent / "qml" / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    if not engine.rootObjects():
        print("SharkX11: failed to load QML", file=sys.stderr)
        backend.thread.quit()
        backend.thread.wait(2000)
        return 1
    window = engine.rootObjects()[0]
    tray = Tray(app, backend, window)
    engine.rootContext().setContextProperty("tray", tray)
    backend.batteryWarning.connect(lambda threshold, percent: tray.notify(
        APP_NAME,
        tr("battery.critical" if threshold <= 10 else "battery.low", percent=percent),
    ))
    if minimized:
        window.hide()
    else:
        window.show()

    if "--screenshot-dir" in argv:
        target = Path(argv[argv.index("--screenshot-dir") + 1])
        target.mkdir(parents=True, exist_ok=True)
        sources = [
            ("summary", "pages/SummaryPage.qml"),
            ("dpi", "pages/DpiPage.qml"),
            ("lighting", "pages/LightingPage.qml"),
            ("polling", "pages/PollingPage.qml"),
            ("buttons", "pages/ButtonsPage.qml"),
            ("macros", "pages/MacrosPage.qml"),
            ("power", "pages/PowerPage.qml"),
            ("profiles", "pages/ProfilesPage.qml"),
            ("settings", "pages/SettingsPage.qml"),
        ]

        def shot(index: int = 0) -> None:
            if index >= len(sources):
                app.quit()
                return
            name, source = sources[index]
            window.setProperty("pageSource", source)
            def grab() -> None:
                image = window.grabWindow()
                image.save(str(target / f"{index:02d}-{name}.png"))
                QTimer.singleShot(120, lambda: shot(index + 1))
            QTimer.singleShot(450, grab)

        QTimer.singleShot(500, shot)

    if "--qml-smoke" in argv:
        sources = [
            "pages/SummaryPage.qml",
            "pages/DpiPage.qml",
            "pages/LightingPage.qml",
            "pages/PollingPage.qml",
            "pages/ButtonsPage.qml",
            "pages/MacrosPage.qml",
            "pages/PowerPage.qml",
            "pages/ProfilesPage.qml",
            "pages/SettingsPage.qml",
        ]

        def cycle(index: int = 0) -> None:
            if index >= len(sources):
                app.quit()
                return
            window.setProperty("pageSource", sources[index])
            QTimer.singleShot(180, lambda: cycle(index + 1))

        QTimer.singleShot(300, cycle)

    backend._tray = tray  # keep a reference
    app._tray = tray  # type: ignore[attr-defined]

    def cleanup() -> None:
        try:
            if backend.worker.session is not None:
                backend.worker.session.close()
        except Exception:
            pass
        backend.thread.quit()
        backend.thread.wait(2000)

    app.aboutToQuit.connect(cleanup)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
