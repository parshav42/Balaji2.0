import json
import time
from contextlib import closing
from dataclasses import replace
from threading import Event, Thread

import anyio
import pytest

from balaji import agent, cli, config, hardware, inference, server, storage, terminal
from balaji.inference_types import (
    Busy,
    Cancellation,
    Cancelled,
    ContextOverflow,
    InferenceTimeout,
    InsufficientResources,
    InvalidResponse,
    ModelUnavailable,
)
from balaji.ollama_client import OllamaProvider
from balaji.ollama_transport import Timeouts
from balaji.resource_manager import active_workload, workload


def events(session="test"):
    return agent.ask_stream("Hello Balaji", session)


def test_provider_stream_and_nonstream_share_local_adapter(loopback):
    provider = inference.get_provider()
    assert provider.health(Cancellation())
    assert len(provider.installed_models(Cancellation())) == 2
    assert provider.resident_models(Cancellation()) == []
    turn = inference.Turn()
    assert turn.generate([{"role": "user", "content": "Hi"}])["content"] == "Hello from stream"
    assert turn.stats.output_tokens == 3
    assert loopback.requests[0][1]["model"] == config.MODEL
    assert loopback.requests[0][1]["options"]["num_ctx"] <= 2048
    assert active_workload() is None


def test_refuse_unsafe_unapproved_load_then_authorized_fallback(loopback, monkeypatch):
    monkeypatch.setattr(config, "MODEL", "qwen3:1.7b")
    loopback.snapshot = replace(loopback.snapshot, available_ram=1700 * hardware.MIB)
    with pytest.raises(InsufficientResources):
        list(events())
    assert loopback.requests == []
    assert storage.history("test") == []
    monkeypatch.setattr(config, "FALLBACK_MODELS", ("qwen3:0.6b",))
    reply = list(events())
    assert reply[0]["type"] == "notice"
    assert "qwen3:0.6b" in reply[0]["text"]
    assert reply[-1]["answer"] == "Hello from stream"
    assert loopback.requests[0][1]["model"] == "qwen3:0.6b"
    assert config.MODEL == "qwen3:1.7b"
    assert len(storage.history("test")) == 2


def test_absent_model_and_invalid_digest_never_reach_generation(loopback, monkeypatch):
    loopback.models = [loopback.models[1]]
    with pytest.raises(ModelUnavailable):
        list(events())
    monkeypatch.setattr(config, "MODEL", "qwen3:1.7b")
    loopback.models[0]["digest"] = "changed"
    with pytest.raises(ModelUnavailable, match="digest"):
        list(events())
    assert not loopback.requests


def test_pre_output_model_failure_allows_only_one_fallback(loopback, monkeypatch):
    monkeypatch.setattr(config, "MODEL", "qwen3:1.7b")
    monkeypatch.setattr(config, "FALLBACK_MODELS", ("qwen3:0.6b",))

    def respond(handler, payload):
        if payload["model"] == "qwen3:1.7b":
            handler.json({"error": "model does not support tools"}, 400)
        else:
            loopback.default_response(handler, payload)

    loopback.respond = respond
    reply = list(events())
    assert [request["model"] for _, request in loopback.requests] == ["qwen3:1.7b", "qwen3:0.6b"]
    assert reply[-1]["type"] == "done"
    assert len(storage.history("test")) == 2

    loopback.requests.clear()
    loopback.respond = lambda handler, _payload: handler.json({"error": "model does not support tools"}, 400)
    with pytest.raises(inference.IncompatibleModel):
        list(events("failed"))
    assert len(loopback.requests) == 2
    assert storage.history("failed") == []


def test_partial_output_blocks_fallback_and_history(loopback, monkeypatch):
    monkeypatch.setattr(config, "MODEL", "qwen3:1.7b")
    monkeypatch.setattr(config, "FALLBACK_MODELS", ("qwen3:0.6b",))
    loopback.respond = lambda handler, _payload: handler.frames(
        [
            b'{"message":{"content":"Partial"},"done":false}\n',
            b'{"error":"out of memory"}\n',
        ]
    )
    with closing(events()) as stream:
        assert next(stream) == {"type": "token", "text": "Partial"}
        with pytest.raises(InsufficientResources):
            next(stream)
    assert len(loopback.requests) == 1
    assert storage.history("test") == []
    assert active_workload() is None


