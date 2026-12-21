"""Windows platform services; unfinished integrations report unsupported explicitly."""

from __future__ import annotations

import importlib
import importlib.util
import os
import queue
import shutil
import subprocess
import sys
import time
import wave
import webbrowser
from collections.abc import Callable, Generator, Iterator, Sequence
from contextlib import contextmanager, suppress
from pathlib import Path
from threading import Event, Thread
from typing import Any

from .base import FeatureSupport, PlatformCapabilities, PlatformCapabilityError


class WindowsAudio:
    @staticmethod
    def _sounddevice() -> Any:
        try:
            return importlib.import_module("sounddevice")
        except ImportError as exc:
            raise PlatformCapabilityError("Install the Windows audio dependency to use microphone and playback.") from exc

    @staticmethod
    def _device_index(sounddevice: Any, name: str, direction: str) -> int | None:
        if name == "default":
            return None
        devices = sounddevice.query_devices()
        if ":" in name and name.split(":", 1)[0].isdigit():
            index = int(name.split(":", 1)[0])
            channels = "max_input_channels" if direction == "input" else "max_output_channels"
            label = name.split(":", 1)[1].strip()
            if (
                0 <= index < len(devices)
                and devices[index]["name"] == label
                and devices[index][channels] > 0
            ):
                return index
            raise ValueError(f"The selected {direction} audio device is no longer available.")
        matches = [
            index
            for index, device in enumerate(devices)
            if device["name"].casefold() == name.casefold()
            and device["max_input_channels" if direction == "input" else "max_output_channels"] > 0
        ]
        if len(matches) != 1:
            raise ValueError(f"Select a listed {direction} audio device or use 'default'.")
        return matches[0]

    def devices(self) -> tuple[bool | None, bool | None]:
        if importlib.util.find_spec("sounddevice") is None:
            return None, None
        try:
            sounddevice = self._sounddevice()
        except PlatformCapabilityError:
            return None, None

        try:
            devices = sounddevice.query_devices()
        except sounddevice.PortAudioError:
            return None, None
        microphone = any(device["max_input_channels"] > 0 for device in devices)
        speaker = any(device["max_output_channels"] > 0 for device in devices)
        return microphone, speaker

    def device_names(self, direction: str) -> tuple[str, ...]:
        sounddevice = self._sounddevice()
        channels = "max_input_channels" if direction == "input" else "max_output_channels"
        return tuple(
            f"{index}: {device['name']}"
            for index, device in enumerate(sounddevice.query_devices())
            if device[channels] > 0
        )

    def record(self, destination: Path, seconds: int, device: str) -> None:
        if not 1 <= seconds <= 15:
            raise ValueError("Recording length must be from 1 to 15 seconds.")
        sounddevice = self._sounddevice()
        selected = self._device_index(sounddevice, device, "input")
        try:
            with sounddevice.RawInputStream(
                samplerate=16000,
                channels=1,
                dtype="int16",
                device=selected,
                blocksize=1280,
            ) as stream:
                audio, overflowed = stream.read(seconds * 16000)
                if overflowed:
                    raise PlatformCapabilityError("Microphone recording overflowed; retry with a shorter recording.")
        except sounddevice.PortAudioError as exc:
            raise PlatformCapabilityError(f"Microphone recording failed: {exc}") from exc
        with wave.open(str(destination), "wb") as recording:
            recording.setnchannels(1)
            recording.setsampwidth(2)
            recording.setframerate(16000)
            recording.writeframes(audio)

    @contextmanager
    def microphone(self, device: str, cancel: Any) -> Generator[Iterator[bytes], None, None]:
        sounddevice = self._sounddevice()
        selected = self._device_index(sounddevice, device, "input")
        frames: queue.Queue[bytes] = queue.Queue(maxsize=12)
        callback_errors: list[str] = []

        def callback(indata: bytes, _frames: int, _time_info: Any, status: Any) -> None:
            del _frames, _time_info
            if status:
                callback_errors.append(str(status))
            try:
                frames.put_nowait(bytes(indata))
            except queue.Full:
                with suppress(queue.Empty):
                    frames.get_nowait()
                with suppress(queue.Full):
                    frames.put_nowait(bytes(indata))

        try:
            stream = sounddevice.RawInputStream(
                samplerate=16000,
                channels=1,
                dtype="int16",
                device=selected,
                blocksize=1280,
                callback=callback,
            )
            stream.start()
        except sounddevice.PortAudioError as exc:
            raise PlatformCapabilityError(f"Microphone stream could not start: {exc}") from exc

        def audio_frames() -> Iterator[bytes]:
            idle_since = time.monotonic()
            while True:
                cancel.check()
                try:
                    frame = frames.get(timeout=0.1)
                except queue.Empty:
                    if callback_errors:
                        raise PlatformCapabilityError(f"Microphone stream error: {callback_errors[-1]}")
                    if time.monotonic() - idle_since > 3:
                        raise PlatformCapabilityError("Microphone is not delivering audio.")
                    continue
                idle_since = time.monotonic()
                if len(frame) != 2560:
                    raise PlatformCapabilityError("Microphone returned an unexpected audio frame size.")
                yield frame

        try:
            with cancel.on_cancel(stream.stop):
                yield audio_frames()
        finally:
            stream.stop()
            stream.close()

    def play(self, source: Path, device: str, cancel: Any | None = None) -> None:
        import numpy as np

        sounddevice = self._sounddevice()
        selected = self._device_index(sounddevice, device, "output")
        try:
            with wave.open(str(source), "rb") as audio:
                channels = audio.getnchannels()
                if audio.getsampwidth() != 2 or channels not in {1, 2} or audio.getnframes() <= 0:
                    raise ValueError("Speech output must be non-empty 16-bit mono or stereo WAV audio.")
                samples = np.frombuffer(audio.readframes(audio.getnframes()), dtype=np.int16)
                samples = samples.reshape((-1, channels))
                sounddevice.play(samples, audio.getframerate(), device=selected)
                if cancel is None:
                    sounddevice.wait()
                else:
                    with cancel.on_cancel(sounddevice.stop):
                        sounddevice.wait()
                    cancel.check()
        except sounddevice.PortAudioError as exc:
            raise PlatformCapabilityError(f"Speaker playback failed: {exc}") from exc


