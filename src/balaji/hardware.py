"""Bounded, local hardware and capability discovery."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

import psutil

from . import config

GIB = 1024**3
MIB = 1024**2


@dataclass(frozen=True)
class GPU:
    name: str
    acceleration: str
    total_vram: int | None = None
    available_vram: int | None = None


@dataclass(frozen=True)
class Hardware:
    system: str
    os_version: str
    architecture: str
    python: str
    logical_cores: int
    physical_cores: int | None
    cpu_flags: tuple[str, ...]
    total_ram: int
    available_ram: int
    free_data_disk: int
    free_model_disk: int
    gpus: tuple[GPU, ...]
    microphone: bool | None
    speaker: bool | None
    desktop: str | None
    session_type: str | None
    can_open_files: bool


def command_output(*args: str) -> str:
    if not shutil.which(args[0]):
        return ""
    try:
        result = subprocess.run(args, check=False, capture_output=True, text=True, errors="replace", timeout=3)
        return result.stdout if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def cpu_flags() -> tuple[str, ...]:
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition(":")
            if name.strip() in {"flags", "Features"}:
                return tuple(sorted(set(value.split())))
    except OSError:
        pass
    features = (
        command_output("sysctl", "-n", "machdep.cpu.features", "machdep.cpu.leaf7_features")
        if platform.system() == "Darwin"
        else ""
    )
    return tuple(sorted(set(features.lower().split())))


def detect_gpus() -> tuple[GPU, ...]:
    gpus = []
    output = command_output("nvidia-smi", "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader,nounits")
    for line in output.splitlines():
        try:
            name, total, available = line.rsplit(",", 2)
            gpus.append(GPU(name.strip(), "CUDA (driver reports GPU)", int(total) * MIB, int(available) * MIB))
        except ValueError:
            continue
    if platform.system() == "Linux":
        vendors = {
            "0x1002": ("AMD", "ROCm support unverified"),
            "0x8086": ("Intel", "GPU acceleration unverified"),
            "0x10de": ("NVIDIA", "CUDA driver unverified"),
        }
        for card in Path("/sys/class/drm").glob("card[0-9]*"):
            try:
                device = card / "device"
                vendor = device.joinpath("vendor").read_text().strip()
                if vendor == "0x10de" and gpus and any("CUDA (driver" in gpu.acceleration for gpu in gpus):
                    continue
                name, acceleration = vendors.get(vendor, (f"PCI vendor {vendor}", "Unverified"))
                gpus.append(GPU(name, acceleration))
            except OSError:
                continue
    elif platform.system() == "Darwin" and platform.machine() == "arm64":
        gpus.append(GPU("Apple integrated GPU", "Metal candidate, shared system RAM"))
    return tuple(gpus)


def audio_devices() -> tuple[bool | None, bool | None]:
    if platform.system() != "Linux":
        return None, None
    sources = command_output("pactl", "list", "short", "sources")
    sinks = command_output("pactl", "list", "short", "sinks")
    microphone = any(".monitor" not in line for line in sources.splitlines()) if sources else None
    speaker = True if sinks else None
    if microphone is not True and shutil.which("arecord"):
        microphone = "card " in command_output("arecord", "-l")
    if speaker is not True and shutil.which("aplay"):
        speaker = "card " in command_output("aplay", "-l")
    return microphone, speaker


def free_disk(path: Path) -> int:
    path = path.expanduser().resolve()
    while not path.exists() and path != path.parent:
        path = path.parent
    return shutil.disk_usage(path).free


def model_directory() -> Path:
    return Path(os.environ.get("OLLAMA_MODELS", Path.home() / ".ollama" / "models")).expanduser()


def detect() -> Hardware:
    memory = psutil.virtual_memory()
    microphone, speaker = audio_devices()
    system = platform.system()
    desktop = os.environ.get("XDG_CURRENT_DESKTOP") or os.environ.get("DESKTOP_SESSION")
    session_type = os.environ.get("XDG_SESSION_TYPE") or (
        "wayland" if os.environ.get("WAYLAND_DISPLAY") else "x11" if os.environ.get("DISPLAY") else None
    )
    can_open = bool(
        (shutil.which("xdg-open") and session_type)
        if system == "Linux"
        else system == "Windows" or (system == "Darwin" and shutil.which("open"))
    )
    os_version = platform.platform()
    if system == "Linux":
        try:
            distribution = platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
            os_version = f"{distribution} (kernel {platform.release()})"
        except OSError:
            pass
    return Hardware(
        system,
        os_version,
        platform.machine(),
        platform.python_version(),
        psutil.cpu_count() or 1,
        psutil.cpu_count(logical=False),
        cpu_flags(),
        memory.total,
        memory.available,
        free_disk(config.DATA_DIR),
        free_disk(model_directory()),
        detect_gpus(),
        microphone,
        speaker,
        desktop,
        session_type,
        can_open,
    )


def describe(report: Hardware) -> dict:
    return asdict(report)


@dataclass(frozen=True)
class Resources:
    total_ram: int
    available_ram: int
    swap_used: int
    swap_total: int
    cpu_percent: float
    gpus: tuple[GPU, ...] = ()


def resources() -> Resources:
    """Refresh volatile resource counters without probing audio or disk."""
    gpus = detect_gpus()
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return Resources(memory.total, memory.available, swap.used, swap.total, psutil.cpu_percent(), gpus)
