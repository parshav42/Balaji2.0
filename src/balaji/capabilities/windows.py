"""Approval-gated Windows UI Automation and Start Menu application discovery."""

from __future__ import annotations

import os
import secrets
import subprocess
import time
from collections.abc import Callable
from importlib import import_module
from pathlib import Path
from threading import RLock
from typing import Any

from balaji.inference_types import Cancellation
from balaji.mcp.sdk import register_native
from balaji.mcp.types import Outcome

from ..platforms.base import PlatformCapabilityError
from . import scopedfs

_targets: dict[str, tuple[float, Any, str, str]] = {}
_lock = RLock()
_MAX_CONTROLS = 80
_ALIASES = {
    "calculator": "calc.exe",
    "notepad": "notepad.exe",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
    "paint": "mspaint.exe",
    "task manager": "taskmgr.exe",
    "settings": "ms-settings:",
    "terminal": "wt.exe",
}
_ACTIONABLE = {
    "Button",
    "CheckBox",
    "ComboBox",
    "Edit",
    "Hyperlink",
    "ListItem",
    "MenuItem",
    "RadioButton",
    "TabItem",
    "TreeItem",
}


def _desktop() -> Any:
    try:
        desktop_module = import_module("pywinauto")
    except ImportError as exc:
        raise PlatformCapabilityError("Install the Windows desktop extra to use UI Automation.") from exc

    return desktop_module.Desktop(backend="uia")


def _start_menu_roots() -> tuple[Path, ...]:
    appdata = Path(os.environ.get("APPDATA", ""))
    programdata = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
    return (
        appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        programdata / "Microsoft" / "Windows" / "Start Menu" / "Programs",
    )


def applications(args: dict, cancel: Cancellation) -> Outcome:
    query = args.get("query", "").strip().casefold()
    matches: list[dict[str, str]] = []
    for root in _start_menu_roots():
        if not root.is_dir():
            continue
        for path in root.rglob("*.lnk"):
            cancel.check()
            if len(matches) >= 1000:
                break
            if query in path.stem.casefold():
                matches.append({"name": path.stem, "path": str(path)})
    unique = {item["path"].casefold(): item for item in matches}
    result = list(unique.values())[:50]
    return Outcome("success", f"Found {len(result)} Windows Start Menu applications.", {"applications": result})


