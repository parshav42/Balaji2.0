import os
import subprocess
import sys
import wave
from pathlib import Path
from threading import Thread
from types import SimpleNamespace

import pytest

from balaji import config, provision
from balaji.platforms import for_system
from balaji.platforms.windows import WindowsAudio
from balaji.platforms.windows_shortcuts import parse_shortcut


def test_linux_paths_keep_xdg_and_override_precedence(monkeypatch, tmp_path):
    adapter = for_system("Linux")
    data_home = tmp_path / "xdg"
    monkeypatch.setenv("XDG_DATA_HOME", str(data_home))
    assert adapter.paths.data_directory() == data_home / "balaji-ai"

    override = tmp_path / "balaji"
    assert adapter.paths.data_directory(str(override)) == override


def test_linux_desktop_service_restarts_after_crashes_and_has_no_terminal(monkeypatch, tmp_path):
    adapter = for_system("Linux")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))

    entry = adapter.background.autostart(True).read_text()
    service = adapter.background.desktop_service(True).read_text()

    assert "Terminal=false" in entry
    assert "Restart=on-failure" in service
    assert "RestartSec=2" in service


def test_config_uses_platform_paths_for_balaji_home(monkeypatch, tmp_path):
    override = tmp_path / "custom-home"
    monkeypatch.setenv("BALAJI_HOME", str(override))
    assert config.data_directory() == override


def test_windows_adapter_reports_unimplemented_integrations_and_windows_paths(monkeypatch, tmp_path):
    local_app_data = tmp_path / "LocalAppData"
    monkeypatch.setenv("LOCALAPPDATA", str(local_app_data))
    adapter = for_system("Windows")

    assert adapter.capabilities.targeted
    assert adapter.paths.data_directory() == local_app_data / "balaji-ai"
    assert adapter.capabilities.features["desktop_automation"].level == "partial"
    assert adapter.capabilities.features["global_shortcuts"].level == "partial"
    if os.name == "nt":
        assert adapter.desktop.available()
    else:
        assert not adapter.desktop.available()
        assert "Windows desktop session" in adapter.desktop.unavailable_reason()


def test_windows_setup_does_not_require_linux_system_tools(monkeypatch):
    output = []
    monkeypatch.setattr("balaji.provision.platform.system", lambda: "Windows")
    monkeypatch.setattr("balaji.provision.shutil.which", lambda _name: None)
    monkeypatch.setattr("balaji.platforms.windows.WindowsAudio.devices", lambda _self: (True, True))

    missing = provision.system_checks(config.Settings(), output.append)

    assert missing == []
    assert any("Windows audio" in line for line in output)
    assert not any("arecord" in line or "xdg-open" in line for line in output)


def test_unknown_platform_is_not_reported_as_supported():
    adapter = for_system("Plan9")
    assert not adapter.capabilities.targeted
    assert adapter.capabilities.features["desktop_automation"].level == "unsupported"


def test_windows_shortcut_parsing_is_bounded_and_modifier_gated():
    assert parse_shortcut("Ctrl+Alt+Space") == (0x0003, 0x20)
    assert parse_shortcut("Shift+F12") == (0x0004, 0x7B)
    with pytest.raises(ValueError, match="modifier"):
        parse_shortcut("A")
    with pytest.raises(ValueError, match="key"):
        parse_shortcut("Ctrl+Unknown")


