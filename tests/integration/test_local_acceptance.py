import os
import shutil
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from balaji import config, intents, storage, voice
from balaji.capabilities import linux, load, scopedfs
from balaji.inference_types import Cancellation
from balaji.mcp import dispatcher, state
from balaji.voice_session import microphone


def test_microphone_mute(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: "wpctl")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess([], 0, "Volume: 0.44 [MUTED]"))
    assert not voice.input_muted("hw:1")
    with pytest.raises(voice.VoiceSetupError, match="muted"), microphone(Cancellation()):
        pytest.fail("Muted microphone was opened")


def test_launch_confidence():
    def check(text, scores):
        return voice.confident_transcript(
            {
                "transcription": [
                    {
                        "text": text,
                        "tokens": [{"p": p, "text": word} for p, word in zip(scores, text.split(), strict=True)],
                    }
                ]
            }
        )

    assert check("Open Calculator.", [0.484, 0.574])
    assert check("Open Brave.", [0.374, 0.952])
    assert not check("Open Calculator.", [0.172, 0.862])
    assert not check("Open cloud.", [0.484, 0.574])


def test_application_workflow(monkeypatch, tmp_path):
    entry = tmp_path / "brave-browser.desktop"
    entry.write_text("sample")
    app = {"name": "Brave Web Browser", "id": entry.name, "path": str(entry)}
    config.save_settings(config.Settings(application_aliases={"work browser": entry.name}))
    monkeypatch.setattr(linux, "applications", lambda: [app])
    calls = []
    monkeypatch.setattr(linux, "launch_command", lambda a, c: calls.append(a))
    monkeypatch.setattr(linux, "bridge", lambda *a: {"windows": ["Brave Browser"]})
    assert not intents.route("open the cloud", approval=lambda *_: pytest.fail("unresolved target")).ok

    def approve(_, args):
        assert args == {"application": entry.name}
        return True

    assert intents.route("Could you please open my work browser?", approval=approve).verification == "verified"
    storage.init_db()
    assert intents.route("Open Brave", approval=lambda *_: pytest.fail("installed app launch needs no prompt")).ok
    assert len(calls) == 1
    entry.write_text("new version")
    assert intents.route("Open Brave", approval=lambda *_: pytest.fail("installed app launch needs no prompt")).ok
    assert len(calls) == 2
    monkeypatch.setattr(linux, "bridge", lambda *a: {"windows": ["Brave Browser news - Firefox"]})
    assert not linux.showing({"application": entry.name, "name": app["name"]}, Cancellation())


def call(tool, args, allow=True):
    return dispatcher.invoke(tool, args, state.local_caller("local-test"), approval=lambda *_: allow)


def test_local_documents(tmp_path):
    pytest.importorskip("pptx")
    from pptx import Presentation
    from pypdf import PdfReader

    load()
    scopedfs.approve_root(str(tmp_path))
    for file in ["one.pdf", "two.pdf", "test.pptx", "note.txt", "book.xlsx"]:
        result = call(
            "documents__generate",
            {"path": str(tmp_path / file), "content": "Alpha\nBody\n---\nBeta\nOther", "rows": [["Item"], ["Check"]]},
        )
        assert result.verification == "verified", result
    assert len(Presentation(str(tmp_path / "test.pptx")).slides) == 2
    args = {"sources": [str(tmp_path / name) for name in ["one.pdf", "two.pdf"]], "path": str(tmp_path / "both.pdf")}
    assert not call("documents__merge_pdfs", args, False).ok
    assert not (tmp_path / "both.pdf").exists()
    result = call("documents__merge_pdfs", args)
    assert result.verification == "verified", result
    assert len(PdfReader(args["path"]).pages) == 2
    assert not call("documents__merge_pdfs", args).ok


@pytest.mark.skipif(os.getenv("BALAJI_BROWSER_TEST") != "1", reason="requires provisioned Chromium")
def test_browser_controls():
    from balaji.capabilities.browser import browser

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"""<title>Fixture</title><button hidden>Hidden</button>
                <button onclick="this.innerText='Done'">Next</button><input aria-label="City" value="Private">""")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    config.save_settings(
        config.Settings(
            network_mode="online",
            browser_executable=os.getenv("BALAJI_TEST_CHROMIUM", ""),
            browser_headless=True,
            browser_origins=[url],
        )
    )
    load()
    try:
        opened = call("browser__open", {"url": url})
        assert opened.verification == "verified", opened
        assert call("browser__title", {}).text == "Fixture"

        def controls():
            result = call("browser__inspect", {})
            assert result.ok and "Private" not in result.text and "Hidden" not in result.text, result
            return [{k: v for k, v in e.items() if k in {"id", "name", "role"}} for e in result.data["elements"]]

        first = controls()
        second = controls()
        assert not call("browser__click", first[0]).ok
        assert not call("browser__click", second[0], False).ok
        assert call("browser__click", second[0]).verification == "verified"
        assert controls()[0]["name"] == "Done"
    finally:
        browser.close()
        server.shutdown()
        server.server_close()


def test_document_voice_routes(tmp_path):
    pytest.importorskip("pptx")
    scopedfs.approve_root(str(tmp_path))
    assert intents.route("Create a text document with Sample", approval=lambda *_: True).ok
    assert (tmp_path / "note.txt").read_text() == "Sample"
    assert intents.route("Create a PowerPoint about Orbits", approval=lambda *_: True).verification == "verified"
    assert not intents.route("Merge PDFs a.pdf and b.pdf", approval=lambda *_: False).ok
    assert not (tmp_path / "merged.pdf").exists()


def test_named_task_stops_after_denial():
    assert not intents.route("Can you add a task called sample meeting?", approval=lambda *_: False).ok
    assert not storage.tasks(True)
