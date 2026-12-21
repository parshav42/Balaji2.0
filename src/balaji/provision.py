"""Offline inventory and approved, content-pinned setup resources."""

from __future__ import annotations

import ctypes.util
import os
import platform
import shutil
from collections.abc import Callable
from pathlib import Path

from . import config, desktop_commands, installer, voice
from .installer import InstallError, Release

OLLAMA = {
    "amd64": (1756992961, "48dae470e2cf4a5d42d36dcf8a9364facef4bd277bf2a7a5e7518a9991d4ef99"),
    "arm64": (1822796688, "cdc2e8b70f6550fc42979eafc2dc1b8d1d2ed9343f430660696bb0a81027c373"),
}
WHISPER = Release(
    "Whisper tiny.en",
    "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.en.bin",
    77704715,
    "921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f",
)
PIPER = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ljspeech/medium/"


def ollama_release() -> Release | None:
    if not installer.supported():
        return None
    arch = "amd64" if platform.machine().lower() in {"x86_64", "amd64"} else "arm64"
    return Release(
        "v0.40.25",
        f"https://github.com/ollama/ollama/releases/download/v0.40.25/ollama-linux-{arch}.tar.zst",
        *OLLAMA[arch],
    )


def speech_files(settings: config.Settings) -> dict[Path, Release]:
    files = {}
    model = voice.selected_whisper_model()
    if settings.voice_language == "en" and not (
        settings.whisper_model or os.getenv("BALAJI_WHISPER_MODEL") or model.is_file()
    ):
        model = config.DATA_DIR / "models" / "ggml-tiny.en.bin"
        settings.whisper_model = str(model)
    if settings.voice_language == "en" and model.name == "ggml-tiny.en.bin":
        files[model] = WHISPER
    if (settings.voice_name or voice.PIPER_VOICE) == "en_US-ljspeech-medium":
        for name, digest in voice.REVIEWED_PIPER_DIGESTS.items():
            files[voice.VOICE_DIR / name] = Release(
                name, PIPER + name, 4972 if name.endswith(".json") else 63531379, digest
            )
    return files


def present(path: Path, item: Release) -> bool:
    if not path.exists():
        return False
    if not path.is_file() or path.stat().st_size != item.size or installer.digest_file(path) != item.sha256:
        raise InstallError(f"Checksum mismatch at {path}. Preserve and move it aside, then rerun balaji setup.")
    return True


def fetch(path: Path, item: Release, output: Callable[[str], None]) -> None:
    if present(path, item):
        return
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if installer.free_disk(path.parent) < item.size:
        raise InstallError(f"Free at least {item.size} bytes in {path.parent}.")
    partial = path.parent / f".{item.sha256}.part"
    if partial.is_symlink():
        raise InstallError(f"Unexpected symbolic link at {partial}. Remove the link before retrying.")
    installer.download(item, partial, output)
    # Publish a complete file atomically, never replace an existing model.
    os.link(partial, path)
    partial.unlink()


def system_checks(settings: config.Settings, output: Callable[[str], None]) -> list[str]:
    if platform.system() == "Windows":
        from . import runtime
        from .platforms import current

        microphone, speaker = current().audio.devices()
        output(
            "Windows audio: "
            + f"microphone={'detected' if microphone else 'unavailable' if microphone is False else 'unknown'}, "
            + f"speaker={'detected' if speaker else 'unavailable' if speaker is False else 'unknown'}."
        )
        if not runtime.binary_path(settings):
            output(
                "Ollama was not found. Install the official Windows runtime yourself; "
                "Balaji will not run an unverified installer."
            )
        if not settings.browser_executable:
            local = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
            program_files = Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
            candidates = (
                local / "Programs" / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe",
                program_files / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe",
                program_files / "Google" / "Chrome" / "Application" / "chrome.exe",
                program_files / "Microsoft" / "Edge" / "Application" / "msedge.exe",
            )
            settings.browser_executable = next((str(path) for path in candidates if path.is_file()), "")
        output(
            "Dedicated browser: "
            + (settings.browser_executable or "Install Chromium or run python -m playwright install chromium.")
        )
        output("Windows system dependency probes completed; manual runtime installation may still be required.")
        return []

    missing = [cmd for cmd in ("arecord", "aplay", "ffmpeg", "xdg-open", "gdbus") if not shutil.which(cmd)]
    missing.extend(name for name in ("GL", "xkbcommon", "EGL", "asound") if not ctypes.util.find_library(name))
    if os.getenv("DISPLAY") and not desktop_commands.dependencies()["xcb_cursor_available"]:
        missing.append("xcb-cursor")
    if missing:
        output("Missing system components: " + ", ".join(missing))
        for tool, command in (
            (
                "apt-get",
                "sudo apt-get install alsa-utils ffmpeg xdg-utils libglib2.0-bin libgl1 libegl1 libxkbcommon0 libxcb-cursor0",
            ),
            (
                "dnf",
                "sudo dnf install alsa-utils ffmpeg-free xdg-utils glib2 libglvnd-glx libglvnd-egl libxkbcommon xcb-util-cursor",
            ),
            ("pacman", "sudo pacman -S alsa-utils ffmpeg xdg-utils glib2 libglvnd libxkbcommon xcb-util-cursor"),
        ):
            if shutil.which(tool):
                output("Review the suggested command before running it yourself: " + command)
                break
    else:
        output("System dependency probes passed.")
    if not settings.browser_executable:
        for browser in ("chromium", "chromium-browser", "google-chrome", "brave-browser"):
            if executable := shutil.which(browser):
                settings.browser_executable = executable
                break
    output(
        "Dedicated browser: "
        + (settings.browser_executable or "Install Chromium or run python -m playwright install chromium.")
    )
    return missing
