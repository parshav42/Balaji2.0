"""Cancellable direct loopback HTTP, with separate connection and generation deadlines."""

from __future__ import annotations

import http.client
import json
import socket
import time
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from threading import Event, Thread
from typing import Self
from urllib.parse import urlsplit

from . import config
from .inference_types import (
    Busy,
    Cancellation,
    IncompatibleModel,
    InferenceError,
    InferenceTimeout,
    InsufficientResources,
    InvalidResponse,
    ModelUnavailable,
    ServiceUnavailable,
)


@dataclass(frozen=True)
class Timeouts:
    connect: float = 3.0
    first: float = 90.0
    idle: float = 30.0
    total: float = 180.0


class Deadline:
    """Interrupt blocked socket reads even when a peer trickles incomplete JSON."""

    def __init__(self, timeouts: Timeouts, interrupt) -> None:
        self.timeouts = timeouts
        self.interrupt = interrupt
        self.started = time.monotonic()
        self.last_activity: float | None = None
        self.expired: str | None = None
        self.closed = Event()
        self.thread = Thread(target=self._watch, name="balaji-inference-deadline", daemon=True)

    def _watch(self) -> None:
        while not self.closed.is_set():
            now = time.monotonic()
            stage = "first response" if self.last_activity is None else "idle response"
            deadline = (
                self.started + self.timeouts.first
                if self.last_activity is None
                else self.last_activity + self.timeouts.idle
            )
            total = self.started + self.timeouts.total
            if min(deadline, total) <= now:
                self.expired = "total generation" if total <= now else stage
                self.interrupt()
                return
            self.closed.wait(min(0.05, deadline - now, total - now))

    def __enter__(self) -> Self:
        self.thread.start()
        return self

    def __exit__(self, *_args) -> None:
        self.closed.set()
        self.thread.join()

    def touch(self) -> None:
        self.check()
        self.last_activity = time.monotonic()

    def check(self) -> None:
        if self.expired:
            raise InferenceTimeout(f"Local inference exceeded the {self.expired} timeout. Try a shorter request.")


def _http_error(status: int, detail: str) -> InferenceError:
    # Classify known errors without returning raw provider text (which may echo input).
    lower = detail.casefold()
    if any(
        marker in lower
        for marker in (
            "out of memory",
            "requires more system memory",
            "not enough memory",
            "failed to allocate",
            "unable to allocate",
        )
    ):
        return InsufficientResources("Ollama reported insufficient memory. Close other apps or select a smaller model.")
    if status == 404 or any(marker in lower for marker in ("model not found", "model is not installed")):
        return ModelUnavailable("The local model is unavailable. Select an installed model.")
    if status == 429 or status == 503:
        return Busy("Local Ollama is busy. Try again shortly.")
    if status in {200, 400, 500} and any(
        marker in lower
        for marker in (
            "does not support tools",
            "does not support chat",
            "does not support completion",
            "not a completion model",
        )
    ):
        return IncompatibleModel("The local model cannot handle this request. Choose a compatible model.")
    if 300 <= status < 400:
        return InvalidResponse("The local inference service attempted a redirect. Check its configuration.")
    return InvalidResponse(
        f"The local inference service returned an error (HTTP {status}). Check Ollama and try again."
    )


@contextmanager
def response(
    endpoint: str, payload: dict | None, cancel: Cancellation, timeouts: Timeouts
) -> Iterator[tuple[http.client.HTTPResponse, Deadline]]:
    cancel.check()
    origin = urlsplit(config.ollama_origin())
    assert origin.hostname is not None  # config.ollama_origin validates the HTTP origin.
    connection = http.client.HTTPConnection(origin.hostname, origin.port, timeout=timeouts.connect)
    reply = None
    try:
        try:
            connection.connect()
        except TimeoutError as exc:
            cancel.check()
            raise InferenceTimeout("Local inference connection timed out. Check Ollama and retry.") from exc
        except OSError as exc:
            cancel.check()
            raise ServiceUnavailable("Local Ollama is unavailable. Start it or run balaji setup.") from exc
        sock = connection.sock
        if sock is None:
            raise ServiceUnavailable("Local Ollama did not open a connection. Check its service.")
        sock.settimeout(None)

        def interrupt() -> None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

        with cancel.on_cancel(interrupt), Deadline(timeouts, interrupt) as deadline:
            try:
                data = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
                connection.request(
                    "POST" if data is not None else "GET",
                    endpoint,
                    body=data,
                    headers={
                        "Content-Type": "application/json",
                        "Accept": "application/json, application/x-ndjson",
                        "Connection": "close",
                    },
                )
                reply = connection.getresponse()
                cancel.check()
                deadline.check()
                if reply.status != 200:
                    detail = reply.read(4096).decode(errors="replace")
                    cancel.check()
                    deadline.check()
                    raise _http_error(reply.status, detail)
                yield reply, deadline
                cancel.check()
                deadline.check()
            except (OSError, http.client.HTTPException) as exc:
                cancel.check()
                deadline.check()
                raise InvalidResponse("The local inference connection ended unexpectedly. Try again.") from exc
            finally:
                # Shutdown first so closing buffered readers cannot wait for the server.
                interrupt()
    finally:
        if reply is not None:
            with suppress(OSError):
                reply.close()
        with suppress(OSError):
            connection.close()


def json_response(endpoint: str, payload: dict | None, cancel: Cancellation, timeouts: Timeouts) -> dict:
    with response(endpoint, payload, cancel, timeouts) as (reply, deadline):
        raw = reply.read(16 * 1024 * 1024 + 1)
        cancel.check()
        deadline.check()
        if len(raw) > 16 * 1024 * 1024:
            raise InvalidResponse("The local inference response exceeded its size limit.")
        try:
            value = json.loads(raw)
        except (ValueError, UnicodeDecodeError) as exc:
            raise InvalidResponse("The local inference service returned malformed JSON.") from exc
        if not isinstance(value, dict):
            raise InvalidResponse("The local inference response must be a JSON object.")
        if value.get("error"):
            raise _http_error(200, str(value["error"]))
        return value