def open_application(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    name = args["application"].strip()
    if not name or len(name) > 160:
        return Outcome("failure", "Application name must be 1–160 characters.")
    alias = _ALIASES.get(name.casefold())
    if alias:
        if alias == "ms-settings:":
            startfile = getattr(os, "startfile", None)
            if startfile is None:
                raise RuntimeError("Windows application launching is unavailable on this operating system.")
            startfile(alias)
        else:
            subprocess.Popen(
                [alias],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
            )
        return Outcome("success", f"Requested Windows application launch: {name}.")

    matches: list[Path] = []
    for root in _start_menu_roots():
        if root.is_dir():
            matches.extend(path for path in root.rglob("*.lnk") if path.stem.casefold() == name.casefold())
    if not matches:
        return Outcome("failure", "No exact Start Menu application match was found.")
    if len(matches) > 1:
        return Outcome(
            "failure",
            "More than one Start Menu application has that name. Use list_applications to choose a unique entry.",
        )
    cancel.check()
    startfile = getattr(os, "startfile", None)
    if startfile is None:
        raise RuntimeError("Windows application launching is unavailable on this operating system.")
    startfile(str(matches[0]))
    return Outcome("success", f"Requested Windows application launch: {matches[0].stem}.")


def inspect(args: dict, cancel: Cancellation) -> Outcome:
    global _targets
    with _lock:
        _targets = {}
    elements = []
    for window in _desktop().windows():
        cancel.check()
        try:
            if not window.is_visible():
                continue
            window_name = window.window_text().strip()
            if not window_name:
                continue
            values = [(window, window_name, "Window", window_name)]
            if not args.get("windows_only"):
                for control in window.descendants():
                    cancel.check()
                    role = str(control.element_info.control_type or "")
                    name = str(control.element_info.name or "").strip()
                    if role in _ACTIONABLE and name:
                        values.append((control, window_name, role, name))
                    if len(values) >= _MAX_CONTROLS:
                        break
            for control, owner, role, name in values:
                identifier = secrets.token_hex(6)
                element = {
                    "id": identifier,
                    "window": owner[:120],
                    "role": role,
                    "name": name[:160],
                    "automation_id": str(getattr(control.element_info, "automation_id", "") or "")[:120],
                }
                elements.append(element)
                with _lock:
                    _targets[identifier] = (time.monotonic() + 60, control, owner, name)
                if len(elements) >= _MAX_CONTROLS:
                    break
            if len(elements) >= _MAX_CONTROLS:
                break
        except (OSError, RuntimeError):
            continue
    if not elements:
        return Outcome("failure", "No visible accessible Windows controls were found.")
    return Outcome("success", "Windows UI Automation snapshot.", {"elements": elements})


def _target(args: dict) -> Any:
    with _lock:
        item = _targets.get(args["id"])
    if not item or item[0] < time.monotonic() or item[3] != args["name"]:
        raise ValueError("The Windows control snapshot is stale. Inspect the desktop again.")
    _, control, owner, name = item
    if not control.is_visible() or control.element_info.name != name:
        raise ValueError("The Windows control changed. Inspect the desktop again.")
    if control.element_info.control_type != "Window" and control.top_level_parent().window_text() != owner:
        raise ValueError("The Windows control belongs to a different window. Inspect the desktop again.")
    return control


def switch_window(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    control = _target(args)
    if control.element_info.control_type != "Window":
        raise ValueError("Choose a window from a fresh desktop snapshot.")
    control.set_focus()
    cancel.check()
    return Outcome("success", f"Focused window: {control.window_text()[:160]}.")


def click_element(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    control = _target(args)
    if control.element_info.control_type not in _ACTIONABLE:
        raise ValueError("Only a named actionable UI Automation control can be clicked.")
    control.click_input()
    cancel.check()
    return Outcome("success", f"Clicked {control.element_info.control_type}: {control.element_info.name[:120]}.")


def enter_text(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    text = args["text"]
    if len(text) > 12000:
        raise ValueError("Text input exceeds the 12000-character limit.")
    control = _target(args)
    if control.element_info.control_type != "Edit":
        raise ValueError("Text can only be entered into an Edit control.")
    control.set_edit_text(text)
    cancel.check()
    return Outcome("success", "Text entered into the selected Windows edit control.")


def close_application(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    name = str(args.get("application", "")).strip()
    observed = inspect({"windows_only": True}, cancel)
    if not observed.ok:
        return observed
    elements = (observed.data or {}).get("elements", [])
    windows = [element for element in elements if element["role"] == "Window"]
    candidates = [
        element
        for element in windows
        if not name
        or name.casefold() in element["window"].casefold()
        or element["window"].casefold() in name.casefold()
    ]
    if not candidates:
        return Outcome("failure", f"I could not verify an open {name or 'window'}.")
    target = candidates[0]
    control = _target(target)
    control.close()
    cancel.check()
    return Outcome("success", f"Closed window: {target['window'][:160]}.", {"name": target["window"]})


def register() -> None:
    target = {"id": {"type": "string", "maxLength": 32}, "name": {"type": "string", "maxLength": 160}}
    text = scopedfs.TEXT
    entries: tuple[
        tuple[str, Callable[[dict, Cancellation], Outcome], dict[str, Any], list[str], str, bool, str], ...
    ] = (
        ("list_applications", applications, {"query": text}, [], "system.read", True, "read"),
        ("open_application", open_application, {"application": text}, ["application"], "system.read", False, "read"),
        ("inspect_desktop", inspect, {"windows_only": {"type": "boolean"}}, [], "desktop.control", False, "reversible"),
        ("switch_window", switch_window, target, ["id", "name"], "desktop.control", False, "reversible"),
        ("click_element", click_element, target, ["id", "name"], "desktop.control", False, "reversible"),
        (
            "enter_text",
            enter_text,
            {**target, "text": text},
            ["id", "name", "text"],
            "desktop.control",
            False,
            "reversible",
        ),
        ("close_application", close_application, {"application": text}, [], "desktop.control", False, "reversible"),
    )
    for name, handler, fields, required, permission, read, side_effect in entries:
        if name == "open_application":
            # Only exact built-in aliases and uniquely matched Start Menu shortcuts launch.
            read, side_effect = True, "read"
        register_native(
            namespace="windows",
            name=name,
            description=name.replace("_", " "),
            version="1",
            input_schema=scopedfs.schema(fields, required),
            output_schema={"type": "object"},
            permission=permission,
            read=read,
            risk="LOW" if read else "HIGH",
            side_effect=side_effect,
            handler=handler,
            platforms=("win32",),
            provider="accessibility"
            if name in {"inspect_desktop", "switch_window", "click_element", "enter_text"}
            else "platform",
            capabilities=("Windows UI Automation",),
        )
