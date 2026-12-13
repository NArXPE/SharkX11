"""Live checks against the real mouse. Skipped unless hardware markers are enabled.

Read-only by default:

    pytest -m hardware tests/hardware

Writes need both the hardware_write marker and SHARKX11_WRITE=1:

    SHARKX11_WRITE=1 pytest -m hardware_write tests/hardware
"""

from __future__ import annotations

import os

import pytest

from sharkx11.device import discovery
from sharkx11.device.session import Session
from sharkx11.protocol import constants as c
from sharkx11.protocol.reports import dpi, lighting, polling
from sharkx11.services.apply import Applier

pytestmark = pytest.mark.hardware


def test_device_is_visible() -> None:
    nodes = discovery.find_devices()
    assert nodes, "plug the receiver or the cable"
    assert any(node.pid == c.PID_RECEIVER for node in nodes)


def test_read_identity_and_frames() -> None:
    with Session() as session:
        info = session.identify()
        assert info["model"] == "0x55"
        frames = session.raw_read_all()
        assert frames[c.IDENT][0] == c.IDENT
        dpi.parse(frames[c.DPI])
        lighting.parse(frames[c.LIGHT])
        polling.parse(frames[c.POLLING])


@pytest.mark.hardware_write
@pytest.mark.skipif(os.environ.get("SHARKX11_WRITE") != "1", reason="set SHARKX11_WRITE=1")
def test_polling_roundtrip() -> None:
    with Session() as session:
        applier = Applier(session)
        current = applier.read_current()
        original = current.polling.rate
        target = 500 if original == 1000 else 1000
        current.polling.rate = target
        applier.apply_section("polling", current, current=current)
        assert applier.read_current().polling.rate == target
        current.polling.rate = original
        applier.apply_section("polling", current, current=current)
        assert applier.read_current().polling.rate == original


@pytest.mark.hardware_write
@pytest.mark.skipif(os.environ.get("SHARKX11_WRITE") != "1", reason="set SHARKX11_WRITE=1")
def test_dpi_roundtrip() -> None:
    with Session() as session:
        applier = Applier(session)
        current = applier.read_current()
        original = current.dpi.stages[0].dpi
        current.dpi.stages[0].dpi = 800 if original != 800 else 1000
        applier.apply_section("dpi", current, current=current)
        after = applier.read_current()
        assert after.dpi.stages[0].dpi == current.dpi.stages[0].dpi
        current.dpi.stages[0].dpi = original
        applier.apply_section("dpi", current, current=current)
