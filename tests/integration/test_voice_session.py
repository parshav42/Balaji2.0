from array import array
from contextlib import contextmanager

import pytest

from balaji import agent, voice
from balaji.inference_types import Cancellation, Cancelled
from balaji.voice_session import FRAME_SAMPLES, VoiceSession, VoiceState, capture


def frame(value):
    return array("h", [value] * FRAME_SAMPLES).tobytes()


def test_vad_onset_and_silence():
    samples = [frame(10)] * 10 + [frame(1200)] * 12 + [frame(5)] * 20
    captured = capture(iter(samples), Cancellation(), 15, 350)
    assert 12 * 2560 <= len(captured) < len(b"".join(samples))
    assert capture(iter([frame(5)] * 20), Cancellation(), 2, 350) == b""


def test_voice_session_uses_shared_agent_and_stops(monkeypatch):
    monkeypatch.setattr(voice, "speak", lambda answer, **kwargs: None)
    events = []
    session = VoiceSession(events.append, lambda *_: False)
    assert session.run("/time")
    assert events == [VoiceState.THINKING, VoiceState.SPEAKING, VoiceState.COMPLETED]
    monkeypatch.setattr(agent, "ask_stream", lambda *_a, **_k: (_ for _ in ()).throw(Cancelled()))
    assert "Stopped" in session.run("Synthetic") and session.status == VoiceState.CANCELLED
    session.muted = True
    assert "muted" in session.run() and session.status == VoiceState.MUTED


def test_cancelled_capture():
    cancel = Cancellation()
    cancel.cancel()
    with pytest.raises(Cancelled):
        capture(iter([frame(1000)]), cancel, 5, 350)


def test_silence_is_spoken_and_session_recovers(monkeypatch):
    from balaji import voice_session

    @contextmanager
    def silent_microphone(_cancel):
        yield iter([frame(0)] * 4)

    replies = []
    monkeypatch.setattr(voice_session, "microphone", silent_microphone)
    session = VoiceSession(lambda _: None, lambda _: False)
    monkeypatch.setattr(session, "speak", replies.append)
    assert session.run() == "I couldn't understand. Please repeat."
    assert replies == ["I couldn't understand. Please repeat."]
    assert session.run("/time")


def test_pipeline_failure_is_spoken(monkeypatch):
    from balaji import voice_session

    @contextmanager
    def unavailable_microphone(_cancel):
        raise RuntimeError("Microphone device is unavailable.")
        yield

    replies = []
    monkeypatch.setattr(voice_session, "microphone", unavailable_microphone)
    session = VoiceSession(lambda _: None, lambda _: False)
    monkeypatch.setattr(session, "speak", replies.append)
    assert session.run() == "Microphone device is unavailable."
    assert replies == ["Microphone device is unavailable."]
