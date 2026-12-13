"""Settings JSON, profile diff and local state."""

from __future__ import annotations

from sharkx11.model import profiles
from sharkx11.model import state as state_model
from sharkx11.model.settings import Settings, factory_defaults


def test_settings_json_roundtrip() -> None:
    settings = factory_defaults()
    settings.dpi.stages[0].dpi = 1000
    settings.lighting.mode = "static"
    settings.lighting.color = (1, 2, 3)
    settings.polling.rate = 500
    settings.buttons.set("forward", "volume_up")
    settings.validate()
    clone = Settings.from_json(settings.to_json())
    assert clone.to_json() == settings.to_json()


def test_diff_empty_for_same_settings() -> None:
    settings = factory_defaults()
    assert profiles.changed_sections(settings, factory_defaults()) == []


def test_diff_detects_sections() -> None:
    profile = factory_defaults()
    current = factory_defaults()
    profile.polling.rate = 500
    profile.lighting.mode = "breathing"
    profile.buttons.set("back", "volume_down")
    sections = profiles.changed_sections(profile, current)
    assert sections == ["lighting", "polling", "buttons"]
    changes = profiles.diff_sections(profile, current)
    assert changes["polling"] == ["polling.rate"]
    assert "lighting.mode" in changes["lighting"]


def test_profile_save_and_load(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    settings = factory_defaults()
    settings.polling.rate = 250
    profile = profiles.save_profile("mi perfil", settings)
    assert profile.path and profile.path.exists()
    loaded = profiles.load_profile("mi perfil")
    assert loaded.name == "mi perfil"
    assert loaded.settings.polling.rate == 250
    assert [p.name for p in profiles.list_profiles()] == ["mi perfil"]
    assert profiles.delete_profile("mi perfil")
    assert profiles.list_profiles() == []


def test_profile_import_export(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "Documents").mkdir()
    settings = factory_defaults()
    settings.dpi.active = 4
    profiles.save_profile("exported", settings)
    target = profiles.export_profile("exported")
    assert target.exists()
    profiles.delete_profile("exported")
    restored = profiles.import_profile(target)
    assert profiles.load_profile(restored.name).settings.dpi.active == 4


def test_local_state_roundtrip(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    buttons, macros = state_model.load_state()
    buttons.set("back", ("macro", 2))
    from sharkx11.protocol.reports.macros import Macro, MacroEvent

    macros.macros[2] = Macro(name="x", events=[MacroEvent(key=0x04)])
    state_model.save_state(buttons, macros)
    buttons2, macros2 = state_model.load_state()
    assert buttons2.get("back") == ("macro", 2)
    assert macros2.macros[2].name == "x"


def test_set_path_handles_lists_and_dicts() -> None:
    from sharkx11.model.settings import get_path, set_path

    data = factory_defaults().to_json()
    set_path(data, "dpi.stages.2.dpi", 1234)
    set_path(data, "buttons.6", ["macro", 3])
    set_path(data, "lighting.color.0", 12)
    assert isinstance(data["dpi"]["stages"], list)
    assert get_path(data, "dpi.stages.2.dpi") == 1234
    assert get_path(data, "buttons.6") == ["macro", 3]
    assert get_path(data, "lighting.color.0") == 12
    assert get_path(data, "missing.path", "fallback") == "fallback"
