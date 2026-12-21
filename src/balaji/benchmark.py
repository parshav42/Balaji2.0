"""Opt-in synthetic local inference measurements, with honest unavailable fields."""

from __future__ import annotations

import time
from contextlib import closing
from dataclasses import asdict
from threading import Event, Thread
from typing import Self

import psutil

from . import hardware, inference
from .inference_types import Cancellation, Cancelled, InferenceError
from .resource_manager import profile_for

PROMPT = "Write the words blue, green and red on one line."
CANCEL_PROMPT = "Count slowly from 1 to 120, writing each number in its own sentence."


class MemorySampler:
    """Sample Balaji RSS and aggregate RSS of identifiable local Ollama runner processes."""

    def __init__(self) -> None:
        self.process = psutil.Process()
        self.stop = Event()
        self.thread = Thread(target=self._sample_until_stopped, daemon=True)
        self.peak_balaji = 0
        self.peak_runner: int | None = None

    def sample(self) -> None:
        self.peak_balaji = max(self.peak_balaji, self.process.memory_info().rss)
        runners = []
        for process in psutil.process_iter(["name", "memory_info"]):
            try:
                info = process.info
                name = (info["name"] or "").casefold()
                if info["memory_info"] is None:
                    continue
                if name in {"llama-server", "llama_server"}:
                    parent = process.parent()
                    if not parent or "ollama" not in parent.name().casefold():
                        continue
                elif "ollama" not in name or "runner" not in process.cmdline():
                    continue
                runners.append(info["memory_info"].rss)
            except (psutil.Error, OSError):
                continue
        if runners:
            self.peak_runner = max(self.peak_runner or 0, sum(runners))

    def _sample_until_stopped(self) -> None:
        while not self.stop.wait(0.1):
            self.sample()

    def __enter__(self) -> Self:
        self.sample()
        self.thread.start()
        return self

    def __exit__(self, *_args) -> None:
        self.stop.set()
        self.thread.join()
        self.sample()


def _generate(prompt: str, turn: inference.Turn) -> dict:
    started = time.monotonic()
    first = None
    with closing(turn.stream([{"role": "user", "content": prompt}])) as stream:
        for fragment in stream:
            if first is None and fragment.get("content"):
                first = time.monotonic() - started
    stats = turn.stats
    return {
        "model": turn.model,
        "fallback_notice": turn.take_notice(),
        "time_to_first_token_seconds": first,
        "wall_generation_seconds": time.monotonic() - started,
        "provider_stats": asdict(stats) if stats else None,
        "tokens_per_second": (
            stats.output_tokens / stats.eval_seconds
            if stats and stats.output_tokens is not None and stats.eval_seconds
            else None
        ),
    }


def _cancellation_trial() -> dict:
    cancel = Cancellation()
    turn = inference.Turn(cancel)
    first = Event()
    finished = Event()
    outcome: dict = {}

    def worker() -> None:
        try:
            with closing(turn.stream([{"role": "user", "content": CANCEL_PROMPT}])) as stream:
                for fragment in stream:
                    if fragment.get("content"):
                        first.set()
                        cancel.check()
            outcome["status"] = "completed before cancellation"
        except Cancelled:
            outcome["status"] = "client cancelled"
        except InferenceError as exc:
            outcome.update(status="unavailable", code=exc.code, detail=str(exc))
        finally:
            finished.set()

    thread = Thread(target=worker, daemon=True)
    thread.start()
    start = time.monotonic()
    cancelled_at = None
    try:
        while not first.is_set() and not finished.is_set() and time.monotonic() - start < 95:
            finished.wait(0.02)
        if not finished.is_set():
            cancelled_at = time.monotonic()
            cancel.cancel()
            thread.join(timeout=8)
    finally:
        cancel.cancel()
        if thread.is_alive():
            thread.join(timeout=8)
    if thread.is_alive():
        return {"status": "client cleanup exceeded measurement window", "cancellation_latency_seconds": None}
    return {
        **outcome,
        "cancellation_latency_seconds": (
            time.monotonic() - cancelled_at
            if cancelled_at is not None and outcome.get("status") == "client cancelled"
            else None
        ),
        "server_stopped_confirmed": False,
    }


def run(*, measure_cancellation: bool = False) -> dict:
    snapshot = hardware.resources()
    profile = profile_for(snapshot.total_ram)
    report: dict = {
        "profile": profile.name,
        "available_ram_bytes": snapshot.available_ram,
        "swap_used_bytes": snapshot.swap_used,
        "balaji_initial_rss_bytes": psutil.Process().memory_info().rss,
    }
    sampler = MemorySampler()
    try:
        with sampler:
            report["generation"] = _generate(PROMPT, inference.Turn())
            report["status"] = "completed"
            if measure_cancellation:
                report["cancellation"] = _cancellation_trial()
                report["recovery_generation"] = _generate(PROMPT, inference.Turn())
    except InferenceError as exc:
        report.update(status="unavailable", code=exc.code, detail=str(exc))
    report.update(balaji_peak_rss_bytes=sampler.peak_balaji, ollama_runner_peak_rss_bytes=sampler.peak_runner)
    return report
