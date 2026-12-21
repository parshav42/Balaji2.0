import importlib.util
from pathlib import Path

import pytest

from balaji import config, storage, workflows
from balaji.capabilities import load, scopedfs
from balaji.capabilities.browser import allowed, approve_origin
from balaji.mcp import dispatcher, state


def test_document_creation_and_task_workbook(tmp_path):
    pytest.importorskip("openpyxl")
    from openpyxl import load_workbook

    load()
    root = tmp_path / "outputs"
    root.mkdir()
    scopedfs.approve_root(str(root))
    storage.add_task("Study Linux")
    path = root / "tasks.xlsx"
    result = dispatcher.invoke(
        "documents__generate", {"path": str(path), "tasks": True}, state.local_caller(), approval=lambda *_: True
    )
    assert result.ok and result.verification == "verified"
    book = load_workbook(path, read_only=True)
    assert list(book.active.values)[1][1] == "Study Linux"
    book.close()
    assert not dispatcher.invoke(
        "documents__generate", {"path": str(path), "tasks": True}, state.local_caller(), approval=lambda *_: True
    ).ok


def test_workflow_verified_steps_and_approval(tmp_path):
    load()
    root = tmp_path / "work"
    root.mkdir()
    scopedfs.approve_root(str(root))
    file = root / "hello.txt"
    workflows.register(
        {
            "name": "make",
            "steps": [
                {"tool": "files__create_file", "arguments": {"path": str(file), "content": "hello"}},
                {"tool": "files__read_file", "arguments": {"path": str(file)}},
            ],
        }
    )
    assert not workflows.run("make", {}, state.local_caller(), automatic=True).ok
    assert not file.exists()
    assert workflows.run("make", {}, state.local_caller(), approval=lambda *_: True).ok
    assert file.read_text() == "hello"


def test_browser_origin_policy():
    assert not allowed("https://example.test")
    approve_origin("https://example.test")
    assert not allowed("https://example.test")
    settings = config.load_settings()
    settings.network_mode = "online"
    config.save_settings(settings)
    assert allowed("https://example.test/path")
    assert not allowed("https://example.test.evil/path") and not allowed("file:///etc/passwd")
    with pytest.raises(ValueError):
        approve_origin("http://example.test")


@pytest.mark.skipif(importlib.util.find_spec("playwright") is None, reason="optional browser dependency")
def test_local_browser_request(tmp_path):
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    from balaji.capabilities.browser import browser

    paths = list(
        Path.home().glob(
            ".cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"
        )
    )
    if not paths:
        pytest.skip("local Chromium binary unavailable")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<title>Local fixture</title><p>Local page</p><input aria-label='Search'>")

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}"
    approve_origin(url)
    settings = config.load_settings()
    settings.network_mode = "online"
    settings.browser_headless = True
    settings.browser_executable = str(paths[0])
    config.save_settings(settings)
    load()
    caller = state.local_caller("browser-test")
    try:
        result = dispatcher.invoke("browser__open", {"url": url}, caller, approval=lambda *_: True)
        assert result.ok, result.text
        result = dispatcher.invoke("browser__read", {}, caller, approval=lambda *_: True)
        assert result.ok and "Local page" in result.text
        result = dispatcher.invoke(
            "browser__fill", {"role": "textbox", "name": "Search", "value": "Hello"}, caller, approval=lambda *_: True
        )
        assert result.ok
        assert not dispatcher.invoke(
            "browser__open", {"url": "https://example.invalid"}, caller, approval=lambda *_: True
        ).ok
    finally:
        browser.close()
        server.shutdown()
        server.server_close()
