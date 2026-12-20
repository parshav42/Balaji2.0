"""Unambiguous offline local reads routed through the trusted MCP dispatcher."""
from __future__ import annotations

import re

from .inference_types import Cancellation
from .mcp import dispatcher, state
from .mcp.router import execute
from .mcp.types import Caller, Outcome

_TIME = {"what time is it", "what is the time", "what's the time", "current time", "/time"}
_TASKS = {"show my tasks", "list my tasks", "what are my tasks", "show my pending tasks", "/tasks"}
_MEMORY = {"show my saved memories", "show my memories", "list my memories", "/memory"}
_STATUS = {"check system status", "show system status", "system status", "/status"}


def route(question: str, cancel: Cancellation | None = None, *, caller: Caller | None = None,
          approval: dispatcher.Approval | None = None, defer: bool = True) -> Outcome | None:
    cancel = cancel or Cancellation()
    caller = caller or state.local_caller("local")
    cancel.check()
    command = " ".join(question.strip().split()).rstrip("?!." ).casefold()

    def invoke(name: str, args: dict) -> Outcome:
        return dispatcher.invoke(name, args, caller, approval=approval, cancel=cancel, defer=defer)

    write = re.fullmatch(r"(?:/task |create a task to |add a task to )(.+)", question.strip(), re.IGNORECASE)
    if write:
        return invoke("create_task", {"description": write[1]})
    remember = re.fullmatch(r"(?:/remember )(.+)", question.strip(), re.IGNORECASE)
    if remember:
        return invoke("remember_fact", {"fact": remember[1]})
    if command.startswith("/capability "):
        return execute(command.partition(" ")[2], {}, caller, cancel=cancel, approval=approval)
    if command.startswith(("remind me ", "balaji, remind me ")):
        from .scheduler import natural_reminder

        if reminder := natural_reminder(question):
            due, title = reminder
            return invoke("schedule__reminder", {"due": due, "title": title})
    if command.startswith("/workflow "):
        from .workflows import run

        return run(question.strip().partition(" ")[2], {}, caller, approval=approval, cancel=cancel)
    if command.startswith("/open-file "):
        return invoke("linux__open_file", {"path": question.strip().partition(" ")[2]})
    if command.startswith("find my resume") and "summarize" in command:
        found = invoke("files__find_files", {"query": "resume"})
        if not found.ok or found.pending:
            return found
        paths = (found.data or {}).get("paths", [])
        if len(paths) != 1:
            return Outcome("failure", "Select one matching resume: " + "\n".join(paths))
        return invoke("documents__summarize", {"path": paths[0]})
    if command.startswith("/tasks-xlsx "):
        return invoke("documents__generate", {"path": question.strip().partition(" ")[2], "tasks": True})
    if "excel" in command and "tasks" in command and "create" in command:
        from pathlib import Path

        from . import config

        roots = config.load_settings().file_roots
        if len(roots) == 1:
            return invoke("documents__generate", {"path": str(Path(roots[0]) / "daily_tasks.xlsx"), "tasks": True})
        return Outcome("failure", "Choose an approved output path using /tasks-xlsx PATH.")
    website = re.fullmatch(r"open (https?://\S+)", question.strip(), re.IGNORECASE)
    if website:
        return invoke("browser__open", {"url": website[1]})
    launch = re.fullmatch(r"(?:open application |launch |open )(.+)", question.strip().rstrip("?!."), re.IGNORECASE)
    if launch and not launch[1].startswith(("/", "~", "http")):
        return invoke("linux__open_application", {"application": launch[1]})
    if command in {"how much ram is available", "how much memory is available", "check battery status", "check disk usage", "check cpu usage"}:
        return invoke("linux__system_info", {})
    if command in _TIME:
        return invoke("get_current_time", {})
    if command in _TASKS:
        return invoke("list_tasks", {})
    if command in _MEMORY:
        return invoke("search_memory", {})
    if command in _STATUS:
        return invoke("system_status", {})
    memory = re.fullmatch(r"(?:/memory |search my (?:saved )?memories for )(.+)", question.strip(), re.IGNORECASE)
    if memory:
        return invoke("search_memory", {"keyword": memory[1]})
    documents = re.fullmatch(r"(?:/search |search my documents for )(.+)", question.strip(), re.IGNORECASE)
    if documents:
        return invoke("search_documents", {"query": documents[1], "semantic": False})
    if command in {"search my documents", "/search"}:
        return Outcome("success", "What should I search for? Use /search followed by a keyword.")
    if command.startswith("/"):
        return Outcome("denied", "Unsupported capability. Use /help for local commands or balaji tools list.")
    return None
