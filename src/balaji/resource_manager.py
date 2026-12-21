"""Bounded model admission, shared heavy-work exclusion and adaptive profiles."""

from __future__ import annotations

import os
import re
from collections.abc import Generator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from dataclasses import dataclass
from threading import Lock
from typing import Any

from . import config, hardware
from .context_budget import prepare_context
from .inference_types import (
    Busy,
    Cancellation,
    ContextOverflow,
    GenerationRequest,
    InstalledModel,
    InsufficientResources,
    ResidentModel,
)
from .model_registry import estimate_model_bytes

GIB = hardware.GIB
MIB = hardware.MIB
_gate = Lock()
_active: str | None = None


@contextmanager
def workload(kind: str, cancel: Cancellation | None = None) -> Generator[None, None, None]:
    """Reject competing heavy work across threads and same-user processes."""
    global _active
    if cancel:
        cancel.check()
    if not _gate.acquire(blocking=False):
        raise Busy("Local AI is busy. Wait for the current request or cancel it, then try again.")
    lock_context: AbstractContextManager[Any] = nullcontext()
    try:
        if os.name in {"posix", "nt"}:
            config.private_directory(config.DATA_DIR)
            from .platforms.locks import exclusive_file_lock

            lock_context = exclusive_file_lock(config.DATA_DIR / "ai-work.lock")
        try:
            with lock_context:
                if cancel:
                    cancel.check()
                _active = kind
                yield
        except BlockingIOError as exc:
            raise Busy("Another Balaji process is using local AI. Try again shortly.") from exc
    finally:
        _active = None
        _gate.release()


def active_workload() -> str | None:
    return _active


@dataclass(frozen=True)
class Profile:
    name: str
    reserve_bytes: int
    max_context: int
    response_tokens: int
    retention_seconds: int


def profile_for(total_ram: int) -> Profile:
    if total_ram < 6 * GIB:
        return Profile("4 GB", 384 * MIB, 2048, 128, 0)
    if total_ram < 12 * GIB:
        return Profile("8 GB", 768 * MIB, 4096, 256, 0)
    if total_ram < 24 * GIB:
        return Profile("16 GB", 1280 * MIB, 8192, 512, 120)
    if total_ram < 48 * GIB:
        return Profile("32 GB", 2048 * MIB, 16384, 768, 180)
    return Profile("64 GB+", 3072 * MIB, 32768, 1024, 300)


def _resident_for(model: InstalledModel, residents: list[ResidentModel]) -> ResidentModel | None:
    return next((item for item in residents if item.name == model.name and item.digest == model.digest), None)


def estimated_additional_bytes(model: InstalledModel, context_length: int, resident: ResidentModel | None) -> int:
    # A context change can trigger a reload. Credit only a confirmed matching resident allocation.
    credit = min(model.size, resident.size) if resident and resident.context_length == context_length else 0
    return estimate_model_bytes(model.size, context_length) - credit


def available_budget(snapshot: hardware.Resources, profile: Profile) -> int:
    ram = max(0, snapshot.available_ram - profile.reserve_bytes)
    discrete_vram = max((gpu.available_vram or 0 for gpu in snapshot.gpus if gpu.total_vram), default=0)
    # Even GPU inference needs host-side buffers and reserve.
    return ram + discrete_vram if ram >= 128 * MIB else 0


def _keep_alive(profile: Profile, resident: ResidentModel | None) -> str | None:
    if resident is not None:
        # Do not shorten retention of a model already resident in a shared Ollama service.
        return None
    match = re.fullmatch(r"(\d+)(s|m)?", config.KEEP_ALIVE)
    seconds = int(match[1]) * (60 if match[2] == "m" else 1) if match else 0
    return f"{min(seconds, profile.retention_seconds)}s"


def plan_generation(
    model: InstalledModel,
    residents: list[ResidentModel],
    snapshot: hardware.Resources,
    messages: list[dict],
    tools: list[dict],
    excerpts: list[dict],
) -> GenerationRequest:
    profile = profile_for(snapshot.total_ram)
    context = min(config.CONTEXT_LENGTH, profile.max_context)
    budget = available_budget(snapshot, profile)
    resident = _resident_for(model, residents)
    retention_owner = next((item for item in residents if item.name == model.name), None)
    overflow = False
    while context >= 512:
        output_tokens = min(profile.response_tokens, max(64, context // 8))
        if estimated_additional_bytes(model, context, resident) <= budget:
            try:
                prepared = prepare_context(messages, tools, excerpts, context, output_tokens)
            except ContextOverflow:
                overflow = True
                break  # Reducing context further cannot fit the required content.
            # Shrink only after budgeting the full request. Preserve every chosen
            # history turn, reference and output token, and avoid resident reloads.
            threads = None
            if snapshot.total_ram < 6 * GIB and retention_owner is None:
                if context > 1024 and prepared.estimated_input_tokens + output_tokens <= 1024:
                    context = 1024
                threads = min(4, os.cpu_count() or 1)
            return GenerationRequest(
                model.name,
                prepared.messages,
                tools,
                context,
                output_tokens,
                _keep_alive(profile, retention_owner),
                threads,
            )
        if context == 512:
            break
        context = max(512, context // 2)
    if overflow:
        raise ContextOverflow(
            "The current request, instructions or tool results exceed the available context. Ask a shorter question or select a larger context."
        )
    raise InsufficientResources(
        f"{model.name} cannot safely fit with {snapshot.available_ram / GIB:.2f} GiB RAM available "
        f"({profile.reserve_bytes / MIB:.0f} MiB OS reserve). Close other apps or select a smaller installed model."
    )


def plan_embedding(model: InstalledModel, residents: list[ResidentModel], snapshot: hardware.Resources) -> str | None:
    profile = profile_for(snapshot.total_ram)
    resident = _resident_for(model, residents)
    if estimated_additional_bytes(model, 512, resident) > available_budget(snapshot, profile):
        raise InsufficientResources("Local embedding model cannot safely fit. Keyword search remains available.")
    return _keep_alive(profile, next((item for item in residents if item.name == model.name), None))


def tool_memory_available(required_bytes: int) -> bool:
    """Physical RAM admission for tool work, using the same OS reserve as inference."""
    import psutil

    memory = psutil.virtual_memory()
    return required_bytes <= max(0, memory.available - profile_for(memory.total).reserve_bytes)
