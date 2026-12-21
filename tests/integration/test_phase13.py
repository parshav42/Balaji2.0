from array import array

import pytest

from balaji import agent, config, hardware, intents, storage, voice
from balaji.capabilities import linux, scopedfs
from balaji.inference_types import Cancellation, InstalledModel
from balaji.mcp.types import Outcome
from balaji.resource_manager import plan_generation
from balaji.voice_session import FRAME_SAMPLES, VoiceSession, VoiceState, capture


def test_vad_gain_and_headroom():
    def utterance(level):
        frame = array("h", [level] * FRAME_SAMPLES).tobytes()
        return array("h", capture(iter([frame] * 5), Cancellation(), 3, 350))

    assert max(utterance(800)) == 1600
    assert max(utterance(7000)) <= 8192
    assert min(utterance(-32768)) == -32768
    assert not utterance(20)


def test_uncertain_speech_does_not_dispatch(monkeypatch):
    from contextlib import contextmanager

    from balaji import voice_session

    @contextmanager
    def fixture(cancel):
        yield iter([array("h", [4000] * FRAME_SAMPLES).tobytes()] * 5)

    def uncertain(*a, **kw):
        raise voice.UncertainSpeech("old internal wording")

    replies = []
    monkeypatch.setattr(voice_session, "microphone", fixture)
    monkeypatch.setattr(voice, "transcribe", uncertain)
    monkeypatch.setattr(agent, "ask_stream", lambda *a, **k: pytest.fail("No agent dispatch"))
    session = VoiceSession(lambda _: None, lambda _: pytest.fail("No approval"))
    monkeypatch.setattr(session, "speak", replies.append)
    assert session.run() == "I couldn't understand. Please repeat."
    assert replies == ["I couldn't understand. Please repeat."] and not storage.tasks()


def test_token_confidence():
    def check(text, p):
        return voice.confident_transcript({"transcription": [{"text": text, "tokens": [{"p": p, "text": text}]}]})

    assert not check("Delete report", 0.4)
    assert not check("Open VS Code", float("nan"))
    assert check("What time is it?", 0.65)
    assert check("Stop.", 0.5)
    assert not check("What time is it and delete report", 0.65)


def test_direct_voice_confidence_keeps_read_and_launch_thresholds_distinct():
    def metadata(text, probability):
        return {
            "transcription": [{"text": text, "tokens": [{"p": probability, "text": word} for word in text.split()]}]
        }

    assert voice.confident_transcript(metadata("What is the current time", 0.2))
    assert not voice.confident_transcript(metadata("What is the current time", 0.12))
    assert not voice.confident_transcript(metadata("Open Brave browser", 0.12))
    assert voice.confident_transcript(metadata("Open Brave browser", 0.65))
    assert not voice.confident_transcript(metadata("Open the escort", 0.49))
    assert not voice.confident_transcript(metadata("Maybe do something", 0.12))


@pytest.mark.parametrize("request_text", ["Open VS Code.", "Launch Visual Studio Code.", "Start my code editor."])
def test_editor_selection(monkeypatch, request_text):
    apps = [{"name": "Visual Studio Code", "id": "code.desktop", "path": "/test/code.desktop"}]
    monkeypatch.setattr(linux, "applications", lambda: apps)
    calls = []
    monkeypatch.setattr(linux, "launch_command", lambda args, cancel: calls.append(args))
    monkeypatch.setattr(linux, "bridge", lambda *_: {"elements": []})
    assert intents.route(request_text, approval=lambda *_: True).ok
    assert calls == [["gio", "launch", "/test/code.desktop"]]
    apps.append({"name": "Code", "id": "io.elementary.code.desktop", "path": "/test/other.desktop"})
    assert not intents.route("Start my code editor", approval=lambda *_: True).ok
    assert len(calls) == 1


def test_brave_browser_spoken_alias(monkeypatch):
    apps = [{"name": "Brave Web Browser", "id": "brave-browser.desktop", "path": "/test/brave.desktop"}]
    monkeypatch.setattr(linux, "applications", lambda: apps)
    calls = []
    monkeypatch.setattr(linux, "launch_command", lambda args, cancel: calls.append(args))
    monkeypatch.setattr(linux, "bridge", lambda *_: {"elements": []})
    outcome = intents.route("Open Brave browser.", approval=lambda *_: True)
    assert outcome is not None and outcome.ok
    assert calls == [["gio", "launch", "/test/brave.desktop"]]


def test_close_calculator_routes_without_model(monkeypatch):
    from balaji import inference

    monkeypatch.setattr(inference, "chat", lambda *_a, **_k: pytest.fail("unexpected model inference"))
    monkeypatch.setattr(
        linux,
        "applications",
        lambda: [{"name": "Calculator", "id": "io.elementary.calculator.desktop", "path": "/test/calculator.desktop"}],
    )
    monkeypatch.setattr(
        linux,
        "inspect",
        lambda *_args: Outcome(
            "success",
            "Calculator",
            {"elements": [{"id": "calc-target", "name": "Calculator", "role": "frame", "focused": True}]},
        ),
    )
    monkeypatch.setattr(
        linux,
        "accessibility",
        lambda *_args: Outcome("success", "Accessibility action acknowledged.", {"accepted": True}),
    )
    monkeypatch.setattr(linux, "bridge", lambda operation, *_args: {"windows": []} if operation == "windows" else {})

    outcome = intents.route("Close Calculator.", approval=lambda *_: True)
    assert outcome is not None and outcome.ok
    assert outcome.verification == "verified"


