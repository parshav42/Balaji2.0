import json

from balaji import cli, config


def test_followups_and_private_report(tmp_path, capsys):
    assert (
        cli.main(
            [
                "voice-config",
                "--continuous",
                "on",
                "--timeout",
                "15",
                "--microphone",
                "secret-device",
                "--whisper-model",
                str(tmp_path),
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert cli.main(["test-report"]) == 0
    raw = capsys.readouterr().out
    report = json.loads(raw)
    assert report["continuous"] and report["timeout"] == 15 and not report["wake_enabled"]
    assert "secret-device" not in raw and str(tmp_path) not in raw
    assert cli.main(["voice-config", "--continuous", "off"]) == 0
    assert not config.load_settings().continuous_listening_consent
    assert cli.main(["voice-config", "--timeout", "301"]) != 0
    assert config.load_settings().conversation_timeout == 15


def test_report_handles_invalid_profile(capsys):
    config.save_settings(config.Settings())
    config.SETTINGS_PATH.write_text("private-invalid-settings")
    assert cli.main(["test-report"]) == 0
    output = capsys.readouterr()
    assert json.loads(output.out)["settings"] == "unreadable"
    assert not output.err and "private" not in output.out


def test_map_replaces_legacy_and_disarms(tmp_path):
    config.save_settings(config.Settings(wake_model="old", wake_enabled=True, voice_barge_in=True))
    args = ["voice-config"]
    models = {}
    for phrase in ("Hey Balaji", "Balaji", "Suno"):
        model = tmp_path / (phrase + ".npz")
        model.touch()
        models[phrase] = str(model)
        args.extend(["--wake-map", phrase, str(model)])
    assert cli.main(args) == 0
    settings = config.load_settings()
    assert settings.wake_models == models
    assert not settings.wake_model and not settings.wake_enabled and not settings.voice_barge_in
    assert cli.main([*args, "--wake", "on"]) != 0
    assert cli.main([*args, *args[-3:]]) != 0
    assert not config.load_settings().wake_enabled
