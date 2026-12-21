"""One local inference policy for chat, streaming, tool calls and embeddings."""

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import closing

from . import config, hardware
from .inference_types import (
    Cancellation,
    Cancelled,
    ContextOverflow,
    GenerationRequest,
    GenerationStats,
    IncompatibleModel,
    InferenceError,
    InferenceProvider,
    InstalledModel,
    InsufficientResources,
    InvalidResponse,
    MessageAccumulator,
    ModelUnavailable,
    ResidentModel,
)
from .model_registry import find_model
from .resource_manager import plan_embedding, plan_generation, workload

_RETRYABLE = (ModelUnavailable, IncompatibleModel, InsufficientResources)
_provider: InferenceProvider | None = None


def get_provider() -> InferenceProvider:
    global _provider
    if _provider is None:
        from .ollama_client import OllamaProvider

        _provider = OllamaProvider()
    return _provider


def _normalized(name: str) -> str:
    return name if ":" in name.rsplit("/", 1)[-1] else name + ":latest"


def local_model(name: str, installed: list[InstalledModel]) -> InstalledModel:
    config.validate_model_name(name)
    match = next((item for item in installed if item.name in {name, _normalized(name)}), None)
    if match is None or match.size <= 0:
        raise ModelUnavailable(f"Local model {name} is not installed. Select an installed model or run balaji setup.")
    spec = find_model(match.name)
    if spec and match.digest.removeprefix("sha256:") != spec.manifest_sha256:
        raise ModelUnavailable(f"Local model {name} has an unexpected manifest digest. Run balaji setup.")
    return match


def installed_models(cancel: Cancellation | None = None) -> list[InstalledModel]:
    return get_provider().installed_models(cancel or Cancellation())


def health(cancel: Cancellation | None = None) -> bool:
    try:
        return get_provider().health(cancel or Cancellation())
    except Cancelled:
        raise
    except InferenceError:
        return False


class Turn:
    """Retain model choice and the no-replay boundary across an agent's tool rounds."""

    def __init__(
        self,
        cancel: Cancellation | None = None,
        *,
        provider: InferenceProvider | None = None,
        snapshot: Callable[[], hardware.Resources] | None = None,
        preferred: str | None = None,
        fallback_models: tuple[str, ...] | None = None,
    ) -> None:
        self.cancel = cancel or Cancellation()
        self.provider = provider or get_provider()
        self.snapshot = snapshot or hardware.resources
        self.preferred = preferred or config.MODEL
        self.fallback_models = config.FALLBACK_MODELS if fallback_models is None else fallback_models
        self.model = self.preferred
        self.started = False
        self.fallback_used = False
        self.notice: str | None = None
        self.stats: GenerationStats | None = None

    def mark_action(self) -> None:
        self.cancel.check()
        self.started = True

    def take_notice(self) -> str | None:
        notice = self.notice
        self.notice = None
        return notice

    def _available(self) -> tuple[list[InstalledModel], list[ResidentModel], hardware.Resources]:
        self.cancel.check()
        installed = self.provider.installed_models(self.cancel)
        residents = self.provider.resident_models(self.cancel)
        self.cancel.check()
        snapshot = self.snapshot()
        self.cancel.check()
        return installed, residents, snapshot

    def _fallback(
        self, failure: InferenceError, messages: list[dict], tools: list[dict], excerpts: list[dict]
    ) -> GenerationRequest | None:
        if self.started or self.fallback_used or not self.fallback_models:
            return None
        installed, residents, snapshot = self._available()
        preferred_spec = find_model(self.preferred)
        preferred_installed = next((model for model in installed if model.name == _normalized(self.preferred)), None)
        preferred_size = (
            preferred_spec.download_bytes
            if preferred_spec
            else (preferred_installed.size if preferred_installed else 0)
        )
        candidates = []
        for name in self.fallback_models:
            if not find_model(name):
                continue  # The reviewed catalog establishes compatibility for automatic fallback.
            try:
                model = local_model(name, installed)
            except ModelUnavailable:
                continue
            if model.name != self.preferred and model.size < preferred_size:
                candidates.append(model)
        for model in sorted(candidates, key=lambda item: item.size, reverse=True):
            try:
                request = plan_generation(model, residents, snapshot, messages, tools, excerpts)
            except (InsufficientResources, ContextOverflow):
                continue
            self.fallback_used = True
            self.model = model.name
            self.notice = f"{failure} Using authorized local fallback {model.name} for this turn (saved preference: {self.preferred})."
            return request
        return None

    def _generate(self, request: GenerationRequest) -> Generator[dict, None, None]:
        self.cancel.check()
        self.model = request.model
        complete = False
        has_answer = False
        self.stats = None
        events = self.provider.stream(request, self.cancel)
        try:
            for event in events:
                self.cancel.check()
                if event.message:
                    message = event.message
                    if any(message.get(key) for key in ("content", "thinking", "tool_calls")):
                        self.started = True
                    if (message.get("content") or "").strip() or message.get("tool_calls"):
                        has_answer = True
                    yield message
                if event.done:
                    complete = True
                    self.stats = event.stats
                    break
        finally:
            # Provider iterator implementations may be generators or simple iterators.
            close = getattr(events, "close", None)
            if close:
                close()
        self.cancel.check()
        if not complete or not has_answer:
            raise InvalidResponse("The local model did not return a complete answer or tool call. Try again.")

    def stream(
        self, messages: list[dict], tools: list[dict] | None = None, excerpts: list[dict] | None = None
    ) -> Generator[dict, None, None]:
        schemas, passages = tools or [], excerpts or []
        try:
            with workload("generation", self.cancel):
                try:
                    installed, residents, snapshot = self._available()
                    model = local_model(self.model, installed)
                    request = plan_generation(model, residents, snapshot, messages, schemas, passages)
                    yield from self._generate(request)
                    return
                except _RETRYABLE as failure:
                    self.cancel.check()
                    fallback = self._fallback(failure, messages, schemas, passages)
                    if fallback is None:
                        raise
                    yield from self._generate(fallback)
        except KeyboardInterrupt as exc:
            self.cancel.cancel()
            raise Cancelled() from exc

    def generate(
        self, messages: list[dict], tools: list[dict] | None = None, excerpts: list[dict] | None = None
    ) -> dict:
        accumulator = MessageAccumulator()
        with closing(self.stream(messages, tools, excerpts)) as fragments:
            for fragment in fragments:
                accumulator.append(fragment)
        self.cancel.check()
        return accumulator.result()


def chat(
    messages: list[dict],
    tools: list[dict] | None = None,
    *,
    turn: Turn | None = None,
    excerpts: list[dict] | None = None,
) -> dict:
    return (turn or Turn()).generate(messages, tools, excerpts)


def chat_stream(
    messages: list[dict],
    tools: list[dict] | None = None,
    *,
    turn: Turn | None = None,
    excerpts: list[dict] | None = None,
) -> Generator[dict, None, None]:
    yield from (turn or Turn()).stream(messages, tools, excerpts)


def embed(text: str, cancel: Cancellation | None = None) -> list[float]:
    if not config.EMBED_MODEL:
        return []
    cancel = cancel or Cancellation()
    provider = get_provider()
    try:
        with workload("embedding", cancel):
            model = local_model(config.EMBED_MODEL, provider.installed_models(cancel))
            residents = provider.resident_models(cancel)
            keep_alive = plan_embedding(model, residents, hardware.resources())
            cancel.check()
            return provider.embed(model.name, text, keep_alive, cancel)
    except KeyboardInterrupt as exc:
        cancel.cancel()
        raise Cancelled() from exc
