"""Linux platform capabilities with explicit accessibility and clipboard adapters."""

from __future__ import annotations

import configparser
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import time
from contextlib import suppress
from pathlib import Path
from typing import Any

import psutil

from balaji import config, storage
from balaji.inference_types import Cancellation
from balaji.mcp.sdk import register_native
from balaji.mcp.types import Outcome

from . import scopedfs


def command(args: list[str], cancel: Cancellation, data: str | None = None, timeout: int = 5) -> str:
    cancel.check()
    if not shutil.which(args[0]):
        raise ValueError("Required Linux desktop capability is unavailable")
    process = subprocess.Popen(
        args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        start_new_session=True,
    )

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


def launch_command(args: list[str], cancel: Cancellation) -> None:
    """Wait for the launcher only, without inheritable output pipes."""
    cancel.check()
    process = subprocess.Popen(
        args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
    )
    try:
        with cancel.on_cancel(process.terminate):
            process.wait(timeout=5)
        cancel.check()
        if process.returncode:
            raise ValueError("Desktop launcher returned a failure")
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
    data = {
        "ram_available": memory.available,
        "ram_total": memory.total,
        "cpu_percent": psutil.cpu_percent(),
        "disk_free": disk.free,
        "disk_total": disk.total,
        "battery_percent": battery.percent if battery else None,
        "session": session(),
        "desktop": os.environ.get("XDG_CURRENT_DESKTOP", "unknown"),
    }
    text = (
        f"Available RAM {memory.available / 2**30:.2f} GiB of {memory.total / 2**30:.2f} GiB. "
        f"CPU {data['cpu_percent']}%. Free disk {disk.free / 2**30:.1f} GiB. "
        f"Battery {battery.percent:.0f}%"
        if battery
        else f"Available RAM {memory.available / 2**30:.2f} GiB of {memory.total / 2**30:.2f} GiB. "
        f"CPU {data['cpu_percent']}%. Free disk {disk.free / 2**30:.1f} GiB. Battery unavailable."
    )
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
                if (
                    entry.get("Type") != "Application"
                    or entry.getboolean("Hidden", False)
                    or entry.getboolean("NoDisplay", False)
                ):
                    continue
                if not entry.get("Name") or not entry.get("Exec") and not entry.getboolean("DBusActivatable", False):
                    continue
                result.append({"id": path.name, "name": entry["Name"], "path": str(path)})
            except (OSError, KeyError, ValueError, configparser.Error, UnicodeError):
                continue
    return result[:1000]


