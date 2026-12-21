import tempfile
import wave
from pathlib import Path
from unittest.mock import patch

import pytest

import voice


def test_recording_duration_bounds():
    for seconds in (0, -1, 16):
        with pytest.raises(ValueError):
            voice.hear(seconds)


def test_missing_whisper_files():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        with (
            patch.object(voice, "WHISPER_MODEL", root / "missing.bin"),
            patch.object(voice, "WHISPER_BIN", root / "missing-cli"),
            pytest.raises(voice.VoiceSetupError),
        ):
            voice.transcribe(root / "audio.wav", root / "out")


def test_empty_speech_skips_synthesis():
    with patch.object(voice, "execute") as run:
        voice.speak("  ")
        run.assert_not_called()


def test_convert_pcm_wav_normalizes_audio_without_external_ffmpeg(monkeypatch, tmp_path):
    from balaji.platforms import for_system

    monkeypatch.setattr("balaji.platforms.current", lambda: for_system("Windows"))
    source = tmp_path / "source.wav"
    destination = tmp_path / "normalized.wav"
    with wave.open(str(source), "wb") as audio:
        audio.setnchannels(2)
        audio.setsampwidth(2)
        audio.setframerate(22050)
        audio.writeframes(bytes(22050 * 4))

    voice.convert_audio(source, destination, max_seconds=2)

    with wave.open(str(destination), "rb") as audio:
        assert (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) == (1, 2, 16000)
        assert audio.getnframes() == 16000
