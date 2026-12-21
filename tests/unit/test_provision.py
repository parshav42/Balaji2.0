import hashlib
import io

import pytest

from balaji import config, installer, provision, runtime, setup, voice
from balaji.model_registry import catalog


def test_verified_download_resumes_and_reuses(tmp_path, monkeypatch):
    path = tmp_path / "local.bin"
    digest = hashlib.sha256(b"abc").hexdigest()
    item = installer.Release("fixture", "https://huggingface.co/model", 3, digest)
    partial = tmp_path / f".{digest}.part"
    partial.write_bytes(b"a")

    class Response(io.BytesIO):
        status = 206

        def __init__(self, data):
            super().__init__(data)
            self.headers = {"Content-Range": "bytes 1-2/3"}

    def request(url, headers):
        assert url == item.url and headers == {"Range": "bytes=1-"}
        return Response(b"bc")

    monkeypatch.setattr(installer, "_open_public", request)
    events = []
    provision.fetch(path, item, events.append)
    assert events == ["fixture 100%"] and path.read_bytes() == b"abc" and not partial.exists()
    monkeypatch.setattr(installer, "_open_public", lambda *_: pytest.fail("unexpected network"))
    provision.fetch(path, item, events.append)
    path.write_bytes(b"xyz")
    with pytest.raises(installer.InstallError, match="Checksum"):
        provision.fetch(path, item, events.append)
    assert path.read_bytes() == b"xyz"


@pytest.mark.parametrize("restricted, approve", [(True, True), (False, False), (False, True)])
def test_setup_approval(monkeypatch, tmp_path, restricted, approve):
    monkeypatch.setattr(voice, "WHISPER_MODEL", tmp_path / "ggml-tiny.en.bin")
    monkeypatch.setattr(voice, "VOICE_DIR", tmp_path / "voices")
    monkeypatch.setattr(voice, "PIPER_VOICE", "en_US-ljspeech-medium")
    monkeypatch.delenv("BALAJI_WHISPER_MODEL", raising=False)
    monkeypatch.setattr(runtime, "is_running", lambda: True)
    monkeypatch.setattr(runtime, "installed_models", list)
    monkeypatch.setattr(installer, "_open_public", lambda *_: pytest.fail("unexpected network"))
    monkeypatch.setattr(installer, "check_registry_manifest", lambda *_: None)
    calls = []
    monkeypatch.setattr(runtime, "pull_model", lambda spec, _: calls.append(spec.name))
    monkeypatch.setattr(provision, "fetch", lambda path, *_: calls.append(path.name))
    questions = []
    output = []

    def prompt(message):
        questions.append(message)
        if len(questions) == 1:
            return "1"
        assert "MIT" in " ".join(output) and "free disk" in " ".join(output)
        return "y" if approve else "n"

    assert setup.run(config.Settings(network_mode="restricted" if restricted else "offline"), prompt, output.append)
    assert len(questions) == 2
    assert calls == (
        [catalog().models[0].name, "ggml-tiny.en.bin", *voice.REVIEWED_PIPER_DIGESTS]
        if approve and not restricted
        else []
    )
    assert config.load_settings().whisper_model == str(config.DATA_DIR / "models" / "ggml-tiny.en.bin")
