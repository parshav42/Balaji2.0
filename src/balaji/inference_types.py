"""Provider-independent inference requests, results, errors and cancellation."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from threading import Event, Lock
from typing import Protocol


class InferenceError(RuntimeError):
    """A user-facing inference failure with a stable machine-readable code."""

    code = "inference_error"


class ServiceUnavailable(InferenceError):
    code = "service_unavailable"


class ModelUnavailable(InferenceError):
    code = "model_unavailable"


class IncompatibleModel(InferenceError):
    code = "incompatible_model"


class InsufficientResources(InferenceError):
    code = "insufficient_resources"


class InvalidResponse(InferenceError):
    code = "invalid_response"


class InferenceTimeout(InferenceError):
    code = "timeout"


class Cancelled(InferenceError):
    code = "cancelled"

    def __init__(self) -> None:
        super().__init__("Generation cancelled. You can ask another question.")


class Busy(InferenceError):
    code = "busy"


class ContextOverflow(InferenceError):
    code = "context_overflow"


class Cancellation:
    """Cooperative cancellation with an interrupt hook for blocking transports."""

    def __init__(self) -> None:
        self._event = Event()
        self._lock = Lock()
        self._callbacks: list[Callable[[], None]] = []

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    def check(self) -> None:
        if self.cancelled:
            raise Cancelled()

    def cancel(self) -> None:
        with self._lock:
            if self.cancelled:
                return
            self._event.set()
            callbacks = tuple(self._callbacks)
        for callback in callbacks:
            callback()

    @contextmanager
    def on_cancel(self, callback: Callable[[], None]) -> Iterator[None]:
        with self._lock:
            registered = not self.cancelled
            if registered:
                self._callbacks.append(callback)
        if not registered:
            callback()
        try:
            self.check()
            yield
        finally:
            if registered:
                with self._lock:
                    self._callbacks.remove(callback)


@dataclass(frozen=True)
class InstalledModel:
    name: str
    size: int
    digest: str


@dataclass(frozen=True)
class ResidentModel:
    name: str
    digest: str
    size: int
    size_vram: int
    context_length: int | None = None


@dataclass(frozen=True)
class GenerationRequest:
    model: str
    messages: list[dict]
    tools: list[dict] = field(default_factory=list)
    context_length: int = 2048
    output_tokens: int = 256
    keep_alive: str | None = "0s"
    threads: int | None = None


@dataclass(frozen=True)
class GenerationStats:
    load_seconds: float | None = None
    prompt_tokens: int | None = None
    output_tokens: int | None = None
    eval_seconds: float | None = None
    total_seconds: float | None = None


@dataclass(frozen=True)
class GenerationEvent:
    message: dict | None = None
    done: bool = False
    stats: GenerationStats | None = None


class InferenceProvider(Protocol):
    """Local inference adapter; implementations own their transport and request cleanup."""

    def health(self, cancel: Cancellation) -> bool: ...
    def installed_models(self, cancel: Cancellation) -> list[InstalledModel]: ...
    def resident_models(self, cancel: Cancellation) -> list[ResidentModel]: ...
    def stream(self, request: GenerationRequest, cancel: Cancellation) -> Iterator[GenerationEvent]: ...
    def generate(self, request: GenerationRequest, cancel: Cancellation) -> dict: ...
    def embed(self, model: str, text: str, keep_alive: str | None, cancel: Cancellation) -> list[float]: ...


class MessageAccumulator:
    """Assemble one assistant message without exposing reasoning as answer text."""

    def __init__(self) -> None:
        self.content: list[str] = []
        self.thinking: list[str] = []
        self.calls: list[dict] = []

    def append(self, fragment: dict) -> None:
        self.content.append(fragment.get("content") or "")
        self.thinking.append(fragment.get("thinking") or "")
        self.calls.extend(fragment.get("tool_calls") or [])

    def result(self) -> dict:
        content = "".join(self.content)
        if not content.strip() and not self.calls:
            raise InvalidResponse("The local model returned no answer or tool call. Try a shorter request.")
        message = {"role": "assistant", "content": content, "tool_calls": self.calls}
        if any(self.thinking):
            message["thinking"] = "".join(self.thinking)
        return message
