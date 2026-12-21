"""Trusted local implementations used by the packaged MCP server.

String-returning legacy helpers remain available to trusted Python callers.
Agent entry points use the MCP permission dispatcher.
"""

from __future__ import annotations

import os
import re
import socket
import time
from collections.abc import Callable
from datetime import datetime

import psutil

from . import storage
from .inference_types import Cancellation
from .mcp.catalog import BUILTINS
from .mcp.types import Outcome, ToolError, validate_arguments

SECRET_RE = re.compile(
    r"\b(password|passphrase|otp|api[ -]?key|private[ -]?key|cvv|secret token|access token)\b", re.IGNORECASE
)


def _time() -> Outcome:
    return Outcome("success", datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z"))


def _date() -> Outcome:
    now = datetime.now().astimezone()
    return Outcome(
        "success",
        now.strftime("%A, %d %B %Y"),
        {"date": now.strftime("%Y-%m-%d"), "timezone": str(now.tzinfo), "retrieved_at": now.isoformat()},
    )


def _timezone() -> Outcome:
    from . import config

    now = datetime.now().astimezone()
    settings = config.load_settings()
    timezone_name = settings.timezone or os.environ.get("TZ") or str(now.tzinfo)
    return Outcome(
        "success",
        f"Timezone: {timezone_name}",
        {"timezone": timezone_name, "utc_offset": now.strftime("%z"), "retrieved_at": now.isoformat()},
    )


def _uptime() -> Outcome:
    now = time.time()
    seconds = max(0, int(now - psutil.boot_time()))
    days, remainder = divmod(seconds, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes = remainder // 60
    return Outcome(
        "success",
        f"System uptime: {days}d {hours}h {minutes}m",
        {"uptime_seconds": seconds, "retrieved_at": datetime.now().astimezone().isoformat()},
    )


def _network_status() -> Outcome:
    from . import config

    interfaces = []
    for name in psutil.net_if_addrs():
        stats = psutil.net_if_stats().get(name)
        if stats and stats.isup:
            interfaces.append(name)
    configured = config.load_settings().network_mode
    internet = False
    if configured == "online":
        try:
            socket.create_connection(("1.1.1.1", 53), timeout=0.5).close()
            internet = True
        except OSError:
            pass
    return Outcome(
        "success",
        "Network policy: "
        f"{configured}. Active interfaces: {', '.join(interfaces) or 'none'}. "
        f"Internet connectivity: {'available' if internet else 'not verified'}.",
        {
            "configured_mode": configured,
            "active_interfaces": interfaces,
            "internet_connectivity": "available" if internet else "not_verified",
            "retrieved_at": datetime.now().astimezone().isoformat(),
        },
    )


def _remember(fact: str) -> Outcome:
    from .rag import sensitive_content

    if sensitive_content(fact):
        return Outcome("denied", "Refused to store information that appears to contain credentials.")
    idx = storage.add_note(fact)
    return Outcome("success", f"Saved memory #{idx}.", {"id": idx})


def _memory(keyword: str = "") -> Outcome:
    rows = storage.notes(keyword, limit=30)
    text = "\n".join(f"#{row['id']}: {row['fact']}" for row in rows[:10]) or "No matching memories."
    return Outcome("success", text, {"memories": rows})


def _create(description: str) -> Outcome:
    idx = storage.add_task(description)
    return Outcome("success", f"Created task #{idx}: {description}", {"id": idx})


def _tasks(include_done: bool = False) -> Outcome:
    rows = storage.tasks(include_done=include_done)
    text = "\n".join(f"#{row['id']}: {row['description']}" for row in rows[:30]) or "No pending tasks."
    return Outcome("success", text, {"tasks": rows})


def _complete(task_id: int) -> Outcome:
    if not storage.finish_task(task_id):
        return Outcome("failure", f"No pending task #{task_id}.")
    return Outcome("success", f"Completed task #{task_id}.", {"id": task_id})


def _documents(
    query: str,
    semantic: bool = True,
    top_k: int = 4,
    query_embedding: list | None = None,
    *,
    cancel: Cancellation | None = None,
    host_embedding: bool = False,
) -> Outcome:
    from .rag import retrieve

    hits = retrieve(
        query, top_k=top_k, semantic=semantic and not host_embedding, query_vector=query_embedding, cancel=cancel
    )
    text = "\n\n".join(f"Source: [{h['citation']}]\n{h['content']}" for h in hits)
    return Outcome("success", text or "No matching local document passages.", {"hits": hits})


def _system_status() -> Outcome:
    from . import hardware, runtime
    from .resource_manager import active_workload, profile_for

    report = hardware.resources()
    profile = profile_for(report.total_ram)
    running = runtime.is_running()
    return Outcome(
        "success",
        f"CPU {report.cpu_percent:.0f}% | RAM {report.available_ram / hardware.GIB:.2f} of "
        f"{report.total_ram / hardware.GIB:.2f} GiB available | "
        f"Swap {report.swap_used / hardware.GIB:.2f} GiB used | "
        f"Profile {profile.name} | Ollama {'available' if running else 'unavailable'} | "
        f"AI workload {active_workload() or 'idle'}",
    )


def _list_documents() -> Outcome:
    return Outcome("success", "Local document metadata.", {"documents": storage.documents()})


_IMPLEMENTATIONS: dict[str, Callable[..., Outcome]] = {
    "get_current_time": _time,
    "get_current_date": _date,
    "get_timezone": _timezone,
    "get_uptime": _uptime,
    "get_network_status": _network_status,
    "remember_fact": _remember,
    "search_memory": _memory,
    "create_task": _create,
    "list_tasks": _tasks,
    "complete_task": _complete,
    "search_documents": _documents,
    "system_status": _system_status,
    "list_documents": _list_documents,
}


def perform(name: str, args: object, *, internal: bool = False, cancel: Cancellation | None = None) -> Outcome:
    tool = BUILTINS.get(name)
    if tool is None:
        return Outcome("denied", "Rejected: unknown tool.")
    try:
        normalized = validate_arguments(tool, args, internal=internal)
    except ToolError:
        return Outcome("denied", "Rejected: invalid tool arguments.")
    if cancel:
        cancel.check()
    if name == "search_documents":
        return _documents(**normalized, cancel=cancel, host_embedding=internal)
    return _IMPLEMENTATIONS[name](**normalized)


def get_current_time() -> str:
    return _time().text


def remember_fact(fact: str) -> str:
    return perform("remember_fact", {"fact": fact}).text


def search_memory(keyword: str = "") -> str:
    return perform("search_memory", {"keyword": keyword[:150] if isinstance(keyword, str) else keyword}).text


def create_task(description: str) -> str:
    return perform("create_task", {"description": description}).text


def list_tasks() -> str:
    return _tasks().text


def complete_task(task_id: int) -> str:
    return perform("complete_task", {"task_id": task_id}).text


def search_documents(query: str, *, semantic: bool = True, cancel: Cancellation | None = None) -> str:
    return perform("search_documents", {"query": query, "semantic": semantic}, cancel=cancel).text


TOOL_MAP = {
    function.__name__: function
    for function in (
        get_current_time,
        remember_fact,
        search_memory,
        create_task,
        list_tasks,
        complete_task,
        search_documents,
    )
}
MUTATING = {name for name, tool in BUILTINS.items() if not tool.read}
SCHEMAS = [
    {**tool.model_schema(), "function": {**tool.model_schema()["function"], "name": tool.name}}
    for tool in BUILTINS.values()
    if not tool.hidden
]


def execute_tool(name: str, args: dict, *, cancel: Cancellation | None = None) -> str:
    return perform(name, args, cancel=cancel).text


def verify(name: str, args: dict, result: Outcome, cancel: Cancellation) -> bool:
    """Read persisted effects for native mutations, and confirm observed native reads."""
    cancel.check()
    if name in {"create_task", "complete_task", "remember_fact"}:
        data = result.data or {}
        with storage.connection() as db:
            if name == "remember_fact":
                row = db.execute("SELECT fact FROM notes WHERE id=?", (data.get("id"),)).fetchone()
                return bool(row and row["fact"] == args["fact"])
            row = db.execute("SELECT description,completed FROM tasks WHERE id=?", (data.get("id"),)).fetchone()
            return bool(
                row
                and (
                    row["description"] == args["description"]
                    if name == "create_task"
                    else row["completed"] and data.get("id") == args["task_id"]
                )
            )
    return result.ok
