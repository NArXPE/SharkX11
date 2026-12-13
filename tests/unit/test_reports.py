"""Report codecs against the captured frame and the documented defaults."""

from __future__ import annotations

import pytest
from conftest import frame_bytes

from sharkx11.protocol import constants as c
from sharkx11.protocol import framing
from sharkx11.protocol.reports import buttons, dpi, lighting, macros, polling, version


def test_captured_dpi_frame(captured) -> None:
    settings = dpi.parse(frame_bytes(captured, "0x04"))
    assert dpi.parse(frame_bytes(captured, "0x04_read")) == settings
    assert len(settings.stages) == c.STAGE_COUNT
    assert [stage.dpi for stage in settings.stages[:6]] == [800, 1200, 2400, 3200, 5000, 22000]
    assert all(stage.enabled for stage in settings.stages[:6])
    assert settings.active == 3
    assert settings.angle_snap is False
    assert settings.ripple is True
    assert settings.stages[0].color == (0xFF, 0, 0)
    assert settings.stages[5].color == (0xFF, 0, 0xFF)


def test_dpi_roundtrip_for_every_supported_value() -> None:
    for value in list(range(50, 10001, 50)) + list(range(10100, 22001, 100)):
        stage = dpi.DpiStage(dpi=value, enabled=True)
        settings = dpi.default()
        settings.stages[0] = stage
        encoded = dpi.encode(settings)
        parsed = dpi.parse(encoded)
        if value > 20000:
            # the sensor cannot represent every 100 DPI step above 20000: two steps share a code
            assert abs(parsed.stages[0].dpi - value) <= 100, value
        else:
            assert parsed.stages[0].dpi == value, value


def test_disabled_unset_stages_are_written_as_code_zero() -> None:
    settings = dpi.default()
    encoded = dpi.encode(settings)
    assert encoded[8 + 6] == 0
    assert encoded[8 + 7] == 0
    assert encoded[5] == 0x3F
    settings.stages[6].read_code = (1, 0, 0)
    assert dpi.encode(settings)[8 + 6] == 1


def test_dpi_rejects_invalid() -> None:
    settings = dpi.default()
    settings.stages[0].dpi = 10
    with pytest.raises(ValueError):
        settings.validate()
    settings = dpi.default()
    for stage in settings.stages:
        stage.enabled = False
    with pytest.raises(ValueError):
        dpi.encode(settings)


def test_lighting_roundtrip_each_mode() -> None:
    for mode in c.LIGHT_MODES:
        settings = lighting.LightingSettings(
            mode=mode, brightness=3, speed=8, color=(1, 2, 3), sleep=7, deep_sleep=17, debounce=9
        )
        settings.validate()
        parsed = lighting.parse(lighting.encode(settings))
        assert parsed.mode == mode
        assert parsed.speed == 8
        assert parsed.sleep == 7
        assert parsed.deep_sleep == 17
        assert parsed.debounce == 9
        assert parsed.color == (1, 2, 3)
        expected_brightness = 3 if mode in c.BRIGHTNESS_MODES else 8
        assert parsed.brightness == expected_brightness


def test_captured_lighting_frame(captured) -> None:
    settings = lighting.parse(frame_bytes(captured, "0x05"))
    assert settings.mode == "off"
    assert settings.color == (0x7F, 0x00, 0xFF)
    assert settings.brightness == 8
    assert settings.speed == 6
    assert settings.sleep == 1
    assert settings.deep_sleep == 10
    assert settings.debounce == 4


def test_lighting_defaults_match_documentation() -> None:
    settings = lighting.default()
    assert settings.mode == "off"
    assert settings.brightness == 8
    assert settings.speed == 6
    assert settings.sleep == 1
    assert settings.deep_sleep == 10
    assert settings.debounce == 4


def test_polling_all_rates() -> None:
    for rate in c.POLLING_RATES:
        settings = polling.PollingSettings(rate=rate)
        encoded = polling.encode(settings)
        assert encoded[3] == c.POLLING_CODES[rate]
        assert encoded[4] == c.POLLING_CODES[rate] ^ 0xFF
        assert polling.parse(encoded).rate == rate
    with pytest.raises(ValueError):
        polling.PollingSettings(rate=2000).validate()


