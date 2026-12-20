"""Bounded Playwright provider with explicit origin policy and dedicated profile."""
from __future__ import annotations

import atexit
import logging
from concurrent.futures import Future, TimeoutError
from pathlib import Path
from queue import Empty, Queue
from threading import Lock, Thread
from typing import Any
from urllib.parse import quote_plus, urlsplit

import httpx

from balaji import config
from balaji.inference_types import Cancellation, Cancelled
from balaji.mcp.sdk import register_native
from balaji.mcp.types import Outcome
from balaji.tools import SECRET_RE

from . import scopedfs

logger = logging.getLogger(__name__)


def origin(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.username or parsed.password or not parsed.hostname or parsed.scheme not in {"https", "http"}:
        raise ValueError("Only authorized HTTP(S) origins are supported")
    if parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Plain HTTP is restricted to loopback fixtures")
    host = parsed.hostname.lower()
    host = f"[{host}]" if ":" in host else host
    port = parsed.port
    return f"{parsed.scheme}://{host}" + (f":{port}" if port and port != (443 if parsed.scheme == "https" else 80) else "")


def allowed(url: str) -> bool:
    try:
        settings = config.load_settings()
        return settings.network_mode == "online" and origin(url) in settings.browser_origins
    except ValueError:
        return False


def approve_origin(value: str) -> str:
    approved = origin(value)
    settings = config.load_settings()
    if approved not in settings.browser_origins:
        settings.browser_origins.append(approved)
        config.save_settings(settings)
    return approved


class Browser:
    """Playwright lives on one worker thread and closes when idle."""
    def __init__(self) -> None:
        self.queue: Queue = Queue(maxsize=1)
        self.lock = Lock()
        self.thread: Thread | None = None
        self.context: Any = None
        self.page: Any = None
        self.playwright: Any = None
        self.current_cancel: Cancellation | None = None

    def route(self, route) -> None:
        if self.current_cancel and self.current_cancel.cancelled or not allowed(route.request.url):
            route.abort()
            return
        try:
            request = route.request
            headers = {key: value for key, value in request.all_headers().items()
                       if key.lower() not in {"host", "connection", "content-length", "accept-encoding"}}
            body = request.post_data_buffer
            if body and len(body) > scopedfs.MAX_BYTES:
                route.abort()
                return
            with (httpx.Client(trust_env=False, follow_redirects=False, timeout=6) as peer,
                  peer.stream(request.method, request.url, headers=headers, content=body) as response):
                if 300 <= response.status_code < 400:
                    route.abort()
                    return
                chunks = bytearray()
                for chunk in response.iter_bytes():
                    chunks.extend(chunk)
                    if len(chunks) > 8 * 1024 * 1024:
                        route.abort()
                        return
                output_headers = {key: value for key, value in response.headers.items()
                                  if key.lower() not in {"content-length", "content-encoding", "transfer-encoding", "connection"}}
                route.fulfill(status=response.status_code, headers=output_headers, body=bytes(chunks))
        except Exception:  # noqa: BLE001 - peer errors contain untrusted content
            route.abort()

    def start(self) -> None:
        if self.context is not None:
            return
        from playwright.sync_api import sync_playwright

        settings = config.load_settings()
        profile = config.DATA_DIR / "browser-profile"
        config.private_directory(profile)
        self.playwright = sync_playwright().start()
        options: dict[str, Any] = {"headless": settings.browser_headless, "service_workers": "block", "accept_downloads": False,
                                  "args": ["--disable-background-networking", "--disable-sync", "--disable-component-update", "--no-first-run"]}
        if settings.browser_executable:
            options["executable_path"] = settings.browser_executable
        try:
            self.context = self.playwright.chromium.launch_persistent_context(str(profile), **options)
            self.context.set_default_timeout(5000)
            self.context.set_default_navigation_timeout(7000)
            self.context.route("**/*", self.route)
            # WebSocket traffic cannot be controlled by HTTP routing.
            self.context.route_web_socket("**/*", lambda peer: peer.close())
            self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
        except BaseException:
            self.cleanup()
            raise

    def cleanup(self) -> None:
        try:
            if self.context is not None:
                self.context.close()
        except Exception:  # noqa: BLE001 - already-closed browser/driver
            logger.debug("Browser context close did not complete")
        finally:
            self.context = None
            self.page = None
            if self.playwright is not None:
                try:
                    self.playwright.stop()
                except Exception:  # noqa: BLE001 - already-closed driver
                    logger.debug("Browser driver shutdown did not complete")
                finally:
                    self.playwright = None

    def perform(self, op: str, args: dict, cancel: Cancellation) -> Outcome:
        cancel.check()
        if config.load_settings().network_mode != "online":
            return Outcome("denied", "Browser network policy is offline.")
        if op == "close":
            self.cleanup()
            return Outcome("success", "Dedicated browser closed.")
        self.start()
        page = self.page
        if op == "download":
            url = args["url"]
            if not allowed(url):
                return Outcome("denied", "Approve the exact download origin first.")
            with (httpx.Client(trust_env=False, follow_redirects=False, timeout=8) as peer,
                  peer.stream("GET", url) as response):
                if response.status_code != 200:
                    return Outcome("failure", "Download failed or redirected.")
                downloaded = bytearray()
                for chunk in response.iter_bytes():
                    cancel.check()
                    downloaded.extend(chunk)
                    if len(downloaded) > scopedfs.MAX_BYTES:
                        return Outcome("failure", "Download exceeds the local file limit.")
            cancel.check()
            scopedfs.create_bytes(args["path"], bytes(downloaded))
            return Outcome("success", f"Downloaded to {args['path']}.")
        if op in {"open", "new_tab", "search"}:
            if op == "search":
                template = config.load_settings().browser_search_url
                if "{query}" not in template:
                    return Outcome("failure", "Configure an approved search endpoint with browser-config search first.")
                url = template.replace("{query}", quote_plus(args["query"]))
            else:
                url = args["url"]
            if not allowed(url):
                return Outcome("denied", "Approve the exact browser origin first.")
            if op == "new_tab":
                self.page = page = self.context.new_page()
            response = page.goto(url, wait_until="domcontentloaded")
            if not response or response.status >= 400 or not allowed(page.url):
                return Outcome("failure", "Navigation failed or was blocked by network policy.")
            if op == "search":
                return self.perform("read", {}, cancel)
            return Outcome("success", f"Opened {page.url} ({page.title()}).", {"url": page.url, "status": response.status})
        if op == "tabs":
            return Outcome("success", "Browser tabs: " + "\n".join(f"{i}: {p.url}" for i,p in enumerate(self.context.pages)),
                           {"tabs": [p.url for p in self.context.pages]})
        if op == "switch_tab":
            index = args["index"]
            if index >= len(self.context.pages):
                return Outcome("failure", "Tab unavailable.")
            self.page = self.context.pages[index]
            self.page.bring_to_front()
            return Outcome("success", f"Selected tab {index}.")
        if op == "close_tab":
            page.close()
            self.page = self.context.pages[-1] if self.context.pages else self.context.new_page()
            return Outcome("success", "Tab closed.")
        if not allowed(page.url):
            return Outcome("denied", "Open an approved browser page first.")
        if op == "location":
            return Outcome("success", page.url, {"url": page.url})
        if op == "read":
            data = {"url": page.url, "title": page.title(), "text": page.locator("body").inner_text()[:14000],
                    "links": page.locator("a[href]").evaluate_all("els => els.slice(0,60).map(e => ({text:e.innerText.slice(0,200),href:e.href}))")}
            links = "\n".join(f"{item['text']}: {item['href']}" for item in data["links"][:10] if item["text"])
            return Outcome("success", f"{data['title']}\n{data['url']}\n{data['text'][:3000]}\n{links}", data)
        if op == "inspect":
            snapshot = page.locator("body").aria_snapshot()[:16000]
            return Outcome("success", snapshot, {"snapshot": snapshot, "url": page.url})
        if op == "screenshot":
            data = page.screenshot(timeout=5000)
            cancel.check()
            scopedfs.create_bytes(args["path"], data)
            return Outcome("success", f"Screenshot saved to {args['path']}.")
        # Pause on obvious authentication or anti-automation controls. The user
        # can sign in manually in a visible dedicated browser.
        if page.locator('input[type="password"], iframe[src*="captcha"], input[autocomplete="one-time-code"]').count():
            return Outcome("denied", "Manual authentication or verification is required.")
        name = args["name"]
        locator = page.get_by_role(args["role"], name=name, exact=True)
        if locator.count() != 1:
            return Outcome("failure", "Accessible target is missing or ambiguous; inspect the page again.")
        if op == "check_fill":
            return Outcome("success", "Form checked.", {"value": locator.input_value()})
        if op == "fill":
            value = args["value"]
            attributes = " ".join(locator.get_attribute(attribute) or "" for attribute in ("type", "name", "autocomplete", "aria-label"))
            if SECRET_RE.search(name + " " + attributes + " " + value) or any(word in attributes.casefold() for word in ("password", "otp", "credit-card", "cc-number", "one-time-code")):
                return Outcome("denied", "Enter sensitive information manually.")
            cancel.check()
            locator.fill(value)
            return Outcome("success" if locator.input_value() == value else "failure", "Form value checked.")
        if op == "click":
            before = page.url
            cancel.check()
            locator.click()
            return Outcome("success", f"Clicked the authorized target. Current URL: {page.url}", {"before": before, "after": page.url})
        if op == "upload":
            source = scopedfs.read_bytes(args["path"])
            cancel.check()
            locator.set_input_files({"name": Path(args["path"]).name, "mimeType": "application/octet-stream", "buffer": source})
            return Outcome("success", "Selected approved file for upload. Submit separately.")
        return Outcome("failure", "Unsupported browser operation.")

    def work(self) -> None:
        try:
            while True:
                try:
                    job = self.queue.get(timeout=45)
                except Empty:
                    self.cleanup()
                    continue
                if job is None:
                    return
                op, args, future, cancel = job
                result = None
                failed = False
                try:
                    cancel.check()
                    self.current_cancel = cancel
                    result = self.perform(op, args, cancel)
                except Cancelled:
                    failed = True
                except Exception:  # noqa: BLE001 - browser errors may contain untrusted private URLs
                    result = Outcome("failure", "Browser operation unavailable; inspect the dedicated browser and network policy.")
                finally:
                    try:
                        if cancel.cancelled:
                            self.cleanup()
                    finally:
                        self.current_cancel = None
                        self.lock.release()
                if failed:
                    future.set_exception(Cancelled())
                else:
                    future.set_result(result)
        finally:
            self.cleanup()

    def call(self, op: str, args: dict, cancel: Cancellation) -> Outcome:
        if not self.lock.acquire(blocking=False):
            return Outcome("failure", "Browser is busy.")
        if not self.thread or not self.thread.is_alive():
            self.thread = Thread(target=self.work, daemon=True, name="balaji-browser")
            self.thread.start()
        future: Future = Future()
        self.queue.put_nowait((op, args, future, cancel))
        while True:
            cancel.check()
            try:
                return future.result(timeout=0.1)
            except TimeoutError:
                continue

    def close(self) -> None:
        if self.thread and self.thread.is_alive():
            try:
                self.queue.put_nowait(None)
            except Exception:  # noqa: BLE001 - active request owns cleanup
                return
            self.thread.join(timeout=8)


browser = Browser()
atexit.register(browser.close)


def register() -> None:
    from functools import partial

    text, path = scopedfs.TEXT, scopedfs.PATH
    target = {"role": {"type": "string", "enum": ["button", "link", "textbox", "combobox", "checkbox", "radio", "generic"]}, "name": text}
    entries: list[tuple[Any, ...]] = [
        ("open", {"url": path}, False, ("open website", "browse")),
        ("search", {"query": text}, False, ("web search", "jobs", "search web")),
        ("new_tab", {"url": path}, True, ("new tab",)),
        ("tabs", {}, False, ("browser tabs",)),
        ("switch_tab", {"index": {"type": "integer", "minimum": 0, "maximum": 50}}, True, ("switch tab",)),
        ("close_tab", {}, True, ("close tab",)),
        ("read", {}, False, ("read page", "web content", "jobs")),
        ("inspect", {}, False, ("inspect page", "browser accessibility")),
        ("click", target, True, ("click webpage", "click link")),
        ("fill", {**target, "value": text}, True, ("fill form",)),
        ("upload", {**target, "path": path}, True, ("upload file",)),
        ("screenshot", {"path": path}, True, ("take screenshot",)),
        ("download", {"url": path, "path": path}, True, ("download file",)),
        ("close", {}, True, ("close browser",)),
    ]
    def verify(name, args, result, cancel):
        if name in {"open", "new_tab"}:
            observed = browser.call("location", {}, cancel)
            return observed.ok and (observed.data or {}).get("url") == (result.data or {}).get("url")
        if name == "fill":
            observed = browser.call("check_fill", args, cancel)
            return observed.ok and (observed.data or {}).get("value") == args["value"]
        return None

    for name, fields, write, words in entries:
        register_native(namespace="browser", name=name, description=f"Dedicated browser {name}; exact authorized origins only", version="1",
                        input_schema=scopedfs.schema(fields), output_schema={"type": "object"}, permission="browser.write" if write else "browser.read",
                        handler=partial(browser.call, name), verifier=partial(verify, name), read=not write, network=True, risk="HIGH", side_effect="external" if write else "read",
                        permissions=("filesystem.read",) if name == "upload" else ("filesystem.write",) if name in {"screenshot", "download"} else (),
                        provider="browser", memory_bytes=160 * 1024**2, timeout=30, capabilities=words)
