import os
from contextlib import contextmanager
from dataclasses import replace

import pytest

from balaji import config, hardware, installer, runtime, setup, storage
from balaji.model_registry import catalog, fits_now, recommend


def machine(total=4, available=2):
    return hardware.Hardware(
        "Linux",
        "Linux",
        "x86_64",
        "3.12",
        4,
        2,
        ("avx2",),
        total * hardware.GIB,
        available * hardware.GIB,
        50 * hardware.GIB,
        50 * hardware.GIB,
        (),
        None,
        None,
        None,
        None,
        False,
    )


@pytest.mark.parametrize(
    ("total", "available", "expected"),
    [
        (4, 2, "qwen3:0.6b"),
        (8, 4, "qwen3:1.7b"),
        (16, 10, "qwen3:8b"),
        (32, 20, "qwen3:14b"),
        (64, 40, "qwen3:32b"),
    ],
)
def test_model_adapts_to_memory(total, available, expected):
    spec, fits = recommend(machine(total, available))
    assert spec.name == expected
    assert fits


def test_busy_machine_and_disk_limit():
    spec, fits = recommend(machine(16, 0.4))
    assert spec.name == "qwen3:0.6b"
    assert not fits
    constrained = replace(machine(16, 10), free_model_disk=100)
    spec, fits = recommend(constrained, {"qwen3:1.7b"})
    assert spec.name == "qwen3:1.7b"
    assert fits
    assert fits_now(
        spec, replace(machine(8, 0.4), gpus=(hardware.GPU("GPU", "CUDA", 4 * hardware.GIB, 3 * hardware.GIB),))
    )


def test_real_hardware_report_is_bounded_and_valid():
    report = hardware.detect()
    assert report.total_ram > 0
    assert 0 <= report.available_ram <= report.total_ram
    assert report.logical_cores > 0
    assert report.free_data_disk >= 0


def test_settings_round_trip_and_permissions():
    settings = config.Settings(model="qwen3:1.7b", setup_complete=True, context_length=2048)
    config.save_settings(settings)
    assert config.load_settings() == settings
    if os.name == "posix":
        assert config.SETTINGS_PATH.stat().st_mode & 0o777 == 0o600
        assert config.DATA_DIR.stat().st_mode & 0o777 == 0o700
        assert config.DB_PATH.stat().st_mode & 0o777 == 0o600


def test_corrupt_settings_are_actionable():
    config.private_directory(config.DATA_DIR)
    config.SETTINGS_PATH.write_text("broken")
    with pytest.raises(ValueError, match="Cannot read settings"):
        config.load_settings()


def test_guided_offline_setup_persists_and_restarts(monkeypatch):
    spec = catalog().models[0]
    monkeypatch.setattr(hardware, "detect", machine)
    monkeypatch.setattr(runtime, "is_running", lambda: True)
    monkeypatch.setattr(
        runtime,
        "installed_models",
        lambda: [runtime.InstalledModel(spec.name, spec.download_bytes, spec.manifest_sha256)],
    )

    @contextmanager
    def running(_settings):
        yield True

    monkeypatch.setattr(runtime, "ollama_session", running)
    monkeypatch.setattr(installer, "_open_public", lambda *_a, **_kw: pytest.fail("Offline setup tried networking"))
    answers = iter(["", "n", "n", "y"])  # model, connectivity, inference test, database
    assert setup.run(config.Settings(), lambda _: next(answers), lambda _: None)
    saved = config.load_settings()
    assert saved.setup_complete and saved.model == spec.name
    storage.add_note("Python")
    storage.init_db()
    assert storage.notes()[0]["fact"] == "Python"


def test_declined_model_download_can_finish_limited(monkeypatch):
    monkeypatch.setattr(hardware, "detect", machine)
    monkeypatch.setattr(runtime, "is_running", lambda: True)
    monkeypatch.setattr(runtime, "installed_models", list)

    @contextmanager
    def running(_settings):
        yield True

    monkeypatch.setattr(runtime, "ollama_session", running)
    monkeypatch.setattr(runtime, "pull_model", lambda *_: pytest.fail("Unapproved download"))
    answers = iter(["", "n", "y", "y"])
    assert setup.run(config.Settings(), lambda _: next(answers), lambda _: None)
    assert config.load_settings().setup_complete


def test_interrupted_download_saves_choice_and_retry(monkeypatch):
    monkeypatch.setattr(hardware, "detect", lambda: machine(8, 4))
    monkeypatch.setattr(runtime, "is_running", lambda: True)
    monkeypatch.setattr(runtime, "installed_models", list)
    monkeypatch.setattr(installer, "check_registry_manifest", lambda *_: None)

    @contextmanager
    def running(_settings):
        yield True

    monkeypatch.setattr(runtime, "ollama_session", running)
    monkeypatch.setattr(runtime, "pull_model", lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    answers = iter(["1", "y"])
    with pytest.raises(KeyboardInterrupt):
        setup.run(config.Settings(), lambda _: next(answers), lambda _: None)
    assert config.load_settings().model == "qwen3:0.6b"
    assert not config.load_settings().setup_complete
    # Choosing Enter on retry retains the saved selection, even on an 8 GiB machine.
    monkeypatch.setattr(runtime, "pull_model", lambda *_: None)
    answers = iter(["", "n", "y", "y"])
    assert setup.run(config.load_settings(), lambda _: next(answers), lambda _: None)
    assert config.load_settings().model == "qwen3:0.6b"
