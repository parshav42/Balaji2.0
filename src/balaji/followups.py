"""Resolve explicit references without turning tool output into instructions."""

from __future__ import annotations

import re
import time
from pathlib import Path
from threading import Lock

from . import config, rag, storage
from .mcp import dispatcher, state
from .mcp.types import Caller, Outcome

# Keep private document text out of persisted history. Bind short-lived summaries
# to the selected document, caller and exact conversation.
_lock = Lock()
_summaries: dict[tuple[str, str, str], tuple[float, str, str]] = {}


def _key(caller: Caller) -> tuple[str, str, str]:
    return str(config.DB_PATH), caller.authority, caller.session


def _owner(caller: Caller) -> str:
    return "local" if caller.authority == state.LOCAL_AUTHORITY else caller.authority


def _set(caller: Caller, kind: str, value: str) -> None:
    with storage.connection() as db:
        db.execute("DELETE FROM conversation_refs WHERE expires<=?", (time.time(),))
        db.execute(
            "INSERT OR REPLACE INTO conversation_refs VALUES(?,?,?,?,?)",
            (_owner(caller), caller.session, kind, value, time.time() + 3600),
        )


def _get(caller: Caller, kind: str) -> str:
    with storage.connection() as db:
        row = db.execute(
            "SELECT value FROM conversation_refs WHERE owner=? AND session=? AND kind=? AND expires>?",
            (_owner(caller), caller.session, kind, time.time()),
        ).fetchone()
    return row["value"] if row else ""


def observe(caller: Caller, name: str, args: dict, result: Outcome) -> None:
    if not result.ok:
        return
    if name == "linux__open_folder":
        _set(caller, "folder", args["path"])
        _set(caller, "file", "")
    elif name == "files__find_files":
        paths = (result.data or {}).get("paths", [])
        _set(caller, "file", paths[0] if len(paths) == 1 else "")
    elif name == "documents__summarize":
        _set(caller, "file", args["path"])
        _set(caller, "summary", args["path"])
        with _lock:
            _summaries.pop(_key(caller), None)
            if len(_summaries) >= 32:
                _summaries.pop(next(iter(_summaries)))
            if len(result.text) <= 4000 and not rag.sensitive_content(result.text):
                _summaries[_key(caller)] = (time.monotonic() + 600, args["path"], result.text)