@pytest.mark.parametrize(
    "broken",
    [b"not json\n", b'{"done":false,"message":{"content":42}}\n', b'{"done":true,"done_reason":"length"}\n', b""],
)
def test_split_frames_invalid_or_truncated_stream(loopback, broken):
    loopback.respond = lambda handler, _payload: handler.frames(
        [
            b'{"message":{"content":"Split ',
            b'text"},"done":false}\n',
            broken,
        ]
    )
    with closing(events()) as stream:
        assert next(stream) == {"type": "token", "text": "Split text"}
        with pytest.raises(InvalidResponse):
            next(stream)
    assert storage.history("test") == []
    assert active_workload() is None


def test_context_overflow_prevents_provider_load(loopback, monkeypatch):
    # Phase 3 sends only relevant tool schemas; use a genuinely overflowing context.
    monkeypatch.setattr(config, "CONTEXT_LENGTH", 1024)
    with pytest.raises(ContextOverflow):
        agent.ask("x" * 4000, "overflow")
    assert not loopback.requests
    assert storage.history("overflow") == []


@pytest.mark.parametrize("mid_stream", [False, True])
def test_interrupt_blocked_socket_no_history_and_next_request(loopback, mid_stream):
    waiting, release = Event(), Event()
    received = []
    failures = []
    cancel = Cancellation()

    def slow(handler, _payload):
        handler.start_stream()
        if mid_stream:
            handler.wfile.write(b'{"message":{"content":"Partial"},"done":false}\n')
            handler.wfile.flush()
        waiting.set()
        release.wait(3)

    loopback.respond = slow

    def run():
        try:
            received.extend(agent.ask_stream("Hello Balaji", "stop", cancel=cancel))
        except Cancelled as exc:
            failures.append(exc.code)

    worker = Thread(target=run)
    worker.start()
    try:
        assert waiting.wait(2)
        if mid_stream:
            deadline = time.monotonic() + 2
            while not received and time.monotonic() < deadline:
                time.sleep(0.01)
        with pytest.raises(Busy):
            agent.ask("A concurrent question", "busy")
        started = time.monotonic()
        cancel.cancel()
        worker.join(timeout=1)
        assert not worker.is_alive() and time.monotonic() - started < 1
        assert failures == ["cancelled"]
        assert received == ([{"type": "token", "text": "Partial"}] if mid_stream else [])
        assert storage.history("stop") == []
        assert active_workload() is None
        loopback.respond = loopback.default_response
        assert agent.ask("Next question", "next")["answer"] == "Hello from stream"
    finally:
        cancel.cancel()
        release.set()
        worker.join(timeout=2)


def test_cancelled_before_admission_and_voice_embedding_exclusion(loopback, monkeypatch):
    cancel = Cancellation()
    cancel.cancel()
    with pytest.raises(Cancelled):
        list(agent.ask_stream("Hi", cancel=cancel))
    monkeypatch.setattr(config, "EMBED_MODEL", "qwen3:0.6b")
    with workload("speech synthesis"):
        with pytest.raises(Busy):
            agent.ask("Hi")
        with pytest.raises(Busy):
            inference.embed("query")
    assert not loopback.requests
    assert active_workload() is None
    assert inference.embed("query") == [0.1, 0.2]


@pytest.mark.parametrize("mid_stream", [False, True])
def test_first_and_idle_timeouts_release_slot(loopback, monkeypatch, mid_stream):
    release = Event()
    monkeypatch.setattr(inference, "_provider", OllamaProvider(Timeouts(connect=1, first=0.15, idle=0.15, total=1)))

    def slow(handler, _payload):
        handler.start_stream()
        if mid_stream:
            handler.wfile.write(b'{"message":{"content":"Partial"},"done":false}\n')
            handler.wfile.flush()
        release.wait(3)

    loopback.respond = slow
    try:
        with pytest.raises(InferenceTimeout, match="idle response" if mid_stream else "first response"):
            list(events())
        assert active_workload() is None
        assert storage.history("test") == []
        loopback.respond = loopback.default_response
        assert agent.ask("Next question")["answer"] == "Hello from stream"
    finally:
        release.set()