class WindowsDesktop:
    def available(self) -> bool:
        return os.name == "nt" and importlib.util.find_spec("PySide6") is not None

    def unavailable_reason(self) -> str:
        return (
            "Install the BALAJI AI desktop dependencies and start in a Windows desktop session, "
            "or use balaji chat."
        )

    def register_capabilities(self) -> None:
        from balaji.capabilities import windows

        windows.register()


class WindowsApplications:
    def open_url(self, url: str) -> None:
        if not webbrowser.open(url):
            raise RuntimeError("No Windows browser is available to open the local dashboard.")


class WindowsShortcuts:
    def start(
        self, stop: Event, emit: Callable[[str], None], status: Callable[[str], None]
    ) -> Thread:
        from .windows_shortcuts import start

        return start(stop, emit, status)


class WindowsNotifications:
    def notify(self, message: str, tray: Any | None = None) -> None:
        if tray is None or not tray.isVisible():
            raise PlatformCapabilityError("Windows notifications require the Balaji system tray.")
        from PySide6.QtWidgets import QSystemTrayIcon

        tray.showMessage("Balaji", message[:300], QSystemTrayIcon.MessageIcon.Information, 3500)


class WindowsPaths:
    def data_directory(self, override: str | None = None) -> Path:
        if override:
            return Path(override).expanduser().resolve()
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "balaji-ai"


class WindowsProcesses:
    def spawn(self, args: Sequence[str], *, detached: bool = False, **kwargs: Any) -> subprocess.Popen[Any]:
        if detached:
            kwargs.setdefault("creationflags", getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
        return subprocess.Popen(args, **kwargs)


class WindowsBackground:
    @staticmethod
    def _task(name: str, arguments: tuple[str, ...], enabled: bool) -> Path:
        from balaji import config

        slug = name.casefold().replace(" ", "-")
        metadata = config.DATA_DIR / "tasks" / f"{slug}.task"
        task_name = f"Balaji AI {name}"
        if not enabled:
            if not metadata.exists():
                return metadata
            result = subprocess.run(
                ["schtasks.exe", "/Delete", "/TN", task_name, "/F"],
                check=False,
                capture_output=True,
                text=True,
                timeout=20,
            )
            if result.returncode:
                details = (result.stderr or result.stdout).strip()[-800:]
                raise RuntimeError(f"Could not remove the Windows task. {details}")
            metadata.unlink()
            return metadata

        python = Path(sys.executable)
        pythonw = python.with_name("pythonw.exe")
        executable = str(pythonw if pythonw.is_file() else python)
        command = subprocess.list2cmdline([executable, "-m", "balaji", *arguments])
        try:
            result = subprocess.run(
                [
                    "schtasks.exe",
                    "/Create",
                    "/SC",
                    "ONLOGON",
                    "/TN",
                    task_name,
                    "/TR",
                    command,
                    "/RL",
                    "LIMITED",
                    "/F",
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=20,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f"Could not register the user-level Windows task: {exc}") from exc
        if result.returncode:
            details = (result.stderr or result.stdout).strip()[-800:]
            raise RuntimeError(f"Could not register the user-level Windows task. {details}")
        metadata.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        metadata.write_text(f"{task_name}\n{command}\n", encoding="utf-8")
        return metadata

    def autostart(self, enabled: bool) -> Path:
        return self._task("Startup", ("start",), enabled)

    def scheduler_service(self, enabled: bool) -> Path:
        return self._task("Scheduler", ("schedule", "service"), enabled)

    def desktop_service(self, enabled: bool) -> Path:
        return self._task("Desktop", ("desktop-service", "run"), enabled)


class WindowsPlatform:
    system = "Windows"

    def __init__(self):
        self.audio = WindowsAudio()
        self.desktop = WindowsDesktop()
        self.applications = WindowsApplications()
        self.shortcuts = WindowsShortcuts()
        self.notifications = WindowsNotifications()
        self.paths = WindowsPaths()
        self.processes = WindowsProcesses()
        self.background = WindowsBackground()
        self.capabilities = PlatformCapabilities(
            self.system,
            True,
            {
                "audio_device_discovery": FeatureSupport(
                    "partial", importlib.util.find_spec("sounddevice") is not None, verified=False
                ),
                "desktop_automation": FeatureSupport(
                    "partial",
                    importlib.util.find_spec("pywinauto") is not None,
                    verified=False,
                ),
                "global_shortcuts": FeatureSupport("partial", True, verified=False),
                "notifications": FeatureSupport("partial", importlib.util.find_spec("PySide6") is not None),
                "filesystem_paths": FeatureSupport("implemented", True),
                "process_management": FeatureSupport("partial", True),
                "background_services": FeatureSupport("partial", shutil.which("schtasks.exe") is not None),
            },
            (
                "Windows runtime acceptance has not been performed.",
                "Windows UI Automation has not been runtime-tested.",
            ),
        )