def test_buttons_defaults_and_left_click_rule() -> None:
    mapping = buttons.default()
    assert mapping.get("left") == "left"
    assert mapping.get("forward") == "forward"
    assert mapping.actions[5] == "dpi_cycle"
    encoded = buttons.encode(mapping)
    assert len(encoded) == c.SIZES[c.BUTTONS]
    framing.validate(encoded, c.BUTTONS, buttons.CHECKSUM_AT)
    mapping.set("forward", "volume_up")
    assert buttons.parse(buttons.encode(mapping)).get("forward") == "volume_up"
    mapping.actions = ["off"] * buttons.SLOTS
    with pytest.raises(ValueError, match="left click"):
        buttons.encode(mapping)


def test_buttons_shortcut_and_macro() -> None:
    mapping = buttons.default()
    mapping.set("back", buttons.parse_shortcut("ctrl+shift+s"))
    mapping.set("forward", ("macro", 3))
    parsed = buttons.parse(buttons.encode(mapping))
    assert parsed.get("back") == ("key", 3, 0x16)
    assert parsed.get("forward") == ("macro", 3)


def test_macro_packets() -> None:
    macro = macros.Macro(
        name="Test",
        mode="hold",
        loops=2,
        gun_color=(1, 2, 3),
        events=[
            macros.MacroEvent(key=0x04, delay_ms=50, press=True),
            macros.MacroEvent(key=0x04, delay_ms=50, press=False),
            macros.MacroEvent(key=0xF1, delay_ms=2000, press=True),
        ],
    )
    packets = macros.encode_packets(macro, slot=3)
    assert [p[0] for p in packets] == [0x09, 0x09, 0x09]
    assert [p[1] for p in packets] == [0x40, 0x40, 0x0C]
    assert [p[2] for p in packets] == [3, 3, 3]
    assert [p[3] for p in packets] == [0, 1, 2]
    total = sum(packets[0][4:]) + sum(packets[1][4:]) + sum(packets[2][4:9])
    assert packets[2][10:12] == bytes(((total >> 8) & 0xFF, total & 0xFF))
    assert packets[0][4] == 2  # hold
    assert packets[0][8] == 2
    assert packets[0][9:13] == b"Test"
    assert packets[0][29] == 4  # two standard actions + one extended (count 2)
    actions = packets[0][30:64] + packets[1][4:64] + packets[2][4:10]
    assert actions[0:2] == bytes((5, 0x04))
    assert actions[2:4] == bytes((0x80 | 5, 0x04))
    assert actions[4:8] == bytes((0, 0xF1, 10, 0x03))


def test_macro_length_limit() -> None:
    events = [macros.MacroEvent(key=0x04, delay_ms=2000, press=True) for _ in range(30)]
    macro = macros.Macro(events=events)
    with pytest.raises(ValueError, match="too long"):
        macro.validate()


def test_version_parse(captured) -> None:
    info = version.parse(frame_bytes(captured, "0x0b"))
    assert info.text == "1.12"


def test_macro_decode_roundtrip() -> None:
    macro = macros.Macro(
        name="Round",
        events=[macros.MacroEvent(key=0x05, delay_ms=30, press=True), macros.MacroEvent(key=0x05, delay_ms=2500, press=False)],
    )
    macros.encode_packets(macro, 1)
    logical = bytearray(131)
    logical[0] = 0x09
    logical[1] = 0x83
    logical[2] = 1
    logical[3:7] = bytes((0, 0, 0, 1))
    logical[8:28] = b"Round".ljust(20, b"\x00")
    logical[28] = macro.action_count()
    actions = macro.encoded_actions()
    logical[29:29 + len(actions)] = actions
    logical[129:131] = (sum(logical[3:129]) & 0xFFFF).to_bytes(2, "little")
    slot, decoded = macros.decode_logical(bytes(logical))
    assert slot == 1
    assert decoded.name == "Round"
    assert [(e.key, e.delay_ms, e.press) for e in decoded.events] == [
        (0x05, 30, True),
        (0x05, 2500, False),
    ]
    assert macros.verify_checksum(bytes(logical))
