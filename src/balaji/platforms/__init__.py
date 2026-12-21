"""Operating-system detection and platform adapter construction."""

from __future__ import annotations

import platform

from .base import (
    ApplicationLauncher,
    AudioAdapter,
    BackgroundServices,
    DesktopAutomationAdapter,
    FeatureSupport,
    FilesystemPaths,
    GlobalShortcuts,
    Notifications,
    PlatformAdapter,
    PlatformCapabilities,
    PlatformCapabilityError,
    ProcessManagement,
)


def for_system(system: str) -> PlatformAdapter:
    normalized = system.casefold()
    if normalized == "linux":
        from .linux import LinuxPlatform

        return LinuxPlatform()
    if normalized == "windows":
        from .windows import WindowsPlatform

        return WindowsPlatform()
    from .unsupported import UnsupportedPlatform

    return UnsupportedPlatform(system)


def current() -> PlatformAdapter:
    return for_system(platform.system())


__all__ = [
    "ApplicationLauncher",
    "AudioAdapter",
    "BackgroundServices",
    "DesktopAutomationAdapter",
    "FeatureSupport",
    "FilesystemPaths",
    "GlobalShortcuts",
    "Notifications",
    "PlatformAdapter",
    "PlatformCapabilities",
    "PlatformCapabilityError",
    "ProcessManagement",
    "current",
    "for_system",
]