def test_total_timeout_even_with_progress(loopback, monkeypatch):
    monkeypatch.setattr(inference, "_provider", OllamaProvider(Timeouts(connect=1, first=0.6, idle=0.6, total=0.25)))

    def trickle(handler, _payload):
        handler.start_stream()
        for _ in range(30):
            handler.wfile.write(b'{"message":{"content":"x"},"done":false}\n')
            handler.wfile.flush()
            time.sleep(0.04)

    loopback.respond = trickle
    with pytest.raises(InferenceTimeout, match="total generation"):
        list(events())
    assert active_workload() is None


def test_browser_disconnect_before_first_token(loopback):
    waiting, release = Event(), Event()

    def slow(handler, _payload):
        handler.start_stream()
        waiting.set()
        release.wait(3)

    loopback.respond = slow

    async def disconnect():
        response = server.chat_stream(server.ChatIn(message="Hi", session_id="disconnect"))

        async def send(message):
            if message["type"] == "http.response.body":
                assert not message.get("body")

        async def receive():
            await anyio.to_thread.run_sync(waiting.wait, 2)
            return {"type": "http.disconnect"}

        with anyio.fail_after(2):
            await response({"type": "http", "asgi": {"spec_version": "2.4"}}, receive, send)

    try:
        anyio.run(disconnect)
        assert active_workload() is None
        assert storage.history("disconnect") == []
    finally:
        release.set()


def _tool_frame(description="Study Python"):
    return (
        json.dumps(
            {
                "done": False,
                "message": {
                    "tool_calls": [{"function": {"name": "create_task", "arguments": {"description": description}}}]
                },
            }
        ).encode()
        + b"\n"
    )


def test_tool_action_never_replayed_on_followup_failure(loopback, monkeypatch):
    monkeypatch.setattr(config, "MODEL", "qwen3:1.7b")
    monkeypatch.setattr(config, "FALLBACK_MODELS", ("qwen3:0.6b",))

    def respond(handler, payload):
        if any(message["role"] == "tool" for message in payload["messages"]):
            handler.json({"error": "out of memory"}, 500)
        else:
            handler.frames([_tool_frame(), b'{"done":true}\n'])

    loopback.respond = respond
    with pytest.raises(InsufficientResources):
        list(agent.ask_stream("Create a study task", "action", lambda *_: True))
    assert len(storage.tasks()) == 1
    assert [request["model"] for _, request in loopback.requests] == ["qwen3:1.7b", "qwen3:1.7b"]
    assert storage.history("action") == []


def test_duplicate_tool_call_is_executed_once(loopback):
    approvals = []

    def respond(handler, payload):
        if any(message["role"] == "tool" for message in payload["messages"]):
            handler.frames([b'{"message":{"content":"Task created."},"done":false}\n', b'{"done":true}\n'])
        else:
            handler.frames([_tool_frame(), _tool_frame(), b'{"done":true}\n'])

    loopback.respond = respond

    def approve(*args):
        approvals.append(args)
        return True

    result = list(agent.ask_stream("Create a study task", "action", approve))
    assert len(approvals) == len(storage.tasks()) == 1
    assert result[-1]["answer"] == "Task created."
    assert len(storage.history("action")) == 2


