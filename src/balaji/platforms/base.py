"""Shared contracts for operating-system services used by BALAJI AI."""

from __future__ import annotations

import subprocess
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from threading import Event, Thread
from typing import Any, Literal, Protocol

CapabilityLevel = Literal["implemented", "partial", "unsupported"]


@dataclass(frozen=True)
class FeatureSupport:
    level: CapabilityLevel
    available: bool | None = None
    verified: bool = False


@dataclass(frozen=True)
class PlatformCapabilities:
    system: str
    targeted: bool
    features: Mapping[str, FeatureSupport]
    limitations: tuple[str, ...] = ()


class PlatformCapabilityError(RuntimeError):
    """Raised when an operation is not implemented for the current platform."""


class AudioAdapter(Protocol):
    def devices(self) -> tuple[bool | None, bool | None]: ...

    def device_names(self, direction: Literal["input", "output"]) -> tuple[str, ...]: ...

    def record(self, destination: Path, seconds: int, device: str) -> None: ...

    def microphone(self, device: str, cancel: Any) -> AbstractContextManager[Iterator[bytes]]: ...

    def play(self, source: Path, device: str, cancel: Any | None = None) -> None: ...


class DesktopAutomationAdapter(Protocol):
    def available(self) -> bool: ...

    def unavailable_reason(self) -> str: ...

    def register_capabilities(self) -> None: ...


class ApplicationLauncher(Protocol):
    def open_url(self, url: str) -> None: ...


class GlobalShortcuts(Protocol):
    def start(
        self, stop: Event, emit: Callable[[str], None], status: Callable[[str], None]
    ) -> Thread: ...


class Notifications(Protocol):
    def notify(self, message: str, tray: Any | None = None) -> None: ...


class FilesystemPaths(Protocol):
    def data_directory(self, override: str | None = None) -> Path: ...


class ProcessManagement(Protocol):
    def spawn(self, args: Sequence[str], *, detached: bool = False, **kwargs: Any) -> subprocess.Popen[Any]: ...


class BackgroundServices(Protocol):
    def autostart(self, enabled: bool) -> Path: ...

    def scheduler_service(self, enabled: bool) -> Path: ...

    def desktop_service(self, enabled: bool) -> Path: ...


class PlatformAdapter(Protocol):
    system: str
    capabilities: PlatformCapabilities
    audio: AudioAdapter
    desktop: DesktopAutomationAdapter
    applications: ApplicationLauncher
    shortcuts: GlobalShortcuts
    notifications: Notifications
    paths: FilesystemPaths
    processes: ProcessManagement
    background: BackgroundServices
