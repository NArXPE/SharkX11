"""Typed errors shared by the device layer and the services."""

from __future__ import annotations


class SharkError(Exception):
    """Base class for all user-facing errors."""


class NoDeviceError(SharkError):
    """No receiver or wired X11 found in sysfs."""


class PermissionDeniedError(SharkError):
    """The hidraw node exists but this user cannot open it (udev rule missing)."""


class DeviceAsleepError(SharkError):
    """The mouse did not answer: it is asleep or switched off. Move it and retry."""


class WrongModelError(SharkError):
    """A supported VID/PID answered but the model byte is not the X11 (0x55)."""


class ProtocolError(SharkError):
    """The device answered with a report that does not match the protocol."""


class VerificationError(SharkError):
    """A write was ACKed but the read-back does not match what was sent."""
