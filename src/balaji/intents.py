"""Unambiguous local read commands that require no language model."""
from __future__ import annotations

import re

from . import hardware, inference, tools
from .inference_types import Cancellation
from .resource_manager import active_workload, profile_for

_TIME = {"what time is it", "what is the time", "what's the time", "current time", "/time"}
_TASKS = {"show my tasks", "list my tasks", "what are my tasks", "show my pending tasks", "/tasks"}
_MEMORY = {"show my saved memories", "show my memories", "list my memories", "/memory"}
_STATUS = {"check system status", "show system status", "system status", "/status"}


def route(question: str, cancel: Cancellation | None = None) -> str | None:
    cancel = cancel or Cancellation()
    cancel.check()
    command = " ".join(question.strip().split()).rstrip("?!.").casefold()
    if command in _TIME:
        return tools.execute_tool("get_current_time", {})
    if command in _TASKS:
        return tools.execute_tool("list_tasks", {})
    if command in _MEMORY:
        return tools.execute_tool("search_memory", {})
    if command in _STATUS:
        report = hardware.resources()
        profile = profile_for(report.total_ram)
        running = inference.health(cancel)
        return (f"CPU {report.cpu_percent:.0f}% | RAM {report.available_ram / hardware.GIB:.2f} of "
                f"{report.total_ram / hardware.GIB:.2f} GiB available | "
                f"Swap {report.swap_used / hardware.GIB:.2f} GiB used | "
                f"Profile {profile.name} | Ollama {'available' if running else 'unavailable'} | "
                f"AI workload {active_workload() or 'idle'}")
    memory = re.fullmatch(r"(?:/memory |search my (?:saved )?memories for )(.+)", question.strip(), re.IGNORECASE)
    if memory:
        return tools.execute_tool("search_memory", {"keyword": memory[1]})
    documents = re.fullmatch(r"(?:/search |search my documents for )(.+)", question.strip(), re.IGNORECASE)
    if documents:
        return tools.search_documents(documents[1], semantic=False, cancel=cancel)
    if command in {"search my documents", "/search"}:
        return "What should I search for? Use /search followed by a keyword."
    return None
