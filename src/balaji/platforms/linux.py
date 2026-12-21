"""Linux implementations of BALAJI AI platform services."""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterator, Sequence
from contextlib import AbstractContextManager
from pathlib import Path
from threading import Event, Thread
from typing import Any

from .base import FeatureSupport, PlatformCapabilities


class LinuxAudio:
    def devices(self) -> tuple[bool | None, bool | None]:
        from balaji.hardware import command_output

        sources = command_output("pactl", "list", "short", "sources")
        sinks = command_output("pactl", "list", "short", "sinks")
        microphone = any(".monitor" not in line for line in sources.splitlines()) if sources else None
        speaker = True if sinks else None
        if microphone is not True and shutil.which("arecord"):
            microphone = "card " in command_output("arecord", "-l")
        if speaker is not True and shutil.which("aplay"):
            speaker = "card " in command_output("aplay", "-l")
        return microphone, speaker

    def device_names(self, direction: str) -> tuple[str, ...]:
        from balaji.hardware import command_output

        executable = "arecord" if direction == "input" else "aplay"
        listing = command_output(executable, "-L")
        return tuple(line.strip() for line in listing.splitlines() if line and not line.startswith(" "))

    def record(self, destination: Path, seconds: int, device: str) -> None:
        from balaji import voice

        if voice.input_muted(device):
            raise voice.VoiceSetupError(voice.MUTED_INPUT)
        if voice.AUDIO_BACKEND == "alsa":
            voice.ensure_executable("arecord")
            command = [
                "arecord",
                "-q",
                "-D",
                device,
                "-d",
                str(seconds),
                "-f",
                "cd",
                "-t",
                "wav",
                str(destination),
            ]
        elif voice.AUDIO_BACKEND == "pulse":
            voice.ensure_executable("ffmpeg")
            command = [
                "ffmpeg",
                "-nostdin",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "pulse",
                "-i",
                device,
                "-t",
                str(seconds),
                str(destination),
            ]
        else:
            raise voice.VoiceSetupError("BALAJI_AUDIO_BACKEND must be 'alsa' or 'pulse'.")
        voice.execute(command, label="Microphone recording")
        if not destination.is_file() or destination.stat().st_size < 100:
            raise voice.VoiceSetupError("Recorded audio is empty. Check your microphone permissions and device.")

    def microphone(self, device: str, cancel: Any) -> AbstractContextManager[Iterator[bytes]]:
        from balaji.voice_session import linux_microphone

        return linux_microphone(cancel, device)

    def play(self, source: Path, device: str, cancel: Any | None = None) -> None:
        from balaji import voice

        voice.ensure_executable("aplay")
        arguments = ["aplay", "-q"]
        if device != "default":
            arguments.extend(["-D", device])
        arguments.append(str(source))
        voice.execute(arguments, label="Speaker playback", cancel=cancel)


class LinuxDesktop:
    def available(self) -> bool:
        return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")) and (
            importlib.util.find_spec("PySide6") is not None
        )

    def unavailable_reason(self) -> str:
        return "Run balaji setup and start within a graphical Linux session, or use balaji chat."

    def register_capabilities(self) -> None:
        from balaji.capabilities import linux

        linux.register()


class LinuxApplications:
    def __init__(self, processes: LinuxProcesses):
        self._processes = processes

    def open_url(self, url: str) -> None:
        self._processes.spawn(
            ["xdg-open", url],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            detached=True,
        )


class LinuxShortcuts:
    def start(
        self, stop: Event, emit: Callable[[str], None], status: Callable[[str], None]
    ) -> Thread:
        from balaji import shortcuts

        return shortcuts.start(stop, emit, status)


class LinuxNotifications:
    def notify(self, message: str, tray: Any | None = None) -> None:
        if tray is not None and tray.isVisible():
            from PySide6.QtWidgets import QSystemTrayIcon

            tray.showMessage("Balaji", message[:300], QSystemTrayIcon.MessageIcon.Information, 3500)
            return
        try:
            subprocess.Popen(
                ["notify-send", "Balaji", message[:300]],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            return


class LinuxPaths:
    def data_directory(self, override: str | None = None) -> Path:
        if override:
            return Path(override).expanduser().resolve()
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        return base / "balaji-ai"


class LinuxProcesses:
    def spawn(self, args: Sequence[str], *, detached: bool = False, **kwargs: Any) -> subprocess.Popen[Any]:
        if detached:
            kwargs.setdefault("start_new_session", True)
        return subprocess.Popen(args, **kwargs)


class LinuxBackground:
    @staticmethod
    def _root() -> Path:
        return Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))

    def autostart(self, enabled: bool) -> Path:
        root = self._root() / "autostart"
        path = root / "balaji.desktop"
        if enabled:
            root.mkdir(parents=True, exist_ok=True)
            executable = sys.executable.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
            path.write_text(
                f'[Desktop Entry]\nType=Application\nName=Balaji AI\nExec="{executable}" -m balaji start\n'
                "Terminal=false\nX-GNOME-Autostart-enabled=true\n",
                encoding="utf-8",
            )
        else:
            path.unlink(missing_ok=True)
        return path

    def scheduler_service(self, enabled: bool) -> Path:
        root = self._root() / "systemd" / "user"
        path = root / "balaji-scheduler.service"
        if enabled:
            root.mkdir(parents=True, exist_ok=True)
            executable = sys.executable.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
            path.write_text(
                f'[Unit]\nDescription=Balaji local scheduler\nStartLimitIntervalSec=120\nStartLimitBurst=3\n'
                f'[Service]\nType=simple\nExecStart="{executable}" -m balaji schedule service\n'
                "Restart=on-failure\nRestartSec=10\n[Install]\nWantedBy=default.target\n",
                encoding="utf-8",
            )
        else:
            path.unlink(missing_ok=True)
        return path

    def desktop_service(self, enabled: bool) -> Path:
        root = self._root() / "systemd" / "user"
        path = root / "balaji-desktop.service"
        if not enabled:
            path.unlink(missing_ok=True)
            return path
        root.mkdir(parents=True, exist_ok=True)
        executable = sys.executable.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$")
        path.write_text(
            f"""[Unit]
Description=Balaji voice assistant
PartOf=graphical-session.target
StartLimitIntervalSec=180
StartLimitBurst=4

[Service]
Type=simple
ExecStart="{executable}" -m balaji desktop
Restart=on-failure
RestartSec=2
RestartSteps=3
RestartMaxDelaySec=30
TimeoutStopSec=12
UMask=0077
LimitCORE=0

[Install]
WantedBy=graphical-session.target
""",
            encoding="utf-8",
        )
        return path


class LinuxPlatform:
    system = "Linux"

    def __init__(self):
        self.audio = LinuxAudio()
        self.desktop = LinuxDesktop()
        self.applications = LinuxApplications(LinuxProcesses())
        self.shortcuts = LinuxShortcuts()
        self.notifications = LinuxNotifications()
        self.paths = LinuxPaths()
        self.processes = LinuxProcesses()
        self.background = LinuxBackground()
        self.capabilities = PlatformCapabilities(
            self.system,
            True,
            {
                "audio_device_discovery": FeatureSupport("implemented"),
                "desktop_automation": FeatureSupport("implemented", self.desktop.available()),
                "global_shortcuts": FeatureSupport("implemented"),
                "notifications": FeatureSupport("implemented", bool(shutil.which("notify-send"))),
                "filesystem_paths": FeatureSupport("implemented", True),
                "process_management": FeatureSupport("implemented", True),
                "background_services": FeatureSupport("implemented", True),
            },
        )
