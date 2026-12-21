"""Run a real authenticated Chromium smoke test against the production React build."""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import suppress
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

from balaji import config


def port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def ready(url: str, process: subprocess.Popen) -> None:
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("Test server exited early")
        try:
            if httpx.get(url, timeout=0.5, trust_env=False).is_success:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    raise RuntimeError("Test server did not become ready")


def main() -> None:
    frontend = Path(__file__).resolve().parents[1] / "frontend"
    if not (frontend / "dist/index.html").is_file():
        raise RuntimeError("Run npm run build before testing.")
    with tempfile.TemporaryDirectory(prefix="balaji-frontend-test-") as temporary:
        root = Path(temporary)
        backend_port, preview_port = port(), port()
        backend_url = f"http://127.0.0.1:{backend_port}"
        preview_url = f"http://127.0.0.1:{preview_port}"
        env = dict(
            os.environ, BALAJI_HOME=str(root), BALAJI_OLLAMA_URL="http://127.0.0.1:1", BALAJI_API_URL=backend_url
        )
        env.pop("BALAJI_API_DEV", None)
        (root / "settings.json").write_text(config.Settings(setup_complete=True).model_dump_json())
        processes = []
        try:
            with (root / "backend.log").open("w") as backend_log, (root / "preview.log").open("w") as preview_log:
                backend = subprocess.Popen(
                    [sys.executable, "-m", "balaji", "web", "--port", str(backend_port)],
                    env=env,
                    stdout=backend_log,
                    stderr=backend_log,
                    start_new_session=True,
                )
                processes.append(backend)
                ready(backend_url + "/health", backend)
                preview = subprocess.Popen(
                    ["npm", "run", "preview", "--", "--port", str(preview_port), "--strictPort"],
                    cwd=frontend,
                    env=env,
                    stdout=preview_log,
                    stderr=preview_log,
                    start_new_session=True,
                )
                processes.append(preview)
                ready(preview_url, preview)
                token = (root / "api-token").read_text().strip()
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(
                        headless=True, executable_path=os.environ.get("BALAJI_TEST_CHROMIUM") or None
                    )
                    try:
                        page = browser.new_page()
                        page.set_default_timeout(12000)
                        errors = []
                        page.on("pageerror", lambda exc: errors.append(str(exc)))
                        page.goto(preview_url + "/#balaji-token=" + token)
                        page.get_by_role("button", name="Tools & activity").click()
                        page.get_by_role("heading", name="Registry and permissions").wait_for()
                        page.locator("form.tools-card select").select_option("builtin__get_current_time")
                        page.get_by_role("button", name="Run tool", exact=True).click()
                        page.get_by_role("heading", name="Tool result").wait_for()
                        assert page.locator(".tools-card").last.inner_text()
                        page.locator("form.tools-card select").select_option("builtin__create_task")
                        page.get_by_label("Arguments (JSON)").fill('{"description":"Frontend regression task"}')
                        page.get_by_role("button", name="Run tool", exact=True).click()
                        page.get_by_role("heading", name="Approval requests").wait_for()
                        page.get_by_role("button", name="Approve once").click()
                        page.get_by_text("Created task #1: Frontend regression task", exact=True).wait_for()
                        page.get_by_role("button", name="Chat", exact=True).click()
                        page.get_by_role("textbox", name="Message Balaji").fill("/time")
                        page.get_by_role("button", name="Send message").click()
                        page.locator(".message-assistant .message-text").first.wait_for()
                        assert not errors, errors
                    finally:
                        browser.close()
                print("Authenticated frontend smoke test passed.")
        finally:
            for process in reversed(processes):
                if process.poll() is None:
                    with suppress(ProcessLookupError):
                        os.killpg(process.pid, signal.SIGTERM)
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        with suppress(ProcessLookupError):
                            os.killpg(process.pid, signal.SIGKILL)
                        process.wait()


if __name__ == "__main__":
    main()