def test_windows_audio_adapter_discovers_records_and_streams(monkeypatch, tmp_path):
    from balaji.inference_types import Cancellation

    devices = [
        {"name": "USB microphone", "max_input_channels": 1, "max_output_channels": 0},
        {"name": "Speakers", "max_input_channels": 0, "max_output_channels": 2},
    ]

    class FakeStream:
        def __init__(self, **kwargs):
            self.callback = kwargs.get("callback")

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self, frames):
            return bytes(frames * 2), False

        def start(self):
            self.callback(bytes(2560), 1280, None, None)

        def stop(self):
            return None

        def close(self):
            return None

    sounddevice = SimpleNamespace(
        query_devices=lambda: devices,
        RawInputStream=FakeStream,
        PortAudioError=OSError,
        stop=lambda: None,
    )
    monkeypatch.setattr(WindowsAudio, "_sounddevice", staticmethod(lambda: sounddevice))
    monkeypatch.setattr("balaji.platforms.windows.importlib.util.find_spec", lambda _name: object())
    audio = WindowsAudio()

    assert audio.devices() == (True, True)
    assert audio.device_names("input") == ("0: USB microphone",)
    assert audio.device_names("output") == ("1: Speakers",)
    with pytest.raises(ValueError, match="output audio device"):
        audio._device_index(sounddevice, "0: USB microphone", "output")

    recording_path = tmp_path / "capture.wav"
    audio.record(recording_path, 1, "0: USB microphone")
    with wave.open(str(recording_path), "rb") as recording:
        assert (recording.getnchannels(), recording.getsampwidth(), recording.getframerate()) == (1, 2, 16000)
        assert recording.getnframes() == 16000

    with audio.microphone("0: USB microphone", Cancellation()) as frames:
        assert next(frames) == bytes(2560)


def test_windows_local_ipc_round_trip_is_user_scoped(monkeypatch, tmp_path):
    pytest.importorskip("PySide6.QtNetwork")
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from balaji.platforms import windows_ipc

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication(["test"])
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    with windows_ipc.serve(lambda command: {"command": command}):
        response = []
        code = (
            "import json; from balaji.platforms.windows_ipc import send; "
            "print(json.dumps(send('status')))"
        )
        environment = dict(os.environ)
        source_root = Path(__file__).resolve().parents[2] / "src"
        environment["PYTHONPATH"] = os.pathsep.join(
            item for item in (str(source_root), environment.get("PYTHONPATH", "")) if item
        )

        def client():
            response.append(
                subprocess.run(
                    [sys.executable, "-c", code],
                    check=True,
                    capture_output=True,
                    text=True,
                    env=environment,
                    timeout=5,
                ).stdout.strip()
            )

        worker = Thread(target=client)
        worker.start()
        timer = QTimer()
        timer.setInterval(10)
        timer.timeout.connect(lambda: app.quit() if not worker.is_alive() else None)
        timer.start()
        app.exec()
        worker.join(timeout=1)
        assert response == ['{"command": "status"}']


def test_windows_task_scheduler_registration_is_user_limited(monkeypatch, tmp_path):
    import subprocess

    adapter = for_system("Windows")
    calls = []

    def run(arguments, **kwargs):
        calls.append((arguments, kwargs))
        return subprocess.CompletedProcess(arguments, 0, stdout="", stderr="")

    monkeypatch.setattr("balaji.platforms.windows.subprocess.run", run)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    task = adapter.background.desktop_service(True)

    assert task.is_file()
    assert "/RL" in calls[0][0]
    assert calls[0][0][calls[0][0].index("/RL") + 1] == "LIMITED"
    assert "/RP" not in calls[0][0]
    assert calls[0][0][calls[0][0].index("/SC") + 1] == "ONLOGON"


def test_desktop_supervisor_restarts_crashes_and_exits_cleanly():
    from balaji.desktop_supervisor import supervise

    codes = iter([1, 2, 0])
    delays = []

    class Child:
        def wait(self):
            return next(codes)

    def spawn(_command, **_kwargs):
        return Child()

    assert supervise(["balaji", "desktop"], spawn=spawn, sleep=delays.append) == 0
    assert delays == [1.0, 2.0]


def test_platform_file_lock_excludes_a_competing_process(tmp_path):
    from balaji.platforms.locks import exclusive_file_lock

    lock_path = tmp_path / "shared.lock"
    code = """
import sys
from pathlib import Path
from balaji.platforms.locks import exclusive_file_lock

try:
    with exclusive_file_lock(Path(sys.argv[1])):
        print("acquired")
except BlockingIOError:
    print("blocked")
"""
    environment = dict(os.environ)
    source_root = Path(__file__).resolve().parents[2] / "src"
    environment["PYTHONPATH"] = os.pathsep.join(
        item for item in (str(source_root), environment.get("PYTHONPATH", "")) if item
    )

    with exclusive_file_lock(lock_path):
        result = subprocess.run(
            [sys.executable, "-c", code, str(lock_path)],
            check=True,
            capture_output=True,
            text=True,
            env=environment,
            timeout=5,
        )

    assert result.stdout.strip() == "blocked"
