"""CLI commands against a fake session (no hardware)."""

from __future__ import annotations

import argparse
import json
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from sharkx11.cli import main as cli
from sharkx11.protocol import constants as c
from sharkx11.protocol.reports import dpi, lighting, polling


class FakeSession:
    def __init__(self) -> None:
        self.model = c.MODEL_X11
        self.battery = (False, 55)
        self.version = SimpleNamespace(text="1.12")
        self.info = SimpleNamespace(path="/dev/hidraw2", transport="2.4G", pid=c.PID_RECEIVER)
        self.transport_name = "2.4G"
        self.written: list[bytes] = []
        self.frames = {
            c.DPI: dpi.encode(dpi.default()),
            c.LIGHT: lighting.encode(lighting.default()),
            c.POLLING: polling.encode(polling.default()),
        }
        self.frames = {key: self.read_layout(key, value) for key, value in self.frames.items()}

    @staticmethod
    def read_layout(report_id: int, raw: bytes) -> bytes:
        return raw[:2] + raw[3:]

    def raw_read_all(self) -> dict[int, bytes]:
        return dict(self.frames)

    def write_report(self, raw: bytes, verify=None, skip_gap: bool = False) -> None:
        self.written.append(raw)
        self.frames[raw[0]] = self.read_layout(raw[0], raw)
        if verify is not None:
            verify(self.frames[raw[0]])

    def identify(self) -> dict:
        return {
            "path": self.info.path,
            "name": "fake",
            "transport": "2.4G",
            "serial": "",
            "pid": "fa60",
            "model": "0x55",
            "model_name": "X11",
            "version": "1.12",
            "battery": self.battery,
        }

    def close(self) -> None:
        pass


@pytest.fixture()
def fake_cli(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("HOME", str(tmp_path))
    session = FakeSession()

    @contextmanager
    def open_session(_args):
        yield session

    monkeypatch.setattr(cli, "_open", open_session)
    return session


def args(**kwargs) -> argparse.Namespace:
    base = dict(device=None, wired=False, json=False)
    base.update(kwargs)
    return argparse.Namespace(**base)


def test_info_and_get(fake_cli, capsys) -> None:
    assert cli.cmd_info(args()) == 0
    out = capsys.readouterr().out
    assert "X11" in out and "1.12" in out
    assert cli.cmd_get(args(key=None)) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["polling"] == 1000
    assert cli.cmd_get(args(key="dpi.active")) == 0
    assert capsys.readouterr().out.strip() == "2"


def test_set_polling_and_dpi(fake_cli, capsys) -> None:
    assert cli.cmd_set(args(key="polling", value="500", dry_run=False)) == 0
    assert fake_cli.written[-1][0] == c.POLLING
    assert cli.cmd_get(args(key=None)) == 0
    assert json.loads(capsys.readouterr().out)["polling"] == 500
    assert cli.cmd_set(args(key="dpi.1", value="1000", dry_run=False)) == 0
    assert fake_cli.written[-1][0] == c.DPI
    assert cli.cmd_get(args(key="dpi.stages")) == 0
    stages = json.loads(capsys.readouterr().out)
    assert stages[0]["dpi"] == 1000


def test_set_dry_run_does_not_write(fake_cli, capsys) -> None:
    before = len(fake_cli.written)
    assert cli.cmd_set(args(key="light.mode", value="static", dry_run=True)) == 0
    assert len(fake_cli.written) == before


def test_diagnose(fake_cli, capsys) -> None:
    assert cli.cmd_diagnose(args(json=True)) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["device"]["model"] == "0x55"
    assert report["checks"]["polling"]["rate"] == 1000
    assert "0x04" in report["frames"]


def test_export_and_import(fake_cli, tmp_path, capsys) -> None:
    target = tmp_path / "export.json"
    assert cli.cmd_export(args(file=str(target), json=False)) == 0
    data = json.loads(target.read_text())
    assert data["polling"] == 1000
    data["polling"] = 250
    target.write_text(json.dumps(data))
    assert cli.cmd_import(args(file=str(target), force_full=False, json=False)) == 0
    assert fake_cli.written[-1][0] == c.POLLING


def test_backup_and_restore(fake_cli, tmp_path, capsys) -> None:
    assert cli.cmd_backup(args(action="now", file=None, note="test", json=False)) == 0
    backups = list((tmp_path / "data" / "sharkx11" / "backups").glob("*.json"))
    assert backups
    assert cli.cmd_backup(args(action="list", file=None, note=None, json=True)) == 0
    listed = json.loads(capsys.readouterr().out)
    assert listed and listed[0]["kind"] == "manual"
    assert cli.cmd_backup(args(action="restore", file=str(backups[0]), note=None, json=False)) == 0


def test_profile_save_apply_delete(fake_cli, capsys) -> None:
    assert cli.cmd_profile(args(action="save", name="gaming", json=False)) == 0
    assert cli.cmd_profile(args(action="list", name=None, json=True)) == 0
    profiles = json.loads(capsys.readouterr().out)
    assert profiles[0]["name"] == "gaming"
    assert cli.cmd_apply(args(profile="gaming", force_full=False, json=False)) == 0
    assert cli.cmd_profile(args(action="delete", name="gaming", json=False)) == 0


def test_reset_requires_yes(fake_cli, capsys) -> None:
    assert cli.cmd_reset(args(kind="factory", yes=False, json=False)) == 2
    assert fake_cli.written == []
    assert cli.cmd_reset(args(kind="factory", yes=True, json=False)) == 0
    assert any(raw[0] == c.BUTTONS for raw in fake_cli.written)