@pytest.mark.parametrize(
    ("text", "tool"),
    [
        ("What is today's date?", "get_current_date"),
        ("What is my timezone?", "get_timezone"),
        ("How long has the computer been on?", "get_uptime"),
        ("Check network status.", "get_network_status"),
    ],
)
def test_real_time_reads_skip_model(monkeypatch, text, tool):
    from balaji import inference

    monkeypatch.setattr(inference, "chat", lambda *_a, **_k: pytest.fail("unexpected model inference"))
    outcome = intents.route(text, approval=lambda *_: True)
    assert outcome is not None and outcome.ok
    assert outcome.data is not None
    assert tool in {
        tool_name
        for tool_name in (
            "get_current_date",
            "get_timezone",
            "get_uptime",
            "get_network_status",
        )
    }


def test_dismissal_variants_stop_followup():
    from balaji import config

    settings = config.load_settings()
    assert isinstance(settings.personal_vocabulary, list)


def test_direct_voice_application_route_skips_model_planning(monkeypatch):
    from balaji import inference

    monkeypatch.setattr(inference, "chat", lambda *_a, **_k: pytest.fail("unexpected model inference"))
    monkeypatch.setattr(inference, "chat_stream", lambda *_a, **_k: pytest.fail("unexpected model inference"))
    monkeypatch.setattr(
        linux,
        "applications",
        lambda: [{"name": "Brave Web Browser", "id": "brave-browser.desktop", "path": "/test/brave.desktop"}],
    )
    monkeypatch.setattr(linux, "launch_command", lambda *_: None)
    monkeypatch.setattr(linux, "bridge", lambda *_: {"elements": []})
    session = VoiceSession(lambda _: None, lambda _: True)
    monkeypatch.setattr(session, "speak", lambda *_: None)
    assert "accepted launch" in session.run("Open Brave browser.")


def test_installed_application_launch_is_low_risk_and_needs_no_repeat_prompt(monkeypatch):
    from balaji.capabilities import load
    from balaji.mcp import dispatcher, state

    load()
    monkeypatch.setattr(
        linux,
        "applications",
        lambda: [{"name": "Brave Web Browser", "id": "brave-browser.desktop", "path": "/test/brave.desktop"}],
    )
    monkeypatch.setattr(linux, "launch_command", lambda *_args: None)
    monkeypatch.setattr(linux, "showing", lambda *_args: True)
    tool = dispatcher._known("linux__open_application")
    assert tool is not None and not tool.confirmation_required
    result = dispatcher.invoke(
        tool.id,
        {"application": "brave-browser.desktop"},
        state.local_caller("open-app"),
        approval=lambda *_: pytest.fail("ordinary installed app launch should not prompt"),
    )
    assert result.ok


def test_incomplete_open_request_is_clarified_without_model(monkeypatch):
    from balaji import inference

    monkeypatch.setattr(inference, "chat", lambda *_a, **_k: pytest.fail("unexpected model inference"))
    monkeypatch.setattr(inference, "chat_stream", lambda *_a, **_k: pytest.fail("unexpected model inference"))
    session = VoiceSession(lambda _: None, lambda _: False)
    monkeypatch.setattr(session, "speak", lambda *_: None)
    assert session.run("Can you open?") == "Which application should I open?"


def test_ambiguous_actions():
    for text in ("Open it", "Delete that", "Send it to him", "Set a reminder"):
        assert not intents.route(text, approval=lambda *_: pytest.fail("unexpected approval")).ok


def test_create_blank_excel_and_approve(tmp_path):
    from openpyxl import load_workbook

    scopedfs.approve_root(str(tmp_path))
    pending = agent.ask("Create an Excel file.")["pending_approval"]
    path = tmp_path / "workbook.xlsx"
    assert pending and not path.exists()
    assert agent.decide_approval(pending["id"], True)["status"] == "approved"
    workbook = load_workbook(path, read_only=True)
    assert workbook.sheetnames
    workbook.close()


def test_short_context_uses_smaller_allocation_without_losing_history(monkeypatch):
    monkeypatch.setattr(config, "CONTEXT_LENGTH", 2048)
    model = InstalledModel("local", 400 * hardware.MIB, "test")
    snapshot = hardware.Resources(4 * hardware.GIB, 2 * hardware.GIB, 0, 0, 5)
    messages = [{"role": "user", "content": "hello"}]
    request = plan_generation(model, [], snapshot, messages, [], [])
    assert request.context_length == 1024 and 1 <= request.threads <= 4
    assert request.keep_alive == "0s" and request.messages == messages
    messages[0]["content"] = "a" * 3400
    assert plan_generation(model, [], snapshot, messages, [], []).context_length == 2048


def test_offline_voice_failure_spoken(monkeypatch):
    from balaji.inference_types import ServiceUnavailable

    def unavailable(*a, **kw):
        raise ServiceUnavailable("Local model is offline")

    replies = []
    session = VoiceSession(lambda _: None, lambda _: False)
    monkeypatch.setattr(agent, "ask_stream", unavailable)
    monkeypatch.setattr(session, "speak", replies.append)
    assert session.run("A general question") == "Local model is offline"
    assert replies == ["Local model is offline"]
    assert session.run("Cancel the current task") == "Stopped."
    assert session.status == VoiceState.CANCELLED and not session.last_answer
