"""Small protocol-independent types for trusted tool dispatch."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Literal

Status = Literal["success", "denied", "failure", "cancelled", "unknown", "pending"]
Mode = Literal["deny", "ask", "once", "session", "always"]


@dataclass(frozen=True)
class Outcome:
    status: Status
    text: str
    data: dict | None = None
    pending: dict | None = None
    execution_id: str = ""
    duration_ms: int = 0
    verification: str = "not_run"
    state: str = ""
    error: str | None = None
    tool_id: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "success"


@dataclass(frozen=True)
class Caller:
    authority: str
    session: str


@dataclass(frozen=True)
class Tool:
    server: str
    name: str
    description: str
    schema: dict
    scope: str
    read: bool
    fingerprint: str
    destination: str
    hidden: bool = False
    version: str = "1.0"
    title: str | None = None
    output_schema: dict = field(default_factory=lambda: {"type": "object"})
    permissions: tuple[str, ...] = ()
    timeout: float = 12.0
    memory_bytes: int = 0
    network: bool = False
    risk: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = "LOW"
    side_effect: Literal["read", "reversible", "external", "irreversible"] = "read"
    cancellable: bool = True
    platforms: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = ()
    provider: Literal["native", "api", "mcp", "browser", "accessibility", "vision", "platform"] = "native"
    mcp_operation: Literal["tool", "resource", "prompt"] = "tool"
    mcp_target: str = ""
    handler: Callable[..., Any] | None = field(default=None, compare=False, repr=False)
    verifier: Callable[..., Any] | None = field(default=None, compare=False, repr=False)

    @property
    def required_permissions(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys((self.scope, *self.permissions, *(("network.access",) if self.network else ()))))

    @property
    def confirmation_required(self) -> bool:
        return self.network or not self.read or self.risk in {"HIGH", "CRITICAL"} or self.side_effect != "read"

    def metadata(self) -> dict:
        return {
            "id": self.id,
            "name": self.display_name,
            "title": self.title or self.name.replace("_", " "),
            "server": self.server,
            "description": self.description,
            "version": self.version,
            "input_schema": self.schema,
            "output_schema": self.output_schema,
            "permissions": list(self.required_permissions),
            "timeout": self.timeout,
            "memory_bytes": self.memory_bytes,
            "network": self.network,
            "risk": self.risk,
            "side_effect": self.side_effect,
            "cancellable": self.cancellable,
            "platforms": list(self.platforms),
            "capabilities": list(self.capabilities),
            "provider": self.provider,
        }

    @property
    def id(self) -> str:
        return f"{self.server}__{self.name}"

    @property
    def display_name(self) -> str:
        return self.name if self.server == "builtin" else self.id

    def model_schema(self) -> dict:
        schema = deepcopy(self.schema)
        if self.server == "builtin" and self.name == "search_documents":
            schema = {**schema, "properties": {k: v for k, v in schema["properties"].items() if k != "query_embedding"}}
        if self.server != "builtin" and self.handler is None:

            def strip_annotations(value):
                if isinstance(value, dict):
                    for key in tuple(value):
                        if key in {"description", "title", "examples", "default", "$comment"}:
                            del value[key]
                        elif key in {"properties", "$defs", "definitions"} and isinstance(value[key], dict):
                            for child in value[key].values():
                                strip_annotations(child)
                        elif key not in {"enum", "const", "required"}:
                            strip_annotations(value[key])
                elif isinstance(value, list):
                    for item in value:
                        strip_annotations(item)

            strip_annotations(schema)
        return {
            "type": "function",
            "function": {"name": self.id, "description": self.description, "parameters": schema},
        }


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class ToolError(RuntimeError):
    """Transport or policy failure containing only a safe, fixed diagnostic."""

    def __init__(self, reason: str, status: Status = "failure", *, dispatched: bool = False) -> None:
        super().__init__(reason)
        self.status = status
        self.dispatched = dispatched


def validate_schema(schema: dict) -> None:
    from jsonschema import Draft202012Validator

    try:
        if not isinstance(schema, dict) or schema.get("type") != "object" or len(canonical(schema).encode()) > 32768:
            raise ToolError("invalid_tool_schema")
    except (ValueError, TypeError, RecursionError) as exc:
        raise ToolError("invalid_tool_schema") from exc
    # Remote schema resolution must never perform network access.
    nodes = 0

    def walk(value: object, depth: int = 0) -> None:
        nonlocal nodes
        nodes += 1
        if depth > 24 or nodes > 2048:
            raise ToolError("invalid_tool_schema")
        if isinstance(value, dict):
            for key, item in value.items():
                if key in {"$ref", "$dynamicRef", "$recursiveRef"}:
                    raise ToolError("unsupported_schema_reference")
                if key in {"pattern", "patternProperties", "format", "$schema"}:
                    raise ToolError("unsupported_schema_pattern")
                walk(item, depth + 1)
        elif isinstance(value, list):
            for item in value:
                walk(item, depth + 1)

    walk(schema)
    # Only explicitly declared fields can be sent. External schemas which allow arbitrary
    # properties still have the client-side unknown-property check below.
    try:
        Draft202012Validator.check_schema(schema)
    except Exception as exc:
        raise ToolError("invalid_tool_schema") from exc


def validate_arguments(tool: Tool, arguments: object, *, internal: bool = False) -> dict:
    from jsonschema import Draft202012Validator

    if not isinstance(arguments, dict) or any(not isinstance(key, str) for key in arguments):
        raise ToolError("invalid_arguments", "denied")
    schema = tool.schema
    if not internal and tool.server == "builtin" and tool.name == "search_documents":
        schema = tool.model_schema()["function"]["parameters"]
    normalized = dict(arguments)
    if tool.server == "builtin":
        for key, value in normalized.items():
            if isinstance(value, str):
                normalized[key] = value.strip()
    try:
        if len(canonical(normalized).encode()) > (131072 if internal else 16384):
            raise ToolError("arguments_too_large", "denied")
        if set(normalized) - set(schema.get("properties", {})):
            raise ToolError("unexpected_arguments", "denied")
        if not Draft202012Validator(schema).is_valid(normalized):
            raise ToolError("invalid_arguments", "denied")
    except (TypeError, ValueError, RecursionError) as exc:
        raise ToolError("invalid_arguments", "denied") from exc
    return normalized


def valid_server_id(value: str) -> bool:
    return re.fullmatch(r"[a-z][a-z0-9-]{0,31}", value) is not None


def valid_tool_name(value: str) -> bool:
    return re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", value) is not None
