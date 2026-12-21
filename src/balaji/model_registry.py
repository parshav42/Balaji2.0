"""Verified upstream catalog and conservative hardware-based recommendations."""

from __future__ import annotations

from importlib.resources import files
from typing import Literal

from pydantic import BaseModel, Field

from .hardware import GIB, MIB, Hardware


def estimate_model_bytes(size: int, context_length: int) -> int:
    """Conservative weight, KV cache and runtime-buffer estimate."""
    return int(size * 1.15) + 256 * MIB + context_length * 128 * 1024


class ModelSpec(BaseModel):
    name: str
    parameters_billions: float
    quantization: str
    download_bytes: int = Field(gt=0)
    ram_gib: int
    context_length: int
    manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")

    @property
    def estimated_runtime_bytes(self) -> int:
        return estimate_model_bytes(self.download_bytes, self.context_length)


class Catalog(BaseModel):
    schema_version: Literal[1]
    registry: str
    license: str
    license_source: str
    models: list[ModelSpec]


def catalog() -> Catalog:
    return Catalog.model_validate_json(files("balaji").joinpath("models/llm.json").read_text(encoding="utf-8"))


def find_model(name: str) -> ModelSpec | None:
    return next((model for model in catalog().models if model.name == name), None)


def fits_now(model: ModelSpec, hardware: Hardware) -> bool:
    # Only reported discrete memory is credited; unified/unknown GPU memory isn't double-counted.
    vram = max((gpu.available_vram or 0 for gpu in hardware.gpus), default=0)
    usable_ram = max(0, hardware.available_ram - 384 * MIB)
    return model.estimated_runtime_bytes <= usable_ram + vram


def recommend(hardware: Hardware, installed: set[str] | None = None) -> tuple[ModelSpec, bool]:
    installed = installed or set()
    models = catalog().models
    # Allow for integrated graphics and reserved RAM on nominal 4/8/16 GB computers.
    vram = max((gpu.total_vram or 0 for gpu in hardware.gpus), default=0)
    candidates = [
        model
        for model in models
        if (
            hardware.total_ram >= model.ram_gib * GIB * 0.85
            or (hardware.total_ram >= 3 * GIB and vram >= model.estimated_runtime_bytes)
        )
        and (model.name in installed or hardware.free_model_disk >= model.download_bytes + 256 * MIB)
    ]
    fitting = [model for model in candidates if fits_now(model, hardware)]
    if fitting:
        return fitting[-1], True
    return (candidates[0] if candidates else models[0]), False
