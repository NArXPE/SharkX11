"""CLI parsing and pure helpers (no device)."""

from __future__ import annotations

import pytest

from sharkx11.cli import main as cli
from sharkx11.model.settings import factory_defaults


def test_parser_has_all_commands() -> None:
    parser = cli.build_parser()
    for command in (
        "list",
        "info",
        "get",
        "set",
        "export",
        "import",
        "diagnose",
        "raw",
        "apply",
        "profile",
        "backup",
        "restore",
        "reset",
        "macro",
    ):
        with pytest.raises(SystemExit):
            parser.parse_args([command, "--help"])


def test_parse_bool_and_color() -> None:
    assert cli._parse_bool("on")
    assert not cli._parse_bool("off")
    with pytest.raises(ValueError):
        cli._parse_bool("maybe")
    assert cli._parse_color("#ff8000") == (255, 128, 0)
    assert cli._parse_color("00ff00") == (0, 255, 0)


def test_apply_set_dpi_sections() -> None:
    settings = factory_defaults()
    assert cli._apply_set(settings, "dpi", "800,1600") == "dpi"
    assert settings.dpi.stages[0].dpi == 800
    assert cli._apply_set(settings, "dpi.active", "3") == "dpi"
    assert settings.dpi.active == 3
    assert cli._apply_set(settings, "dpi.angle_snap", "on") == "dpi"
    assert settings.dpi.angle_snap is True
    assert cli._apply_set(settings, "dpi.1.color", "#123456") == "dpi"
    assert settings.dpi.stages[0].color == (0x12, 0x34, 0x56)


def test_apply_set_lighting_polling_buttons() -> None:
    settings = factory_defaults()
    assert cli._apply_set(settings, "polling", "500") == "polling"
    assert settings.polling.rate == 500
    assert cli._apply_set(settings, "light.mode", "breathing") == "lighting"
    assert settings.lighting.mode == "breathing"
    assert cli._apply_set(settings, "light.color", "ff0000") == "lighting"
    assert settings.lighting.color == (255, 0, 0)
    assert cli._apply_set(settings, "debounce", "8") == "lighting"
    assert settings.lighting.debounce == 8
    assert cli._apply_set(settings, "button.forward", "volume_up") == "buttons"
    assert settings.buttons.get("forward") == "volume_up"
    assert cli._apply_set(settings, "button.back", "key:ctrl+shift+s") == "buttons"
    assert settings.buttons.get("back")[0] == "key"
    assert cli._apply_set(settings, "button.middle", "macro:2") == "buttons"
    assert settings.buttons.get("middle") == ("macro", 2)


def test_apply_set_rejects_unknown() -> None:
    with pytest.raises(ValueError):
        cli._apply_set(factory_defaults(), "nope", "1")
    with pytest.raises(ValueError):
        cli._apply_set(factory_defaults(), "dpi.99", "800")


def test_profile_list_without_device(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    args = cli.argparse.Namespace(action="list", name=None, json=False, device=None, wired=False)
    assert cli.cmd_profile(args) == 0
    assert capsys.readouterr().out == ""
