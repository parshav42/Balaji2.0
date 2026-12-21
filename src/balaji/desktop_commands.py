"""Manage the user-level graphical assistant and optional startup entries."""

from __future__ import annotations

import ctypes.util
import importlib.util
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import config, desktop_ipc


def available() -> bool:
    return (
        bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
        and importlib.util.find_spec("PySide6") is not None
    )


def status() -> dict:
    try:
        return desktop_ipc.send("status")
    except (OSError, ValueError):
        return {"running": False, "gui_available": available()}


def desktop_environment(settings: config.Settings) -> dict[str, str]:
    env = dict(os.environ)
    if settings.desktop_backend != "auto":
        env.setdefault("QT_QPA_PLATFORM", settings.desktop_backend)
    local_library = config.DATA_DIR / "runtime" / "xcb" / "lib"
    local_cursor = (local_library / "libxcb-cursor.so.0").is_file()
    if (
        not env.get("QT_QPA_PLATFORM")
        and env.get("DISPLAY")
        and (local_cursor or (env.get("WAYLAND_DISPLAY") and ctypes.util.find_library("xcb-cursor")))
    ):
        env["QT_QPA_PLATFORM"] = "xcb"
    if env.get("QT_QPA_PLATFORM") == "xcb" and local_cursor:
        existing = env.get("LD_LIBRARY_PATH", "")
        if str(local_library) not in existing.split(os.pathsep):
            env["LD_LIBRARY_PATH"] = str(local_library) + (os.pathsep + existing if existing else "")
    return env


def dependencies() -> dict:
    private = config.DATA_DIR / "runtime" / "clipboard" / "bin"
    return {
        "qt_available": importlib.util.find_spec("PySide6") is not None,
        "xcb_cursor_available": bool(
            ctypes.util.find_library("xcb-cursor") or (config.DATA_DIR / "runtime/xcb/lib/libxcb-cursor.so.0").is_file()
        ),
        "wl_copy_available": bool(shutil.which("wl-copy") or (private / "wl-copy").is_file()),
        "wl_paste_available": bool(shutil.which("wl-paste") or (private / "wl-paste").is_file()),
        "xclip_available": bool(shutil.which("xclip")),
        "selected_backend": desktop_environment(config.load_settings()).get("QT_QPA_PLATFORM", "auto"),
    }


def start() -> dict:
    if status().get("running"):
        return {"running": True, "already_running": True}
    if not available():
        raise ValueError("Install the desktop extra and start within a graphical session, or use balaji chat.")
    config.private_directory(config.DATA_DIR)
    log = config.DATA_DIR / "desktop.log"
    fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as output:
        process = subprocess.Popen(
            [sys.executable, "-m", "balaji", "desktop"],
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=output,
            start_new_session=True,
            env=desktop_environment(config.load_settings()),
        )
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        result = status()
        if result.get("running"):
            return result
        if process.poll() is not None:
            break
        time.sleep(0.1)
    raise ValueError(f"Desktop did not start. Inspect {log}.")


def dashboard(port: int = 8000) -> None:
    import httpx

    url = f"http://127.0.0.1:{port}"
    ready = False
    try:
        health = httpx.get(url + "/health", timeout=0.4, trust_env=False)
        ready = health.status_code == 200 and health.json().get("service") == "balaji"
    except (httpx.HTTPError, ValueError):
        pass
    if not ready:
        config.private_directory(config.DATA_DIR)
        fd = os.open(config.DATA_DIR / "dashboard.log", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as output:
            process = subprocess.Popen(
                [sys.executable, "-m", "balaji", "web", "--port", str(port)],
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=output,
                start_new_session=True,
            )
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            try:
                health = httpx.get(url + "/health", timeout=0.5, trust_env=False)
                if health.is_success and health.json().get("service") == "balaji":
                    ready = True
                    break
            except (httpx.HTTPError, ValueError):
                pass
            if process.poll() is not None:
                break
            time.sleep(0.15)
    if not ready:
        raise ValueError("Unable to start the local dashboard")
    # Launch without a credential in the process argument vector. The owner enters
    # the private token in the dashboard login form if a browser session is absent.
    print(f"Local dashboard token file: {config.DATA_DIR / 'api-token'}")
    subprocess.Popen(["xdg-open", url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def autostart(enabled: bool) -> Path:
    root = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "autostart"
    path = root / "balaji.desktop"
    if enabled:
        root.mkdir(parents=True, exist_ok=True)
        executable = sys.executable.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
        path.write_text(
            f'[Desktop Entry]\nType=Application\nName=Balaji AI\nExec="{executable}" -m balaji start\nTerminal=false\nX-GNOME-Autostart-enabled=true\n'
        )
    else:
        path.unlink(missing_ok=True)
    settings = config.load_settings()
    settings.autostart = enabled
    config.save_settings(settings)
    return path


def service_file(enabled: bool) -> Path:
    root = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "systemd/user"
    path = root / "balaji-scheduler.service"
    if enabled:
        root.mkdir(parents=True, exist_ok=True)
        executable = sys.executable.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
        path.write_text(
            f'[Unit]\nDescription=Balaji local scheduler\nStartLimitIntervalSec=120\nStartLimitBurst=3\n[Service]\nType=simple\nExecStart="{executable}" -m balaji schedule service\nRestart=on-failure\nRestartSec=10\n[Install]\nWantedBy=default.target\n'
        )
    else:
        path.unlink(missing_ok=True)
    return path


def desktop_service_file(enabled: bool) -> Path:
    """Prepare an opt-in foreground service. Installation never enables login startup."""
    root = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "systemd/user"
    path = root / "balaji-desktop.service"
    if not enabled:
        path.unlink(missing_ok=True)
        return path
    root.mkdir(parents=True, exist_ok=True)
    executable = sys.executable.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$")
    path.write_text(f"""[Unit]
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
""")
    return path
