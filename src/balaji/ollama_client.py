"""Ollama provider adapter and compatibility functions for older Python callers."""

from __future__ import annotations

import json
import math
from collections.abc import Generator
from contextlib import closing

from . import config, ollama_transport, runtime
from .inference_types import (
    Cancellation,
    GenerationEvent,
    GenerationRequest,
    GenerationStats,
    InferenceError,
    InstalledModel,
    InvalidResponse,
    MessageAccumulator,
    ResidentModel,
)
from .ollama_transport import Timeouts

# Existing callers historically caught this name.
OllamaError = InferenceError
MAX_FRAME_BYTES = 256 * 1024
MAX_STREAM_BYTES = 2 * 1024 * 1024


def _message(value: object) -> dict:
    if not isinstance(value, dict) or value.get("role", "assistant") != "assistant":
        raise InvalidResponse("Ollama returned an invalid assistant message.")
    for key in ("content", "thinking"):
        if key in value and not isinstance(value[key], str):
            raise InvalidResponse("Ollama returned invalid assistant text.")
    calls = value.get("tool_calls", [])
    if not isinstance(calls, list):
        raise InvalidResponse("Ollama returned invalid tool calls.")
    for call in calls:
        function = call.get("function") if isinstance(call, dict) else None
        if (
            not isinstance(function, dict)
            or not isinstance(function.get("name"), str)
            or not isinstance(function.get("arguments"), (dict, str))
        ):
            raise InvalidResponse("Ollama returned an invalid structured tool call.")
    return value


def _stats(chunk: dict) -> GenerationStats:
    def number(key: str) -> int | None:
        value = chunk.get(key)
        return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None

    def seconds(key: str) -> float | None:
        value = number(key)
        return value / 1e9 if value is not None else None

    return GenerationStats(
        seconds("load_duration"),
        number("prompt_eval_count"),
        number("eval_count"),
        seconds("eval_duration"),
        seconds("total_duration"),
    )


class OllamaProvider:
    def __init__(self, timeouts: Timeouts | None = None) -> None:
        self.timeouts = timeouts or Timeouts()
        self.discovery_timeouts = Timeouts(connect=self.timeouts.connect, first=3, idle=3, total=5)

    def health(self, cancel: Cancellation) -> bool:
        self.installed_models(cancel)
        return True

    def installed_models(self, cancel: Cancellation) -> list[InstalledModel]:
        payload = ollama_transport.json_response("/api/tags", None, cancel, self.discovery_timeouts)
        try:
            return runtime.parse_installed_models(payload)
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            raise InvalidResponse("Ollama returned an invalid installed model list.") from exc

    def resident_models(self, cancel: Cancellation) -> list[ResidentModel]:
        payload = ollama_transport.json_response("/api/ps", None, cancel, self.discovery_timeouts)
        try:
            models = payload["models"]
            if not isinstance(models, list):
                raise TypeError("invalid resident list")
            return [
                ResidentModel(
                    item.get("name") or item["model"],
                    item.get("digest", ""),
                    max(0, int(item["size"])),
                    max(0, int(item.get("size_vram", 0))),
                    int(item["context_length"]) if item.get("context_length") else None,
                )
                for item in models
            ]
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            raise InvalidResponse("Ollama returned an invalid running model list.") from exc

    def stream(self, request: GenerationRequest, cancel: Cancellation) -> Generator[GenerationEvent, None, None]:
        config.validate_model_name(request.model)
        options = {"temperature": 0.2, "num_ctx": request.context_length, "num_predict": request.output_tokens}
        if request.threads is not None:
            options["num_thread"] = request.threads
        payload = {
            "model": request.model,
            "messages": request.messages,
            "stream": True,
            "options": options,
        }
        # Qwen3 permits disabling reasoning; reasoning from any other model remains hidden.
        if request.model.startswith("qwen3:"):
            payload["think"] = False
        if request.tools:
            payload["tools"] = request.tools
        if request.keep_alive is not None:
            payload["keep_alive"] = request.keep_alive
        with ollama_transport.response("/api/chat", payload, cancel, self.timeouts) as (response, deadline):
            received_bytes = 0
            tool_calls = 0
            while True:
                raw = response.readline(MAX_FRAME_BYTES + 1)
                cancel.check()
                deadline.check()
                if not raw:
                    raise InvalidResponse("Ollama closed the stream before completing the reply. Try again.")
                received_bytes += len(raw)
                if len(raw) > MAX_FRAME_BYTES or received_bytes > MAX_STREAM_BYTES:
                    raise InvalidResponse("The Ollama stream exceeded its size limit.")
                if not raw.strip():
                    continue
                try:
                    chunk = json.loads(raw)
                except (ValueError, UnicodeDecodeError) as exc:
                    raise InvalidResponse("Ollama returned malformed streaming data.") from exc
                if not isinstance(chunk, dict) or not isinstance(chunk.get("done"), bool):
                    if isinstance(chunk, dict) and chunk.get("error"):
                        raise ollama_transport._http_error(200, str(chunk["error"]))
                    raise InvalidResponse("Ollama returned an invalid stream frame.")
                if chunk.get("error"):
                    raise ollama_transport._http_error(200, str(chunk["error"]))
                message = _message(chunk["message"]) if "message" in chunk else None
                if message and any(message.get(key) for key in ("content", "thinking", "tool_calls")):
                    tool_calls += len(message.get("tool_calls", []))
                    if tool_calls > 16:
                        raise InvalidResponse("The model returned too many tool calls for one generation.")
                    deadline.touch()
                    yield GenerationEvent(message=message)
                if chunk["done"]:
                    if chunk.get("done_reason") == "length":
                        raise InvalidResponse(
                            "The response reached its token limit before completion. Ask for a shorter reply."
                        )
                    yield GenerationEvent(done=True, stats=_stats(chunk))
                    return

    def generate(self, request: GenerationRequest, cancel: Cancellation) -> dict:
        accumulator = MessageAccumulator()
        with closing(self.stream(request, cancel)) as events:
            for event in events:
                if event.message:
                    accumulator.append(event.message)
        cancel.check()
        return accumulator.result()

    def embed(self, model: str, text: str, keep_alive: str | None, cancel: Cancellation) -> list[float]:
        config.validate_model_name(model)
        payload = {"model": model, "input": text}
        if keep_alive is not None:
            payload["keep_alive"] = keep_alive
        result = ollama_transport.json_response("/api/embed", payload, cancel, self.timeouts)
        try:
            vector = result["embeddings"][0]
            if (
                not isinstance(vector, list)
                or not vector
                or not all(isinstance(value, (float, int)) and math.isfinite(value) for value in vector)
            ):
                raise ValueError("invalid vector")
            return [float(value) for value in vector]
        except (ValueError, TypeError, IndexError, KeyError) as exc:
            raise InvalidResponse("Ollama returned an invalid local embedding.") from exc


def chat(messages: list[dict], tools: list[dict] | None = None) -> dict:
    from . import inference

    return inference.chat(messages, tools)


def chat_stream(messages: list[dict], tools: list[dict] | None = None) -> Generator[dict, None, None]:
    from . import inference

    yield from inference.chat_stream(messages, tools)


def embed(text: str) -> list[float]:
    from . import inference

    return inference.embed(text)