def list_apps(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    if args.get("resolve"):
        return resolve_application(args["resolve"])
    query = args.get("query", "").casefold()
    matches = [app for app in applications() if query in app["name"].casefold() or query in app["id"].casefold()][:30]
    return Outcome(
        "success",
        "\n".join(f"{app['name']} ({app['id']})" for app in matches) or "No installed application matches.",
        {"applications": matches},
    )


def resolve_application(value: str) -> Outcome:
    query = value.strip().casefold()
    aliases = {
        "v s code": "visual studio code",
        "v.s. code": "visual studio code",
        "file manager": "files",
        "chrome": "google chrome",
        "vs code": "visual studio code",
        "vscode": "visual studio code",
        "brave": "brave web browser",
        "brave browser": "brave web browser",
        "the brave browser": "brave web browser",
    }
    query = query.removeprefix("the ")
    apps = applications()
    custom = {k.strip().casefold(): v.casefold() for k, v in config.load_settings().application_aliases.items()}
    if (
        query in custom
        and query not in aliases
        and not any(query in {a["name"].casefold(), a["id"].casefold()} for a in apps)
    ):
        query = custom[query]
        apps = [a for a in apps if a["id"].casefold() == query]
    elif not any(a["name"].casefold() == query for a in apps):
        query = aliases.get(query, query)
    if query in {"code editor", "my code editor"}:
        editors = [
            app
            for app in apps
            if app["id"].casefold()
            in {
                "code.desktop",
                "io.elementary.code.desktop",
                "com.microsoft.vscode.desktop",
                "codium.desktop",
                "sublime_text.desktop",
                "kate.desktop",
                "code-oss.desktop",
                "com.visualstudio.code.desktop",
                "com.vscodium.codium.desktop",
            }
            or app["name"].casefold() in {"visual studio code", "vscodium", "sublime text", "kate", "code - oss"}
        ]
        if len(editors) != 1:
            return Outcome("failure", "Which code editor should I open? Specify the installed application name.")
        query = editors[0]["id"].casefold()
    exact = [app for app in apps if query in {app["name"].casefold(), app["id"].casefold()}]
    matches = exact or [app for app in apps if query in app["name"].casefold()]
    if not matches:
        return Outcome("failure", "I couldn't find that application installed. Please check its name.")
    if not exact and len(matches) == 1:
        return Outcome("failure", f"Did you mean {matches[0]['name']}? Please say its full name.")
    if len(matches) != 1:
        return Outcome(
            "failure", "Choose an installed application ID. Matches: " + ", ".join(app["id"] for app in matches[:10])
        )
    app = matches[0]
    return Outcome("success", app["name"], app)


def entry_hash(app: dict) -> str:
    try:
        with Path(app["path"]).open("rb") as handle:
            return hashlib.sha256(handle.read(1024 * 1024)).hexdigest()
    except OSError:
        return ""


def launch(args: dict, cancel: Cancellation) -> Outcome:
    resolved = resolve_application(args["application"])
    if not resolved.ok or not resolved.data:
        return resolved
    app = resolved.data
    identity = app["id"]
    data = {"application": identity, "name": app["name"]}
    fingerprint = entry_hash(app)
    if fingerprint:
        with storage.connection() as db:
            known = db.execute(
                "SELECT 1 FROM application_workflows WHERE desktop_id=? AND entry_hash=? AND strategy='showing-frame-v1'",
                (identity, fingerprint),
            ).fetchone()
        if known and showing(data, cancel):
            return Outcome("success", f"{app['name']} already has an open window.", data)
    try:
        launch_command(["gio", "launch", app["path"]], cancel)
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        return Outcome("failure", f"Could not launch {app['name']}: {exc}")
    return Outcome("success", f"Desktop accepted launch of {app['name']}.", data)


def showing(data: dict, cancel: Cancellation) -> bool | None:
    identity = data["application"].removesuffix(".desktop").casefold()
    names = {identity, data["name"].casefold()}
    names.update(
        {"com.microsoft.vscode": {"code"}, "brave-browser": {"brave", "brave browser", "brave-browser-stable"}}.get(
            identity, set()
        )
    )
    try:
        windows = bridge("windows", {}, cancel).get("windows")
    except (ValueError, OSError, subprocess.TimeoutExpired):
        return None
    if windows is None:
        return None
    return any(app.casefold() in names for app in windows)


def verify_launch(args: dict, result: Outcome, cancel: Cancellation) -> bool | None:
    data = result.data or {}
    for delay in (0, 0.2, 0.4, 0.8, 1.0):
        for _ in range(round(delay * 20)):
            cancel.check()
            time.sleep(0.05)
        cancel.check()
        visible = showing(data, cancel)
        if visible is None:
            return None
        if visible:
            app = resolve_application(data["application"]).data
            if app and (fingerprint := entry_hash(app)):
                with storage.connection() as db:
                    db.execute(
                        "INSERT OR REPLACE INTO application_workflows VALUES(?,?,'open','showing-frame-v1',?)",
                        (app["id"], fingerprint, storage.now()),
                    )
            return True
    return None


def last_open_application() -> dict | None:
    with storage.connection() as db:
        row = db.execute(
            "SELECT desktop_id, entry_hash FROM application_workflows "
            "WHERE task='open' ORDER BY last_verified DESC LIMIT 1"
        ).fetchone()
    if not row:
        return None
    resolved = resolve_application(row["desktop_id"])
    return resolved.data if resolved.ok else None


def close_application(args: dict, cancel: Cancellation) -> Outcome:
    application = str(args.get("application", "")).strip()
    if not application:
        return close_current_window({}, cancel)
    resolved = resolve_application(application)
    if not resolved.ok or not resolved.data:
        return resolved
    app = resolved.data
    identity = app["id"].removesuffix(".desktop").casefold()
    names = {identity, app["name"].casefold()}
    try:
        observed = inspect({"windows_only": True}, cancel)
        if not observed.ok:
            return observed
        elements = (observed.data or {}).get("elements", [])
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return Outcome("failure", "Desktop observation unavailable. Check AT-SPI and compositor support.")
    candidates = [
        element
        for element in elements
        if element.get("role") in {"frame", "window"}
        and any(name in element.get("name", "").casefold() for name in names)
    ]
    if not candidates:
        return Outcome("failure", f"I could not verify an open {app['name']} window.")
    result = accessibility("close", {"id": candidates[0]["id"], "name": candidates[0]["name"]}, cancel)
    if not result.ok:
        return result
    for delay in (0.1, 0.2, 0.4, 0.8):
        cancel.check()
        time.sleep(delay)
        try:
            remaining = bridge("windows", {}, cancel).get("windows", [])
        except (OSError, ValueError, subprocess.TimeoutExpired):
            remaining = None
        if remaining is not None and not any(
            identity in window.casefold() or app["name"].casefold() in window.casefold() for window in remaining
        ):
            return Outcome("success", f"{app['name']} is closed.", {"application": app["id"], "name": app["name"]})
    return Outcome("failure", f"{app['name']} did not close; it may have unsaved work.", {"application": app["id"]})


def close_current_window(args: dict, cancel: Cancellation) -> Outcome:
    try:
        observed = inspect({"windows_only": True}, cancel)
        if not observed.ok:
            return observed
        elements = (observed.data or {}).get("elements", [])
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return Outcome("failure", "Desktop observation unavailable. Check AT-SPI and compositor support.")
    candidates = [
        element for element in elements if element.get("focused") and element.get("role") in {"frame", "window"}
    ]
    if not candidates:
        candidates = [element for element in elements if element.get("role") in {"frame", "window"}]
    if not candidates:
        return Outcome("failure", "I could not identify a window to close.")
    target = candidates[0]
    result = accessibility("close", {"id": target["id"], "name": target["name"]}, cancel)
    if not result.ok:
        return result
    time.sleep(0.2)
    return Outcome("success", f"Closed window: {target['name'][:160]}.", {"name": target["name"]})


def open_folder(args: dict, cancel: Cancellation) -> Outcome:
    root, parts = scopedfs.scoped(args["path"])
    path = root.joinpath(*parts)
    with scopedfs.directory(path):
        launch_command(["gio", "open", str(path)], cancel)
    return Outcome("success", f"Desktop accepted folder open: {path}")


def open_file(args: dict, cancel: Cancellation) -> Outcome:
    scopedfs.read_bytes(args["path"])
    launch_command(["gio", "open", args["path"]], cancel)
    return Outcome("success", f"Desktop accepted file open: {args['path']}")


def paste(args: dict, cancel: Cancellation) -> Outcome:
    actual = clipboard(True, {}, cancel)
    expected = args["text"]
    if (actual.data or {}).get("text") != expected:
        return Outcome("denied", "Clipboard changed after approval; inspect it again.")
    return accessibility("text", args, cancel)


_targets: dict[str, tuple[float, dict]] = {}


def bridge(operation: str, args: dict, cancel: Cancellation) -> dict:
    if session() not in {"wayland", "x11"} or not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        raise ValueError("AT-SPI requires a graphical session with accessibility available")
    if operation not in {"inspect", "windows"}:
        observed = _targets.get(args.get("id", ""))
        if not observed or observed[0] < time.monotonic() or observed[1]["name"] != args["name"]:
            raise ValueError("Stale desktop control. Inspect again.")
        args = {**args, **observed[1]}
    script = Path(__file__).with_name("atspi_bridge.py")
    result = json.loads(
        command(["/usr/bin/python3", "-I", str(script)], cancel, json.dumps({**args, "operation": operation}))
    )
    if "error" in result:
        raise ValueError(result["error"])
    return result


def inspect(args: dict, cancel: Cancellation) -> Outcome:
    global _targets
    _targets = {}
    try:
        data = bridge("inspect", {}, cancel)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return Outcome("failure", "Desktop observation unavailable. Check AT-SPI and compositor support.")
    elements = data["elements"]
    if args.get("windows_only"):
        elements = [element for element in elements if element["role"] in {"frame", "window", "dialog", "application"}]
    compact: list[dict] = []
    targets = {}
    for element in sorted(elements, key=lambda item: not item.get("focused")):
        key = secrets.token_hex(6)
        public = {k: v for k, v in element.items() if k not in {"pid", "object"}}
        public["id"] = key
        if len(json.dumps([*compact, public])) > 3200:
            break
        compact.append(public)
        targets[key] = (time.monotonic() + 60, element)
    _targets = targets
    if not compact:
        return Outcome("failure", "No visible accessible controls exposed by this desktop.")
    return Outcome("success", json.dumps(compact, ensure_ascii=False), {"elements": compact})


def accessibility(operation: str, args: dict, cancel: Cancellation) -> Outcome:
    result = bridge(operation, args, cancel)
    if "text" in result:
        return Outcome("success", result["text"], result)
    return Outcome(
        "success" if result.get("accepted") else "failure",
        "Accessibility action acknowledged." if result.get("accepted") else "Accessibility action unavailable.",
        result,
    )


def clipboard(read: bool, args: dict, cancel: Cancellation) -> Outcome:
    wayland = session() == "wayland"
    required = ("wl-paste" if read else "wl-copy") if wayland else "xclip"

    private = config.DATA_DIR / "runtime" / "clipboard" / "bin" / required
    helper = shutil.which(required) or (str(private) if private.is_file() else None)
    if helper is None:
        return Outcome("failure", f"Clipboard helper {required} is unavailable for this session.")
    if read:
        cmd = [helper, "--no-newline"] if wayland else [helper, "-selection", "clipboard", "-o"]
        try:
            text = command(cmd, cancel)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return Outcome("failure", "Clipboard read is unavailable on this compositor.")
        return Outcome("success", text[:12000], {"text": text[:12000]})
    cmd = [helper] if wayland else [helper, "-selection", "clipboard", "-i"]
    cancel.check()
    process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
        start_new_session=True,
    )
    try:
        with cancel.on_cancel(process.terminate):
            process.communicate(args["text"], timeout=5)
        cancel.check()
        if process.returncode:
            return Outcome("failure", "Clipboard write is unavailable on this compositor.")
    except subprocess.TimeoutExpired:
        return Outcome("failure", "Clipboard helper timed out.")
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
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
        (
            "list_applications",
            list_apps,
            {"query": text, "resolve": path},
            [],
            "system.read",
            False,
            None,
            ("installed applications",),
        ),
        (
            "open_application",
            launch,
            {"application": path},
            None,
            "system.read",
            True,
            verify_launch,
            ("open application", "launch", "vs code"),
        ),
        (
            "close_application",
            close_application,
            {"application": path},
            [],
            "desktop.control",
            True,
            lambda a, r, c: r.status == "success",
            ("close application", "exit application", "close window"),
        ),
        ("open_folder", open_folder, {"path": path}, None, "desktop.control", True, None, ("open folder",)),
        ("open_file", open_file, {"path": path}, None, "desktop.control", True, None, ("open file",)),
        (
            "paste_text",
            paste,
            {**target, "text": text},
            None,
            "desktop.control",
            True,
            lambda a, r, c: bridge("read", a, c)["text"] == a["text"],
            ("paste text",),
        ),
        (
            "inspect_desktop",
            inspect,
            {"windows_only": {"type": "boolean"}},
            [],
            "desktop.control",
            False,
            None,
            ("window", "accessible", "desktop"),
        ),
        (
            "switch_window",
            partial(accessibility, "focus"),
            target,
            None,
            "desktop.control",
            True,
            lambda a, r, c: bridge("focused", a, c)["accepted"],
            ("switch window",),
        ),
        (
            "click_element",
            partial(accessibility, "click"),
            target,
            None,
            "desktop.control",
            True,
            None,
            ("click button",),
        ),
        (
            "enter_text",
            partial(accessibility, "text"),
            {**target, "text": text},
            None,
            "desktop.control",
            True,
            lambda a, r, c: bridge("read", a, c)["text"] == a["text"],
            ("enter text", "type text"),
        ),
        (
            "read_element",
            partial(accessibility, "read"),
            target,
            None,
            "desktop.control",
            False,
            None,
            ("read element",),
        ),
        ("read_clipboard", partial(clipboard, True), {}, [], "desktop.control", False, None, ("clipboard",)),
        (
            "copy_text",
            partial(clipboard, False),
            {"text": text},
            None,
            "desktop.control",
            True,
            lambda a, r, c: (clipboard(True, {}, c).data or {}).get("text") == a["text"],
            ("copy text",),
        ),
        ("get_volume", volume, {}, [], "system.read", False, None, ("volume",)),
        (
            "set_volume",
            volume,
            {"percent": percent},
            None,
            "system.execute",
            True,
            lambda a, r, c: (volume({}, c).data or {}).get("percent") == a["percent"],
            ("set volume",),
        ),
    ]
    for name, handler, fields, required, scope, write, verify, words in entries:
        # Sensitive observation requires confirmation and is represented by desktop.control.
        # Launching a uniquely resolved installed application does not modify user data.
        read = (not write and scope.endswith(".read")) or name == "open_application"
        register_native(
            namespace="linux",
            name=name,
            description=name.replace("_", " "),
            version="1",
            input_schema=scopedfs.schema(fields, required),
            output_schema={"type": "object"},
            permission=scope,
            read=read,
            risk="LOW" if read else "HIGH",
            side_effect="read" if read else "reversible",
            handler=handler,
            verifier=verify,
            platforms=("linux",),
            provider="platform",
            capabilities=words,
        )
