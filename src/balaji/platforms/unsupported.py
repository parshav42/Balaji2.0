"""Safe adapter for operating systems outside the Linux/Windows target."""

from __future__ import annotations

import subprocess
import webbrowser
from collections.abc import Callable, Iterator, Sequence
from contextlib import AbstractContextManager
from pathlib import Path
from threading import Event, Thread
from typing import Any, NoReturn

from .base import (
    ApplicationLauncher,
    AudioAdapter,
    BackgroundServices,
    DesktopAutomationAdapter,
    FeatureSupport,
    FilesystemPaths,
    GlobalShortcuts,
    Notifications,
    PlatformCapabilities,
    PlatformCapabilityError,
    ProcessManagement,
)


class UnsupportedPlatform:
    def __init__(self, system: str):
        self.system = system
        self.audio: AudioAdapter = _Audio()
        self.desktop: DesktopAutomationAdapter = _Desktop()
        self.applications: ApplicationLauncher = _Applications()
        self.shortcuts: GlobalShortcuts = _Shortcuts()
        self.notifications: Notifications = _Notifications()
        self.paths: FilesystemPaths = _Paths(system)
        self.processes: ProcessManagement = _Processes()
        self.background: BackgroundServices = _Background()
        self.capabilities = PlatformCapabilities(
            system,
            False,
            {
                "audio_device_discovery": FeatureSupport("unsupported", False),
                "desktop_automation": FeatureSupport("unsupported", False),
                "global_shortcuts": FeatureSupport("unsupported", False),
                "notifications": FeatureSupport("unsupported", False),
                "filesystem_paths": FeatureSupport("implemented", True),
                "process_management": FeatureSupport("partial", True),
                "background_services": FeatureSupport("unsupported", False),
            },
            ("Only Linux and Windows are targeted by the platform adapters.",),
        )


class _Audio:
    def devices(self) -> tuple[bool | None, bool | None]:
        return None, None

    def device_names(self, direction: str) -> tuple[str, ...]:
        return ()

    def record(self, destination: Path, seconds: int, device: str) -> None:
        raise PlatformCapabilityError("Audio recording is unavailable on this operating system.")

    def microphone(self, device: str, cancel: Any) -> AbstractContextManager[Iterator[bytes]]:
        raise PlatformCapabilityError("Microphone streaming is unavailable on this operating system.")

    def play(self, source: Path, device: str, cancel: Any | None = None) -> None:
        raise PlatformCapabilityError("Audio playback is unavailable on this operating system.")


class _Desktop:
    def available(self) -> bool:
        return False

    def unavailable_reason(self) -> str:
        return "This operating system is not supported by the desktop adapter."

    def register_capabilities(self) -> None:
        return


class _Applications:
    def open_url(self, url: str) -> None:
        if not webbrowser.open(url):
            raise RuntimeError("No browser is available to open the requested URL.")


class _Shortcuts:
    def start(
        self, stop: Event, emit: Callable[[str], None], status: Callable[[str], None]
    ) -> Thread:
        def explain_limit() -> None:
            if not stop.is_set():
                status("Global shortcuts are unavailable on this operating system.")

        worker = Thread(target=explain_limit, daemon=True, name="balaji-shortcuts-unavailable")
        worker.start()
        return worker


class _Notifications:
    def notify(self, message: str, tray: Any | None = None) -> None:
        raise PlatformCapabilityError("Notifications are unavailable on this operating system.")


class _Paths:
    def __init__(self, system: str):
        self.system = system

    def data_directory(self, override: str | None = None) -> Path:
        if override:
            return Path(override).expanduser().resolve()
        if self.system == "Darwin":
            return Path.home() / "Library" / "Application Support" / "balaji-ai"
        return Path.home() / ".local" / "share" / "balaji-ai"


class _Processes:
    def spawn(self, args: Sequence[str], *, detached: bool = False, **kwargs: Any) -> subprocess.Popen[Any]:
        if detached:
            kwargs.setdefault("start_new_session", True)
        return subprocess.Popen(args, **kwargs)


class _Background:
    def _unsupported(self) -> NoReturn:
        raise PlatformCapabilityError("Background services are unavailable on this operating system.")

    def autostart(self, enabled: bool) -> Path:
        self._unsupported()

    def scheduler_service(self, enabled: bool) -> Path:
        self._unsupported()

    def desktop_service(self, enabled: bool) -> Path:
        self._unsupported()
