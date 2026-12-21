"""Native extension SDK and shared inventory for native and discovered MCP tools."""

from __future__ import annotations

import sys
from copy import deepcopy
from dataclasses import replace
from threading import RLock

from balaji import config
from balaji.resource_manager import tool_memory_available

from .catalog import BUILTINS
from .types import Tool, ToolError, digest, valid_server_id, valid_tool_name, validate_schema

SCOPES = frozenset(
    {
        "time.read",
        "tasks.read",
        "tasks.write",
        "memory.read",
        "memory.write",
        "documents.read",
        "documents.write",
        "filesystem.read",
        "filesystem.write",
        "system.read",
        "system.execute",
        "network.access",
        "browser.read",
        "browser.write",
        "desktop.control",
        "email.send",
    }
)


class ToolRegistry:
    def __init__(self, builtins: bool = True) -> None:
        self._native = {tool.id: tool for tool in BUILTINS.values()} if builtins else {}
        self._external: dict[tuple[str, str], dict[str, Tool]] = {}
        self._lock = RLock()

    def register(self, tool: Tool) -> Tool:
        if (
            not valid_server_id(tool.server)
            or not valid_tool_name(tool.name)
            or tool.server == "builtin"
            or not tool.description.strip()
            or not tool.version
            or not callable(tool.handler)
            or tool.verifier is not None
            and not callable(tool.verifier)
            or not 0 < tool.timeout <= 300
            or tool.memory_bytes < 0
            or tool.risk not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
            or tool.side_effect not in {"read", "reversible", "external", "irreversible"}
            or tool.provider not in {"native", "api", "browser", "accessibility", "vision", "platform"}
            or not set(tool.required_permissions) <= SCOPES
        ):
            raise ToolError("invalid_tool_definition", "denied")
        validate_schema(tool.schema)
        validate_schema(tool.output_schema)
        if (
            tool.read
            and (
                tool.side_effect != "read"
                or any(not scope.endswith(".read") and scope != "network.access" for scope in tool.required_permissions)
            )
            or not tool.read
            and tool.side_effect == "read"
            or tool.side_effect in {"external", "irreversible"}
            and tool.risk not in {"HIGH", "CRITICAL"}
            or tool.side_effect == "reversible"
            and tool.risk == "LOW"
            or {"system.execute", "email.send", "desktop.control"} & set(tool.required_permissions)
            and tool.risk not in {"HIGH", "CRITICAL"}
        ):
            raise ToolError("inconsistent_tool_permissions", "denied")
        # The version is the developer's assertion of handler identity. Changes to
        # schemas and any execution/permission metadata invalidate older grants.
        tool = replace(
            tool,
            fingerprint=digest(tool.metadata()),
            schema=deepcopy(tool.schema),
            output_schema=deepcopy(tool.output_schema),
        )
        with self._lock:
            if self.get(tool.id) is not None:
                raise ToolError("duplicate_tool_id", "denied")
            self._native[tool.id] = tool
        return tool

    def unregister(self, tool_id: str) -> bool:
        with self._lock:
            if tool_id.startswith("builtin__"):
                raise ToolError("builtin_tool_cannot_be_removed", "denied")
            removed = self._native.pop(tool_id, None) is not None
        if removed and self is inventory:
            from .state import revoke

            revoke(tool_id)
        return removed

    def replace_discovered(self, server: str, tools: list[Tool]) -> None:
        if server == "builtin":
            return
        with self._lock:
            if any(tool.id in self._native for tool in tools) or len({tool.id for tool in tools}) != len(tools):
                raise ToolError("duplicate_tool_id", "denied")
            self._external[(str(config.DB_PATH.resolve()), server)] = {tool.id: tool for tool in tools}

    def forget(self, server: str) -> None:
        with self._lock:
            self._external.pop((str(config.DB_PATH.resolve()), server), None)

    def native(self, tool_id: str) -> Tool | None:
        with self._lock:
            return self._native.get(tool_id)

    def get(self, tool_id: str) -> Tool | None:
        with self._lock:
            return self._native.get(tool_id) or self._external.get(
                (str(config.DB_PATH.resolve()), tool_id.partition("__")[0]), {}
            ).get(tool_id)

    def all(self) -> list[Tool]:
        with self._lock:
            path = str(config.DB_PATH.resolve())
            return [
                *self._native.values(),
                *(tool for (db, _), tools in self._external.items() if db == path for tool in tools.values()),
            ]

    def discover(
        self,
        *,
        permissions: set[str] | None = None,
        platform: str | None = None,
        max_memory_bytes: int | None = None,
        enabled_only: bool = False,
    ) -> list[Tool]:
        from . import state

        return [
            tool
            for tool in self.all()
            if (permissions is None or set(tool.required_permissions) <= permissions)
            and (platform is None or not tool.platforms or platform in tool.platforms)
            and (max_memory_bytes is None or tool.memory_bytes <= max_memory_bytes)
            and (not enabled_only or state.enabled(tool.id))
        ]

    def set_enabled(self, tool_id: str, enabled: bool) -> None:
        from . import state

        if self.get(tool_id) is None:
            raise ToolError("unknown_tool", "denied")
        state.set_enabled(tool_id, enabled)

    def search(self, capability: str, *, eligible: bool = True) -> list[Tool]:
        from . import dispatcher

        candidates = [
            tool
            for tool in self.all()
            if capability.casefold()
            in {item.casefold() for item in (*tool.capabilities, tool.scope, tool.id, tool.name)}
        ]
        if eligible:
            candidates = [tool for tool in candidates if dispatcher.policy(tool).mode != "deny"]
        return self.rank(candidates)

    def rank(self, candidates: list[Tool]) -> list[Tool]:
        from . import client, lifecycle

        preference = {"native": 0, "api": 1, "mcp": 1, "browser": 2, "accessibility": 3, "platform": 3, "vision": 4}
        health = lifecycle.health_snapshot() if candidates else {}

        def score(tool: Tool):
            recent = health.get(tool.id)
            failure_rate = recent["failures"] / recent["samples"] if recent else 0
            latency = recent["mean_duration_ms"] if recent else tool.timeout * 1000
            cold = tool.provider == "mcp" and not client.connected(tool.server)
            return (
                preference[tool.provider],
                ("LOW", "MEDIUM", "HIGH", "CRITICAL").index(tool.risk),
                failure_rate,
                tool.memory_bytes,
                cold,
                latency,
                tool.id,
            )

        return sorted(candidates, key=score)


def available(tool: Tool) -> bool:
    if tool.platforms and sys.platform not in tool.platforms:
        return False
    if tool.network and config.load_settings().network_mode != "online":
        return False
    if tool.provider == "mcp":
        from . import registry

        try:
            registry.authorized(tool.server)
        except ToolError:
            return False
    return tool.memory_bytes == 0 or tool_memory_available(tool.memory_bytes)


inventory = ToolRegistry()


def register_native(
    *,
    namespace: str,
    name: str,
    description: str,
    version: str,
    input_schema: dict,
    output_schema: dict,
    permission: str,
    handler,
    verifier=None,
    **metadata,
) -> Tool:
    """Register trusted in-process Python code. Explicit tool permission is still required."""
    return inventory.register(
        Tool(
            namespace,
            name,
            description,
            input_schema,
            permission,
            metadata.pop("read", True),
            "",
            "Trusted native extension",
            version=version,
            output_schema=output_schema,
            handler=handler,
            verifier=verifier,
            **metadata,
        )
    )
