"""Local Ollama discovery, scoped model downloads and foreground process lifecycle."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib import request

from . import config
from .inference_types import InstalledModel
from .local_http import open_local
from .model_registry import ModelSpec


class RuntimeErrorLocal(RuntimeError):
    pass


def _request(endpoint: str, payload: dict | None = None, timeout: float = 3):
    data = json.dumps(payload).encode() if payload is not None else None
    req = request.Request(config.ollama_origin() + endpoint, data=data, headers={"Content-Type": "application/json"})
    return open_local(req, timeout=timeout)


def parse_installed_models(payload: dict) -> list[InstalledModel]:
    models = []
    if not isinstance(payload.get("models"), list):
        raise TypeError("Invalid local model listing.")
    for item in payload["models"]:
        name = item.get("name") or item["model"]
        try:
            config.validate_model_name(name)
        except (ValueError, TypeError):
            continue
        if item.get("remote_model") or item.get("remote_host"):
            continue
        size = int(item.get("size", 0))
        if size > 0:
            models.append(InstalledModel(name, size, item.get("digest", "")))
    return models


def installed_models() -> list[InstalledModel]:
    try:
        with _request("/api/tags") as response:
            return parse_installed_models(json.load(response))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise RuntimeErrorLocal("Local Ollama is unavailable. Run balaji setup or start Ollama.") from exc


def binary_path(settings: config.Settings) -> str | None:
    if settings.ollama_binary and Path(settings.ollama_binary).is_file():
        return settings.ollama_binary
    if executable := shutil.which("ollama"):
        return executable
    if os.name == "nt":
        local = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        program_files = Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
        candidates = (
            local / "Programs" / "Ollama" / "ollama.exe",
            program_files / "Ollama" / "ollama.exe",
        )
        return next((str(path) for path in candidates if path.is_file()), None)
    return None


def is_running() -> bool:
    try:
        installed_models()
        return True
    except RuntimeErrorLocal:
        return False


@contextmanager
def ollama_session(settings: config.Settings) -> Iterator[bool]:
    """Use an existing daemon or start and reap one process owned by this session."""
    if is_running():
        yield True
        return
    binary = binary_path(settings)
    if not settings.auto_start_ollama or not binary:
        yield False
        return
    env = os.environ.copy()
    env.update(
        OLLAMA_HOST=config.ollama_origin(),
        OLLAMA_NO_CLOUD="1",
        OLLAMA_KEEP_ALIVE="0",
        OLLAMA_MAX_LOADED_MODELS="1",
        OLLAMA_NUM_PARALLEL="1",
        OLLAMA_MAX_QUEUE="1",
    )
    env.pop("OLLAMA_API_KEY", None)
    try:
        process = subprocess.Popen(
            [binary, "serve"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL
        )
    except OSError as exc:
        raise RuntimeErrorLocal("Could not launch Ollama. Run balaji doctor.") from exc
    try:
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if is_running():
                yield True
                return
            if process.poll() is not None:
                break
            time.sleep(0.25)
        raise RuntimeErrorLocal("Ollama did not become ready. Run balaji doctor or start it manually.")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def model_verified(spec: ModelSpec, models: list[InstalledModel]) -> bool:
    return any(
        item.name == spec.name and item.digest.removeprefix("sha256:") == spec.manifest_sha256 for item in models
    )


def pull_model(spec: ModelSpec, progress: Callable[[str], None]) -> None:
    """Use Ollama's content-addressed pull protocol; success includes digest verification."""
    complete = False
    last_message = ""
    try:
        with _request("/api/pull", {"model": spec.name, "stream": True}, timeout=120) as response:
            for line in response:
                if not line.strip():
                    continue
                item = json.loads(line)
                if item.get("error"):
                    raise RuntimeErrorLocal(str(item["error"]))
                status = item.get("status", "")
                total, completed = item.get("total", 0), item.get("completed", 0)
                message = f"{status} ({min(100, completed * 100 // total)}%)" if total else status
                if message != last_message:
                    progress(message)
                    last_message = message
                if status == "success":
                    complete = True
                    break
    except (OSError, ValueError, TypeError) as exc:
        raise RuntimeErrorLocal("Model download interrupted. Re-run balaji setup to resume with Ollama.") from exc
    if not complete or not model_verified(spec, installed_models()):
        raise RuntimeErrorLocal("Model download was incomplete or the installed manifest differs from the catalog.")


def require_local_model(name: str) -> InstalledModel:
    """Refuse absent, cloud-backed or unexpectedly changed catalog models."""
    from .model_registry import find_model

    config.validate_model_name(name)
    models = installed_models()
    normalized = name if ":" in name.rsplit("/", 1)[-1] else name + ":latest"
    match = next((model for model in models if model.name in {name, normalized}), None)
    if match is None:
        raise RuntimeErrorLocal(f"Local model {name} is unavailable. Run balaji setup or select an installed model.")
    spec = find_model(name)
    if spec and not model_verified(spec, models):
        raise RuntimeErrorLocal(f"Local model {name} has an unexpected manifest digest. Run balaji setup.")
    return match