def test_terminal_ctrl_c_returns_to_prompt(monkeypatch, capsys):
    def stream(messages, _tools, **_kwargs):
        if messages[-1]["content"] == "First":
            yield {"content": "Partial"}
            raise KeyboardInterrupt()
        yield {"content": "Recovered"}

    monkeypatch.setattr(inference, "chat_stream", stream)
    questions = iter(["First", "Second", "/exit"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(questions))
    terminal.main()
    output = capsys.readouterr().out
    assert "Generation stopped" in output
    assert output.count("Recovered") == 1
    assert storage.history("terminal") == [
        {"role": "user", "content": "Second"},
        {"role": "assistant", "content": "Recovered"},
    ]


def test_offline_intents_preserve_local_storage_and_keyword_search(monkeypatch):
    from balaji import rag

    storage.add_task("Study resource management")
    storage.add_note("I prefer Python")
    rag.ingest_bytes("manual.txt", b"Balaji uses SQLite for its local tasks.")
    monkeypatch.setattr(config, "EMBED_MODEL", "missing")
    monkeypatch.setattr(inference, "chat", lambda *_a, **_kw: pytest.fail("Unexpected model inference"))
    assert "Study resource management" in agent.ask("Show my tasks")["answer"]
    assert "Python" in agent.ask("Show my saved memories")["answer"]
    assert "manual.txt chunk 1" in agent.ask("Search my documents for SQLite")["answer"]
    assert "Ollama unavailable" in agent.ask("Check system status")["answer"]
    assert agent.ask("What time is it?")["answer"]


def test_offline_cli_and_benchmark_are_actionable(monkeypatch, capsys):
    config.save_settings(config.Settings(setup_complete=True))
    commands = iter(["/tasks", "/search SQLite", "General question", "/exit"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(commands))
    assert cli.main(["chat"]) == 0
    assert "No pending tasks" in capsys.readouterr().out
    assert cli.main(["benchmark"]) == 1
    assert '"code": "service_unavailable"' in capsys.readouterr().out


def test_benchmark_synthetic_report(loopback, capsys):
    assert cli.main(["benchmark"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "completed"
    assert result["generation"]["time_to_first_token_seconds"] >= 0
    assert result["generation"]["tokens_per_second"] == 3
    assert result["balaji_peak_rss_bytes"] > 0


def test_terminal_sigint_interrupts_real_loopback_request(loopback, tmp_path):
    """Exercise SIGINT in a separate interactive Python process with synthetic hardware."""
    import os
    import select
    import signal
    import subprocess
    import sys

    config.save_settings(config.Settings(setup_complete=True))
    waiting, release = Event(), Event()

    def slow(handler, _payload):
        handler.start_stream()
        handler.wfile.write(b'{"message":{"content":"Partial"},"done":false}\n')
        handler.wfile.flush()
        waiting.set()
        release.wait(5)

    loopback.respond = slow
    env = dict(
        os.environ,
        BALAJI_HOME=str(config.DATA_DIR),
        BALAJI_DB=str(config.DB_PATH),
        BALAJI_OLLAMA_URL=config.OLLAMA_URL,
        BALAJI_MODEL=config.MODEL,
    )
    code = (
        "from balaji import cli, hardware; "
        "hardware.resources = lambda: hardware.Resources(4*hardware.GIB,3*hardware.GIB,0,0,5); "
        "raise SystemExit(cli.main(['chat']))"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", code],
        env=env,
        cwd=tmp_path,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    def read_until(marker):
        received = b""
        deadline = time.monotonic() + 4
        while marker not in received and time.monotonic() < deadline:
            if select.select([process.stdout], [], [], 0.1)[0]:
                block = os.read(process.stdout.fileno(), 4096)
                if not block:
                    break
                received += block
        assert marker in received, received.decode(errors="replace")
        return received

    try:
        read_until(b"You: ")
        process.stdin.write(b"First question\n")
        process.stdin.flush()
        assert waiting.wait(3)
        read_until(b"Partial")
        process.send_signal(signal.SIGINT)
        output = read_until(b"You: ")
        assert b"Generation stopped" in output
        assert storage.history("terminal") == []
        loopback.respond = loopback.default_response
        output, _ = process.communicate(b"Second question\n/exit\n", timeout=5)
        assert process.returncode == 0
        assert output.count(b"Hello from stream") == 1
        assert storage.history("terminal") == [
            {"role": "user", "content": "Second question"},
            {"role": "assistant", "content": "Hello from stream"},
        ]
    finally:
        release.set()
        if process.poll() is None:
            process.kill()
            process.wait(timeout=3)


def test_legacy_json_disconnect_cancels_before_reply(loopback):
    waiting, release = Event(), Event()

    def slow(handler, _payload):
        handler.start_stream()
        waiting.set()
        release.wait(4)

    loopback.respond = slow

    async def disconnect():
        body = json.dumps({"messages": [{"role": "user", "content": "Hi"}]}).encode()
        delivered = False

        async def receive():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": body, "more_body": False}
            await anyio.to_thread.run_sync(waiting.wait, 2)
            return {"type": "http.disconnect"}

        async def send(_message):
            pass

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.4"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/chat",
            "raw_path": b"/api/chat",
            "query_string": b"",
            "root_path": "",
            "headers": [(b"host", b"localhost"), (b"content-type", b"application/json")],
            "client": ("127.0.0.1", 12345),
            "server": ("127.0.0.1", 8000),
        }
        with anyio.fail_after(2):
            await server.app(scope, receive, send)

    try:
        anyio.run(disconnect)
        assert active_workload() is None
        assert waiting.is_set()
        loopback.respond = loopback.default_response
        assert agent.ask("Retry")["answer"] == "Hello from stream"
    finally:
        release.set()


def test_benchmark_cancellation_and_recovery(loopback):
    from balaji import benchmark

    release = Event()

    def respond(handler, payload):
        if payload["messages"][-1]["content"] == benchmark.CANCEL_PROMPT:
            handler.start_stream()
            handler.wfile.write(b'{"message":{"content":"One"},"done":false}\n')
            handler.wfile.flush()
            release.wait(4)
        else:
            loopback.default_response(handler, payload)

    loopback.respond = respond
    try:
        result = benchmark.run(measure_cancellation=True)
        assert result["status"] == "completed"
        assert result["cancellation"]["status"] == "client cancelled"
        assert 0 <= result["cancellation"]["cancellation_latency_seconds"] < 1
        assert result["cancellation"]["server_stopped_confirmed"] is False
        assert result["recovery_generation"]["time_to_first_token_seconds"] is not None
        assert active_workload() is None
    finally:
        release.set()


def test_cancellation_before_tool_frame_completes_does_not_execute(loopback):
    waiting, release = Event(), Event()
    cancel = Cancellation()
    failed = []

    def slow(handler, _payload):
        handler.start_stream()
        handler.wfile.write(_tool_frame())
        handler.wfile.flush()
        waiting.set()
        release.wait(3)

    loopback.respond = slow

    def work():
        try:
            list(agent.ask_stream("Create task", "unfinished-tool", lambda *_: True, cancel=cancel))
        except Cancelled:
            failed.append(True)

    worker = Thread(target=work)
    worker.start()
    try:
        assert waiting.wait(2)
        cancel.cancel()
        worker.join(timeout=1)
        assert failed == [True]
        assert storage.tasks() == []
        assert storage.pending_approvals("unfinished-tool") == []
        assert storage.history("unfinished-tool") == []
    finally:
        cancel.cancel()
        release.set()
        worker.join(timeout=2)


def test_provider_rejects_remote_models_and_redirects(loopback, monkeypatch):
    monkeypatch.setenv("http_proxy", "http://192.0.2.1:9999")
    monkeypatch.setenv("no_proxy", "")
    original = loopback.models[0]
    loopback.models[0] = {**original, "remote_model": "cloud-backed"}
    with pytest.raises(ModelUnavailable):
        agent.ask("Hi")
    assert not loopback.requests
    loopback.models[0] = original
    loopback.respond = lambda handler, _payload: handler.json({"error": "redirect"}, 302)
    with pytest.raises(InvalidResponse, match="redirect"):
        agent.ask("Hi")
    assert len(loopback.requests) == 1


def test_fallback_authorization_persists_without_download(monkeypatch, capsys):
    monkeypatch.setattr(inference, "installed_models", lambda: pytest.fail("No discovery needed"))
    assert cli.main(["models", "fallback", "qwen3:0.6b"]) == 0
    assert config.load_settings().fallback_models == ["qwen3:0.6b"]
    assert cli.main(["models", "fallback", "--clear"]) == 0
    assert config.load_settings().fallback_models == []
    assert "Authorized local fallback models" in capsys.readouterr().out


def test_stream_size_limit_keeps_incomplete_answer_out_of_history(loopback, monkeypatch):
    from balaji import ollama_client

    monkeypatch.setattr(ollama_client, "MAX_STREAM_BYTES", 80)
    with closing(events()) as stream:
        assert next(stream)["text"] == "Hello "
        with pytest.raises(InvalidResponse, match="size limit"):
            next(stream)
    assert storage.history("test") == []
    assert active_workload() is None
