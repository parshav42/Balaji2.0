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


def test_continuous_conversation_handles_followups_and_voice_dismissal(monkeypatch):
    from contextlib import contextmanager

    from balaji import voice_session

    transcripts = iter(
        [
            "Explain local memory.",
            "And how does that relate to context?",
            "That's all.",
        ]
    )
    captured = []

    @contextmanager
    def microphone_fixture(_cancel):
        yield iter([frame(0)] * 2 + [frame(1200)] * 12 + [frame(0)] * 12)

    monkeypatch.setattr(voice_session, "microphone", microphone_fixture)
    monkeypatch.setattr(voice, "transcribe", lambda *_args, **_kwargs: next(transcripts))

    def agent_stream(question, session, **_kwargs):
        captured.append((question, session))
        yield {"type": "done", "answer": f"Answer {len(captured)}"}

    monkeypatch.setattr(agent, "ask_stream", agent_stream)
    session = VoiceSession(lambda _: None, lambda *_: False)
    monkeypatch.setattr(session, "speak", lambda _answer: None)

    assert session.run_conversation(followups=True, inactivity_timeout=30) == "Goodbye."
    assert captured == [
        ("Explain local memory.", "desktop"),
        ("And how does that relate to context?", "desktop"),
    ]
    assert session.dismissed_requested and not session.stop_listening_requested
    assert session.status == VoiceState.IDLE


def test_continuous_conversation_timeout_ends_standby(monkeypatch):
    from balaji import voice_session

    times = iter([10.0, 10.0, 12.0])
    monkeypatch.setattr(voice_session.time, "monotonic", lambda: next(times))
    session = VoiceSession(lambda _: None, lambda *_: False)
    calls = []

    def run(*_args, followup=False, **_kwargs):
        calls.append(followup)
        if followup:
            session.last_transcript = ""
            session.transition(VoiceState.IDLE)
            return ""
        session.transition(VoiceState.THINKING)
        session.transition(VoiceState.SPEAKING)
        session.transition(VoiceState.COMPLETED)
        return "Completed"

    monkeypatch.setattr(session, "run", run)
    assert session.run_conversation(followups=True, inactivity_timeout=1) == "Completed"
    assert calls == [False, True]
    assert session.status == VoiceState.IDLE


def test_stop_listening_is_distinct_from_dismissal(monkeypatch):
    session = VoiceSession(lambda _: None, lambda *_: False)
    replies = []
    monkeypatch.setattr(session, "speak", replies.append)
    assert session.run("Stop listening") == "Listening paused."
    assert session.stop_listening_requested
    assert not session.dismissed_requested
    assert replies == ["Listening paused."]


def test_wake_models_are_optional_independent_and_require_two_scores(monkeypatch):
    from balaji import voice_session

    class Model:
        def __init__(self, phrase):
            self.phrase = phrase

        def reset(self):
            return None

        def predict(self, samples):
            value = int(samples[0])
            active = (self.phrase == "Hey Balaji" and value > 0) or (self.phrase == "Suno" and value < 0)
            return {"wake": 0.9 if active else 0.0}

    monkeypatch.setattr(voice_session.WakeDetector, "_load", staticmethod(lambda path: Model(path.stem)))
    detector = voice_session.WakeDetector(
        {"Hey Balaji": "Hey Balaji.npz", "Suno": "Suno.npz"}, threshold=0.6
    )
    assert not detector.detected(frame(1200))
    assert detector.detected(frame(1200))
    assert detector.last_phrase == "Hey Balaji"

    detector.reset()
    assert not detector.detected(frame(-1200))
    assert detector.detected(frame(-1200))
    assert detector.last_phrase == "Suno"
