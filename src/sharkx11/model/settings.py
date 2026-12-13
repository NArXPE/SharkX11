"""Aggregate settings, JSON (de)serialisation and documented defaults."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..protocol import constants as c
from ..protocol.reports import buttons as buttons_report
from ..protocol.reports import dpi as dpi_report
from ..protocol.reports import lighting as lighting_report
from ..protocol.reports import macros as macros_report
from ..protocol.reports import polling as polling_report

SCHEMA = 1


@dataclass
class Settings:
    dpi: dpi_report.DpiSettings = field(default_factory=dpi_report.default)
    lighting: lighting_report.LightingSettings = field(default_factory=lighting_report.default)
    polling: polling_report.PollingSettings = field(default_factory=polling_report.default)
    buttons: buttons_report.ButtonMap = field(default_factory=buttons_report.default)
    macros: macros_report.MacroSettings = field(default_factory=macros_report.default)
    model: int | None = None
    firmware: str | None = None
    shell: bool = False

    def validate(self) -> None:
        self.dpi.validate()
        self.lighting.validate()
        self.polling.validate()
        self.buttons.validate()
        self.macros.validate()

    def to_json(self) -> dict:
        return {
            "schema": SCHEMA,
            "model": self.model,
            "firmware": self.firmware,
            "dpi": {
                "stages": [
                    {"dpi": stage.dpi, "enabled": stage.enabled, "color": list(stage.color)}
                    for stage in self.dpi.stages
                ],
                "active": self.dpi.active,
                "angle_snap": self.dpi.angle_snap,
                "ripple": self.dpi.ripple,
            },
            "lighting": {
                "mode": self.lighting.mode,
                "brightness": self.lighting.brightness,
                "speed": self.lighting.speed,
                "color": list(self.lighting.color),
                "sleep": self.lighting.sleep,
                "deep_sleep": self.lighting.deep_sleep,
                "debounce": self.lighting.debounce,
            },
            "polling": self.polling.rate,
            "buttons": self.buttons.as_json(),
            "macros": self.macros.as_json(),
            "shell": self.shell,
        }

    @classmethod
    def from_json(cls, data: dict) -> Settings:
        dpi_data = data.get("dpi", {})
        stages = dpi_data.get("stages") or []
        dpi = dpi_report.DpiSettings(
            stages=[
                dpi_report.DpiStage(
                    dpi=int(stage["dpi"]),
                    enabled=bool(stage.get("enabled", True)),
                    color=tuple(stage.get("color", (255, 255, 255))),
                    read_code=None,
                )
                for stage in stages
            ]
            or dpi_report.default().stages,
            active=int(dpi_data.get("active", 2)),
            angle_snap=bool(dpi_data.get("angle_snap", False)),
            ripple=bool(dpi_data.get("ripple", True)),
        )
        light_data = data.get("lighting", {})
        lighting = lighting_report.LightingSettings(
            mode=light_data.get("mode", "off"),
            brightness=int(light_data.get("brightness", 8)),
            speed=int(light_data.get("speed", 6)),
            color=tuple(light_data.get("color", (0, 255, 0))),
            sleep=int(light_data.get("sleep", 1)),
            deep_sleep=int(light_data.get("deep_sleep", 10)),
            debounce=int(light_data.get("debounce", 4)),
        )
        polling = polling_report.PollingSettings(rate=int(data.get("polling", 1000)))
        button_actions = data.get("buttons") or buttons_report.DEFAULT_MAP
        buttons = buttons_report.ButtonMap(actions=[tuple(a) if isinstance(a, list) else a for a in button_actions])
        macros = macros_report.MacroSettings.from_json(data.get("macros"))
        settings = cls(
            dpi=dpi,
            lighting=lighting,
            polling=polling,
            buttons=buttons,
            macros=macros,
            model=data.get("model"),
            firmware=data.get("firmware"),
            shell=bool(data.get("shell", False)),
        )
        settings.validate()
        return settings


def factory_defaults() -> Settings:
    """The documented factory values (docs/PROTOCOL.md), not read from the mouse."""
    return Settings()


def settings_from_frames(
    frames: dict[int, bytes],
    buttons: buttons_report.ButtonMap | None = None,
    macros: macros_report.MacroSettings | None = None,
    model: int | None = None,
    firmware: str | None = None,
) -> Settings:
    settings = Settings(
        dpi=dpi_report.parse(frames[c.DPI]),
        lighting=lighting_report.parse(frames[c.LIGHT]),
        polling=polling_report.parse(frames[c.POLLING]),
        buttons=buttons or buttons_report.default(),
        macros=macros or macros_report.default(),
        model=model,
        firmware=firmware,
    )
    return settings


def get_path(data, path: str, fallback=None):
    """Read ``a.b.0.c`` from nested dicts/lists."""
    node = data
    for part in str(path).split("."):
        if isinstance(node, list):
            if not part.isdigit() or int(part) >= len(node):
                return fallback
            node = node[int(part)]
        elif isinstance(node, dict):
            if part not in node:
                return fallback
            node = node[part]
        else:
            return fallback
    return fallback if node is None else node


def set_path(data, path: str, value) -> None:
    """Assign ``a.b.0.c`` in nested dicts/lists, creating containers as needed."""
    parts = str(path).split(".")

    def assign(node, remaining):
        key = remaining[0]
        want_list = len(remaining) > 1 and remaining[1].isdigit()
        if isinstance(node, list):
            index = int(key)
            while len(node) <= index:
                node.append(None)
            if len(remaining) == 1:
                node[index] = value
                return
            if not isinstance(node[index], (dict, list)):
                node[index] = [] if want_list else {}
            assign(node[index], remaining[1:])
            return
        if len(remaining) == 1:
            node[key] = value
            return
        if key not in node or not isinstance(node[key], (dict, list)):
            node[key] = [] if want_list else {}
        assign(node[key], remaining[1:])

    assign(data, parts)
