"""Unambiguous offline local reads routed through the trusted MCP dispatcher."""

from __future__ import annotations

import os
import re

from .inference_types import Cancellation
from .mcp import dispatcher, state
from .mcp.router import execute
from .mcp.types import Caller, Outcome

_TIME = {"what time is it", "what is the time", "what's the time", "current time", "/time"}
_TASKS = {"show my tasks", "list my tasks", "what are my tasks", "show my pending tasks", "/tasks"}
_MEMORY = {"show my saved memories", "show my memories", "list my memories", "/memory"}
_STATUS = {"check system status", "show system status", "system status", "/status"}
_DATE = {"what is today's date", "what is the date", "today's date", "tell me today's date"}
_UPTIME = {"how long has the computer been on", "what is the system uptime", "check uptime"}
_NETWORK = {"check network status", "check internet status", "are we online", "is the internet available"}
_TIMEZONE = {"what timezone am i in", "what is my timezone", "current timezone"}


def incomplete_application_request(command: str) -> bool:
    return bool(
        re.fullmatch(
            r"(?:(?:please )?(?:(?:can|could|would) you )?)?(?:please )?"
            r"(?:open|launch|start)(?: (?:it|that|this|the app|the application|an app|an application|my app|my application))?",
            command,
        )
    )


def public_info_tool(command: str) -> str | None:
    """Exact offline public reads suitable for lower-risk speech routing."""
    if command in _DATE:
        return "get_current_date"
    if command in _UPTIME:
        return "get_uptime"
    if command in _NETWORK:
        return "get_network_status"
    if command in _TIMEZONE:
        return "get_timezone"
    if command in {
        "how much ram is available",
        "how much memory is available",
        "check battery status",
        "check disk usage",
        "check cpu usage",
    } or re.fullmatch(
        r"(?:check|tell me|show(?: me)?) (?:my |the )?(?:available|free) (?:ram|memory)|how much (?:ram|memory) do i have left",
        command,
    ):
        return "linux__system_info"
    if command in _TIME or re.fullmatch(
        r"(?:tell me|check|what is|what\'s) (?:the )?(?:current |local )?time", command
    ):
        return "get_current_time"
    return None