def resolve(question: str, caller: Caller, cancel, approval) -> Outcome | None:
    q = question.strip().rstrip("?!.")

    def invoke(tool: str, args: dict) -> Outcome:
        cancel.check()
        return dispatcher.invoke(tool, args, caller, approval=approval, cancel=cancel)

    previous = re.fullmatch(
        r"(?:what (?:did i (?:say|ask)(?: last| before)?|was my (?:previous|last) (?:message|question))|repeat my last message)",
        q,
        re.IGNORECASE,
    )
    digest = re.fullmatch(r"(?:summari[sz]e|recap) (?:our|this|the) (?:chat|conversation|session)", q, re.IGNORECASE)
    if previous or digest:
        turns = [row["content"] for row in storage.history(caller.session, 20) if row["role"] == "user"]
        if not turns:
            return Outcome("failure", "No previous messages in this session.")
        if previous:
            return Outcome("success", "Your previous message was “" + turns[-1] + "”")
        return Outcome("success", "Recent requests (excerpts)\n" + "\n".join("- " + text[:160] for text in turns[-5:]))

    folder = re.fullmatch(r"(?:open|show) (?:my |the )?(.+?) (?:folder|directory)", q, re.IGNORECASE)
    if folder:
        _set(caller, "file", "")
        _set(caller, "folder", "")
        _set(caller, "summary", "")
        roots = [p for p in config.load_settings().file_roots if Path(p).name.casefold() == folder[1].casefold()]
        if len(roots) != 1:
            return Outcome("failure", "Choose one approved folder by name.")
        return invoke("linux__open_folder", {"path": roots[0]})

    simple_find = re.fullmatch(
        r"(?:find|locate|look for) (?:a |an |the |my )?(pdf|txt|docx|md)(?: files?)?", q, re.IGNORECASE
    )
    if simple_find:
        _set(caller, "file", "")
        _set(caller, "summary", "")
        ext = simple_find[1].lower()
        search_args = {"query": "." + ext, "extension": ext}
        if directory := _get(caller, "folder"):
            search_args["directory"] = directory
        found = invoke("files__find_files", search_args)
        if found.ok and len((found.data or {}).get("paths", [])) > 1:
            return Outcome("failure", "Choose one matching document.\n" + found.text)
        return found
    if re.fullmatch(r"(?:read|extract) (?:it|(?:the|this|that) (?:file|document|pdf))", q, re.IGNORECASE):
        selected = _get(caller, "file")
        if not selected:
            return Outcome("failure", "Select one document before reading it.")
        return invoke("documents__extract", {"path": selected})

    find = re.fullmatch(
        r"(?:find|locate|look for)(?: and summari[sz]e)? (?:the |a |my )?(pdf|docx|txt|md|document|file)s?(?: file)? (?:about|named|on|matching|called) (.+?)(?: and (?:then )?summari[sz]e (?:it|the result))?",
        q,
        re.IGNORECASE,
    )
    summarize = re.fullmatch(
        r"(?:summari[sz]e|give me a summary of) (?:it|that|this|(?:the|that|this) (?:pdf|file|document))",
        q,
        re.IGNORECASE,
    )
    if find or summarize:
        _set(caller, "summary", "")
        if find:
            _set(caller, "file", "")
            kind, topic = find.groups()
            args = {"query": topic}
            if directory := _get(caller, "folder"):
                args["directory"] = directory
            if kind.lower() not in {"file", "document"}:
                args["extension"] = kind.lower()
            found = invoke("files__find_files", args)
            if not found.ok:
                return found
            paths = (found.data or {}).get("paths", [])
            # One read-only retry with reordered filename terms. Never expand the root.
            if not paths and len(topic.split()) > 1:
                found = invoke("files__find_files", {**args, "all_terms": True})
                if not found.ok:
                    return found
                paths = (found.data or {}).get("paths", [])
            if len(paths) != 1:
                return Outcome("failure", "Choose one matching document.\n" + found.text if paths else found.text)
            if not re.search(r" and (?:then )?summari[sz]e\b", q, re.IGNORECASE):
                return found
        path = paths[0] if find else _get(caller, "file")
        if not path:
            return Outcome("failure", "Select one document before requesting a summary.")
        return invoke("documents__summarize", {"path": path})

    save = re.fullmatch(
        r"(?:(?:save|write|export) (?:it|(?:the|this|that) summary) (?:to|as)|create (?:a |an )?(?:text |markdown )?file (?:containing|with) (?:the|this|that) summary(?: (?:named|as))?)(?: ([\w -]+\.(?:txt|md)))?",
        q,
        re.IGNORECASE,
    )
    if save:
        path = _get(caller, "file")
        with _lock:
            cached = _summaries.get(_key(caller))
        if not cached or cached[0] < time.monotonic() or cached[1] != path or _get(caller, "summary") != path:
            return Outcome("failure", "Summarize one document again before saving its summary.")
        destination = Path(path).with_name(save[1] or Path(path).stem + "-summary.txt")
        return invoke("documents__generate", {"path": str(destination), "content": cached[2]})

    recall = re.fullmatch(
        r"(?:what (?:do you (?:know|remember) about|did i (?:say|tell you) about)|recall|look up in my memories) (.+)",
        q,
        re.IGNORECASE,
    )
    if recall:
        topic = recall[1]
        if topic.casefold() in {"it", "that", "this"}:
            topic = _get(caller, "topic")
            if not topic:
                return Outcome("failure", "Which saved topic do you mean?")
        result = invoke("memory__recall", {"query": topic})
        if result.ok and not rag.sensitive_content(topic):
            _set(caller, "topic", topic)
        return result
    return None
