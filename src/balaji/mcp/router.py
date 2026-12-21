"""Capability selection and extension contract for trusted providers."""

from __future__ import annotations

from dataclasses import replace
from typing import Literal, Protocol

from balaji.inference_types import Cancellation

from . import dispatcher
from .sdk import inventory
from .types import Caller, Outcome, Tool


class CapabilityProvider(Protocol):
    """Future platform adapters register SDK tools with appropriate scopes."""

    kind: Literal["api", "browser", "accessibility", "vision", "platform"]

    def tools(self) -> list[Tool]: ...


def register_provider(provider: CapabilityProvider) -> list[Tool]:
    """Register capabilities supplied by explicit, trusted platform integration code."""
    registered = []
    try:
        for tool in provider.tools():
            registered.append(inventory.register(replace(tool, provider=provider.kind)))
    except Exception:
        for tool in registered:
            inventory.unregister(tool.id)
        raise
    return registered


def execute(
    capability: str,
    arguments: dict,
    caller: Caller,
    *,
    cancel: Cancellation | None = None,
    approval: dispatcher.Approval | None = None,
) -> Outcome:
    """Choose an eligible native or approved MCP capability, then authorize its exact invocation."""
    from .types import ToolError, validate_arguments

    for tool in inventory.search(capability):
        try:
            validate_arguments(tool, arguments)
        except ToolError:
            continue
        return dispatcher.invoke(tool.id, arguments, caller, cancel=cancel, approval=approval)
    return Outcome("denied", "Unsupported capability: no eligible tool matches this request.")