def route(
    question: str,
    cancel: Cancellation | None = None,
    *,
    caller: Caller | None = None,
    approval: dispatcher.Approval | None = None,
    defer: bool = True,
) -> Outcome | None:
    cancel = cancel or Cancellation()
    caller = caller or state.local_caller("local")
    cancel.check()
    command = " ".join(question.strip().split()).rstrip("?!.").casefold()

    def invoke(name: str, args: dict) -> Outcome:
        from . import voice

        voice.debug_log(f"intent={name} selected_tool={name} arguments={args!r}")
        outcome = dispatcher.invoke(name, args, caller, approval=approval, cancel=cancel, defer=defer)
        voice.debug_log(
            f"execution status={outcome.status} state={outcome.state} verification={outcome.verification} result={outcome.text!r}"
        )
        return outcome

    if incomplete_application_request(command):
        from . import voice

        voice.debug_log("intent=incomplete_application_request selected_tool=none arguments={}")
        return Outcome("failure", "Which application should I open?")
    if re.fullmatch(
        r"(?:open|launch|start|delete|remove|send|share|move|run|save|overwrite)(?: (?:it|that|this|them|the file|the document))?(?: to (?:him|her|them))?",
        command,
    ):
        return Outcome("failure", "Please specify the exact item and destination before I take any action.")
    if command in {
        "read the website title",
        "read the page title",
        "what is the website title",
        "what is the title of this page",
        "read the title of this website",
    }:
        return invoke("browser__title", {})
    if re.fullmatch(r"(?:create|make) (?:an? )?(?:excel (?:file|workbook|spreadsheet)|spreadsheet)", command):
        from pathlib import Path

        from . import config

        roots = config.load_settings().file_roots
        if len(roots) != 1:
            return Outcome("failure", "Which approved directory should contain the spreadsheet?")
        return invoke("documents__generate", {"path": str(Path(roots[0]) / "workbook.xlsx"), "rows": []})
    if re.fullmatch(
        r"(?:remember|remember a fact|remember that|set a reminder|remind me|open a website|prepare an email draft|find a file)",
        command,
    ):
        return Outcome("failure", "Please give the missing details so I can confirm the request.")

    named_task = re.fullmatch(
        r"(?:(?:can|could|would) you )?(?:please )?(?:add|create) a task (?:called|named) (.+)",
        question.strip().rstrip("?!."),
        re.IGNORECASE,
    )
    if named_task:
        return invoke("create_task", {"description": named_task[1]})
    write = re.fullmatch(r"(?:/task |create a task to |add a task to )(.+)", question.strip(), re.IGNORECASE)
    if write:
        return invoke("create_task", {"description": write[1]})
    remember = re.fullmatch(
        r"(?:/remember |remember (?:that )?|save the fact that )(.+)", question.strip(), re.IGNORECASE
    )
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
    if re.fullmatch(
        r"create (?:an? )?excel (?:file|workbook|spreadsheet)(?: (?:containing|with|of|for))? (?:my |(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten) )?(?:daily )?tasks",
        command,
    ):
        from pathlib import Path

        from . import config

        roots = config.load_settings().file_roots
        if len(roots) == 1:
            path = str(Path(roots[0]) / "daily_tasks.xlsx")
            count_match = re.search(
                r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten) (?:daily )?tasks\b", command
            )
            if count_match:
                words = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
                value = count_match[1]
                count = int(value) if value.isdecimal() else words.index(value) + 1
                if not 1 <= count <= 10:
                    return Outcome("failure", "Choose between one and ten suggested daily tasks.")
                suggestions = [
                    "Plan today's priorities",
                    "Complete focused work",
                    "Review progress",
                    "Take a movement break",
                    "Prepare for tomorrow",
                    "Read a useful resource",
                    "Organize workspace",
                    "Review messages",
                    "Practice a skill",
                    "Reflect on the day",
                ]
                return invoke(
                    "documents__generate",
                    {"path": path, "rows": [["Task", "Completed"], *[[task, False] for task in suggestions[:count]]]},
                )
            return invoke("documents__generate", {"path": path, "tasks": True})
        return Outcome("failure", "Choose an approved output path using /tasks-xlsx PATH.")
    draft = re.match(r"(?:prepare|draft|write|compose) (?:an? )?(?:email|mail)\b(.*)", question.strip(), re.IGNORECASE)
    if draft:
        topic = draft[1].strip(" .:")
        if not topic:
            return Outcome("success", "What should the email be about, and who is the intended recipient?")
        topic = re.split(r"\.\s*(?:do not send|don't send)", topic, flags=re.IGNORECASE)[0]
        thanks = re.match(r"(?:thanking|to thank) (.+?)(?: for (.+))?$", topic, re.IGNORECASE)
        if thanks:
            reason = thanks[2] or "your help"
            return Outcome(
                "success",
                f"Subject: Thank you for {reason}\n\nHello,\n\nThank you for {reason}. I appreciate your time and support.\n\nBest regards,\n[Your name]",
            )
        return Outcome(
            "success",
            f"Subject: {topic[:120]}\n\nHello [recipient],\n\nI am writing about {topic}. Please let me know your thoughts.\n\nBest regards,\n[Your name]",
        )
    create_document = re.fullmatch(
        r"(?:create|make) (?:a )?(text document|text file|powerpoint(?: presentation)?)(?: (?:about|with|containing) (.+))?",
        question.strip().rstrip("?!."),
        re.IGNORECASE,
    )
    merge = re.fullmatch(
        r"merge (?:pdfs? )?([\w -]{1,80}\.pdf) and ([\w -]{1,80}\.pdf)", question.strip().rstrip("?!."), re.IGNORECASE
    )
    if create_document or merge:
        from pathlib import Path

        from . import config

        roots = config.load_settings().file_roots
        if len(roots) != 1:
            return Outcome("failure", "Select a single approved output folder first.")
        root = Path(roots[0])
        if merge:
            return invoke(
                "documents__merge_pdfs",
                {"sources": [str(root / name) for name in merge.groups()], "path": str(root / "merged.pdf")},
            )
        assert create_document
        if not create_document[2]:
            return Outcome("failure", "Please include the document text or slide title in your request.")
        presentation = create_document[1].casefold().startswith("powerpoint")
        return invoke(
            "documents__generate",
            {"path": str(root / ("presentation.pptx" if presentation else "note.txt")), "content": create_document[2]},
        )
    title_request = re.fullmatch(
        r"open (https?://\S+) and (?:read|tell me) (?:the |its )?(?:page )?title",
        question.strip().rstrip("?!."),
        re.IGNORECASE,
    )
    if title_request:
        opened = invoke("browser__open", {"url": title_request[1]})
        if not opened.ok or opened.verification != "verified":
            return opened
        cancel.check()
        page_result = invoke("browser__title", {})
        if page_result.ok and (page_result.data or {}).get("url") != (opened.data or {}).get("url"):
            return Outcome("failure", "The page changed. Please check the active tab.")
        return page_result
    website = re.fullmatch(r"open (https?://\S+)", question.strip(), re.IGNORECASE)
    if website:
        return invoke("browser__open", {"url": website[1]})
    close_context = re.fullmatch(
        r"(?:(?:hey )?balaji,? )?(?:please )?(?:(?:can|could|would|will) you )?"
        r"(?:close|exit|quit) (?:the )?(?:application |app )?(?:i just opened|it|that|this)",
        question.strip().rstrip("?! ."),
        re.IGNORECASE,
    )
    if close_context:
        recent = None
        if os.name != "nt":
            from .capabilities.linux import last_open_application

            recent = last_open_application()
        if recent:
            return invoke(
                ("windows__close_application" if os.name == "nt" else "linux__close_application"),
                {"application": recent["id"]},
            )
        namespace = "windows" if os.name == "nt" else "linux"
        return invoke(f"{namespace}__close_application", {})
    close_window = re.fullmatch(
        r"(?:(?:hey )?balaji,? )?(?:please )?(?:(?:can|could|would|will) you )?"
        r"(?:close|exit) (?:this|the current) window",
        question.strip().rstrip("?! ."),
        re.IGNORECASE,
    )
    if close_window:
        namespace = "windows" if os.name == "nt" else "linux"
        return invoke(f"{namespace}__close_application", {})
    close_app = re.fullmatch(
        r"(?:(?:hey )?balaji,? )?(?:please )?(?:(?:can|could|would|will) you )?"
        r"(?:close|exit|quit) (?:my |the )?(?:application |app )?(.+?)(?:,? please| for me)?",
        question.strip().rstrip("?! ."),
        re.IGNORECASE,
    )
    if close_app and not close_app[1].casefold().startswith(("this ", "that ", "it")):
        namespace = "windows" if os.name == "nt" else "linux"
        resolved = dispatcher.invoke(
            f"{namespace}__list_applications",
            {"resolve": close_app[1]} if os.name != "nt" else {"query": close_app[1]},
            caller,
            approval=approval,
            cancel=cancel,
            defer=defer,
        )
        if not resolved.ok or not resolved.data:
            return resolved
        application = resolved.data.get("id") if os.name != "nt" else close_app[1]
        return invoke(f"{namespace}__close_application", {"application": application})
    launch = re.fullmatch(
        r"(?:(?:hey )?balaji,? )?(?:please )?(?:(?:can|could|would|will) you )?(?:please )?"
        r"(?:open|launch|start) (?:my |the )?(?:application |app )?(.+?)(?:,? please| for me)?",
        question.strip().rstrip("?! ."),
        re.IGNORECASE,
    )
    if launch and not launch[1].startswith(("/", "~", "http")):
        resolved = dispatcher.invoke(
            "linux__list_applications", {"resolve": launch[1]}, caller, approval=approval, cancel=cancel, defer=defer
        )
        if not resolved.ok or not resolved.data:
            return resolved
        return invoke("linux__open_application", {"application": resolved.data["id"]})
    if tool := public_info_tool(command):
        return invoke(tool, {})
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
    from . import voice

    voice.debug_log("intent=unmatched; falling back to model planning")
    return None
