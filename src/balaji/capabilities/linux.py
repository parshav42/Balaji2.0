"""Linux platform capabilities with explicit accessibility and clipboard adapters."""
from __future__ import annotations

import configparser
import json
import os
import re
import shutil
import subprocess
from contextlib import suppress
from pathlib import Path
from typing import Any

import psutil

from balaji.inference_types import Cancellation
from balaji.mcp.sdk import register_native
from balaji.mcp.types import Outcome

from . import scopedfs


def command(args: list[str], cancel: Cancellation, data: str | None = None, timeout: int = 5) -> str:
    cancel.check()
    if not shutil.which(args[0]):
        raise ValueError("Required Linux desktop capability is unavailable")
    process = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               text=True, start_new_session=True)
    def stop():
        with suppress(ProcessLookupError):
            process.terminate()
    try:
        with cancel.on_cancel(stop):
            output, _ = process.communicate(data, timeout=timeout)
        cancel.check()
        if process.returncode or len(output) > 131072:
            raise ValueError("Desktop capability failed")
        return output
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()


def session() -> str:
    return os.environ.get("XDG_SESSION_TYPE", "x11" if os.environ.get("DISPLAY") else "unknown").lower()


def info(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(str(Path.home()))
    battery = psutil.sensors_battery()
    data = {"ram_available": memory.available, "ram_total": memory.total, "cpu_percent": psutil.cpu_percent(),
            "disk_free": disk.free, "disk_total": disk.total, "battery_percent": battery.percent if battery else None,
            "session": session(), "desktop": os.environ.get("XDG_CURRENT_DESKTOP", "unknown")}
    text = (f"Available RAM {memory.available / 2**30:.2f} GiB of {memory.total / 2**30:.2f} GiB. "
            f"CPU {data['cpu_percent']}%. Free disk {disk.free / 2**30:.1f} GiB. "
            f"Battery {battery.percent:.0f}%" if battery else
            f"Available RAM {memory.available / 2**30:.2f} GiB of {memory.total / 2**30:.2f} GiB. "
            f"CPU {data['cpu_percent']}%. Free disk {disk.free / 2**30:.1f} GiB. Battery unavailable.")
    return Outcome("success", text, data)


def applications() -> list[dict]:
    dirs = [Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")))]
    dirs.extend(Path(path) for path in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":"))
    result, seen = [], set()
    for base in dirs:
        for path in sorted((base / "applications").glob("*.desktop")):
            if path.name in seen:
                continue
            seen.add(path.name)
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                parser.read(path, encoding="utf-8")
                entry = parser["Desktop Entry"]
                if entry.get("Type") != "Application" or entry.getboolean("Hidden", False) or entry.getboolean("NoDisplay", False):
                    continue
                if not entry.get("Name") or not entry.get("Exec") and not entry.getboolean("DBusActivatable", False):
                    continue
                result.append({"id": path.name, "name": entry["Name"], "path": str(path)})
            except (OSError, KeyError, ValueError, configparser.Error, UnicodeError):
                continue
    return result[:1000]


def list_apps(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    query = args.get("query", "").casefold()
    matches = [app for app in applications() if query in app["name"].casefold() or query in app["id"].casefold()][:30]
    return Outcome("success", "\n".join(f"{app['name']} ({app['id']})" for app in matches) or "No installed application matches.", {"applications": matches})


def launch(args: dict, cancel: Cancellation) -> Outcome:
    query = args["application"].casefold()
    aliases = {"vs code": "visual studio code", "vscode": "visual studio code"}
    query = aliases.get(query, query)
    apps = applications()
    exact = [app for app in apps if query in {app["name"].casefold(), app["id"].casefold()}]
    matches = exact or [app for app in apps if query in app["name"].casefold()]
    if len(matches) != 1:
        return Outcome("failure", "Choose an installed application ID. Matches: " + ", ".join(app["id"] for app in matches[:10]))
    command(["gio", "launch", matches[0]["path"]], cancel)
    return Outcome("success", f"Desktop accepted launch of {matches[0]['name']}.", {"application": matches[0]["id"], "name": matches[0]["name"]})


def verify_launch(args: dict, result: Outcome, cancel: Cancellation) -> bool | None:
    try:
        expected = (result.data or {}).get("name", "").casefold()
        elements = bridge("inspect", {}, cancel)["elements"]
        if expected and any(expected in item["name"].casefold() for item in elements if item["role"] in {"application", "frame", "window"}):
            return True
    except (OSError, ValueError):
        pass
    return None


def open_folder(args: dict, cancel: Cancellation) -> Outcome:
    root, parts = scopedfs.scoped(args["path"])
    path = root.joinpath(*parts)
    with scopedfs.directory(path):
        command(["gio", "open", str(path)], cancel)
    return Outcome("success", f"Desktop accepted folder open: {path}")


def open_file(args: dict, cancel: Cancellation) -> Outcome:
    scopedfs.read_bytes(args["path"])
    command(["gio", "open", args["path"]], cancel)
    return Outcome("success", f"Desktop accepted file open: {args['path']}")


def paste(args: dict, cancel: Cancellation) -> Outcome:
    actual = clipboard(True, {}, cancel)
    expected = args["text"]
    if (actual.data or {}).get("text") != expected:
        return Outcome("denied", "Clipboard changed after approval; inspect it again.")
    return accessibility("text", args, cancel)


def bridge(operation: str, args: dict, cancel: Cancellation) -> dict:
    if session() not in {"wayland", "x11"} or not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        raise ValueError("AT-SPI requires a graphical session with accessibility available")
    script = Path(__file__).with_name("atspi_bridge.py")
    result = json.loads(command(["/usr/bin/python3", "-I", str(script)], cancel, json.dumps({**args, "operation": operation})))
    if "error" in result:
        raise ValueError(result["error"])
    return result


def inspect(args: dict, cancel: Cancellation) -> Outcome:
    data = bridge("inspect", {}, cancel)
    elements = data["elements"]
    if args.get("windows_only"):
        elements = [element for element in elements if element["role"] in {"frame", "window", "dialog", "application"}]
    return Outcome("success", json.dumps(elements, ensure_ascii=False), {"elements": elements})


def accessibility(operation: str, args: dict, cancel: Cancellation) -> Outcome:
    result = bridge(operation, args, cancel)
    if "text" in result:
        return Outcome("success", result["text"], result)
    return Outcome("success" if result.get("accepted") else "failure", "Accessibility action acknowledged." if result.get("accepted") else "Accessibility action unavailable.", result)


def clipboard(read: bool, args: dict, cancel: Cancellation) -> Outcome:
    wayland = session() == "wayland"
    if read:
        cmd = ["wl-paste", "--no-newline"] if wayland else ["xclip", "-selection", "clipboard", "-o"]
        text = command(cmd, cancel)
        return Outcome("success", text[:12000], {"text": text[:12000]})
    cmd = ["wl-copy"] if wayland else ["xclip", "-selection", "clipboard", "-i"]
    command(cmd, cancel, args["text"])
    return Outcome("success", "Clipboard updated.")


def volume(args: dict, cancel: Cancellation) -> Outcome:
    if "percent" in args:
        command(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{args['percent']}%"], cancel)
        return Outcome("success", f"Requested volume {args['percent']}%.")
    raw = command(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], cancel)
    match = re.search(r"Volume:\s*([0-9.]+)", raw)
    if not match:
        return Outcome("failure", "Volume unavailable.")
    percent = round(float(match[1]) * 100)
    return Outcome("success", f"Volume {percent}%.", {"percent": percent})


def register() -> None:
    from functools import partial

    path, text = scopedfs.PATH, scopedfs.TEXT
    target = {"id": {"type": "string", "maxLength": 32}, "name": {"type": "string", "maxLength": 200}}
    percent = {"type": "integer", "minimum": 0, "maximum": 100}
    entries: list[tuple[Any, ...]] = [
        ("system_info", info, {}, [], "system.read", False, None, ("ram", "battery", "disk", "cpu", "system")),
        ("list_applications", list_apps, {"query": text}, [], "system.read", False, None, ("installed applications",)),
        ("open_application", launch, {"application": path}, None, "system.execute", True, verify_launch, ("open application", "launch", "vs code")),
        ("open_folder", open_folder, {"path": path}, None, "desktop.control", True, None, ("open folder",)),
        ("open_file", open_file, {"path": path}, None, "desktop.control", True, None, ("open file",)),
        ("paste_text", paste, {**target, "text": text}, None, "desktop.control", True, lambda a,r,c: bridge("read",a,c)["text"] == a["text"], ("paste text",)),
        ("inspect_desktop", inspect, {"windows_only": {"type": "boolean"}}, [], "desktop.control", False, None, ("window", "accessible", "desktop")),
        ("switch_window", partial(accessibility, "focus"), target, None, "desktop.control", True, lambda a,r,c: bridge("focused",a,c)["accepted"], ("switch window",)),
        ("click_element", partial(accessibility, "click"), target, None, "desktop.control", True, None, ("click button",)),
        ("enter_text", partial(accessibility, "text"), {**target, "text": text}, None, "desktop.control", True, lambda a,r,c: bridge("read",a,c)["text"] == a["text"], ("enter text", "type text")),
        ("read_element", partial(accessibility, "read"), target, None, "desktop.control", False, None, ("read element",)),
        ("read_clipboard", partial(clipboard, True), {}, [], "desktop.control", False, None, ("clipboard",)),
        ("copy_text", partial(clipboard, False), {"text": text}, None, "desktop.control", True, None, ("copy text",)),
        ("get_volume", volume, {}, [], "system.read", False, None, ("volume",)),
        ("set_volume", volume, {"percent": percent}, None, "system.execute", True, lambda a,r,c: (volume({},c).data or {}).get("percent") == a["percent"], ("set volume",)),
    ]
    for name, handler, fields, required, scope, write, verify, words in entries:
        # Sensitive observation requires confirmation and is represented by desktop.control.
        read = not write and scope.endswith(".read")
        register_native(namespace="linux", name=name, description=name.replace("_", " "), version="1",
                        input_schema=scopedfs.schema(fields, required), output_schema={"type": "object"}, permission=scope,
                        read=read, risk="LOW" if read else "HIGH", side_effect="read" if read else "reversible",
                        handler=handler, verifier=verify, platforms=("linux",), provider="platform", capabilities=words)
