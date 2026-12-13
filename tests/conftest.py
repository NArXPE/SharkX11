"""Shared fixtures for the unit tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def captured() -> dict:
    return json.loads((FIXTURES / "captured-x11.json").read_text(encoding="utf-8"))


def frame_bytes(captured: dict, key: str) -> bytes:
    return bytes.fromhex(captured["frames"][key])
