"""Optional global shortcuts using X11 grabs or the Wayland portal."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from threading import Event, Thread
from uuid import uuid4

from . import config
from .capabilities.linux import session


def x11(stop: Event, emit: Callable[[str], None], status: Callable[[str], None]) -> None:
    from Xlib import XK, X, display  # type: ignore[import-untyped]

    connection = display.Display()
    root = connection.screen().root
    settings = config.load_settings()
    grabs = {}
    errors = []
    connection.set_error_handler(lambda error, request: errors.append(error))
    try:
        for action, shortcut in (("activate", settings.activate_shortcut), ("stop", settings.stop_shortcut)):
            parts = shortcut.split("+")
            key = connection.keysym_to_keycode(XK.string_to_keysym(parts[-1].lower()))
            modifiers = 0
            for part in parts[:-1]:
                modifiers |= {"Ctrl": X.ControlMask, "Alt": X.Mod1Mask, "Shift": X.ShiftMask, "Super": X.Mod4Mask}[part]
            if not key:
                raise ValueError("Unsupported X11 shortcut")
            grabs[(key, modifiers)] = action
            for extra in (0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask):
                root.grab_key(key, modifiers | extra, False, X.GrabModeAsync, X.GrabModeAsync)
        connection.sync()
        if errors:
            status("X11 shortcut conflict; use tray or balaji activate/stop-task.")
            return
        status("X11 shortcuts registered.")
        while not stop.wait(0.04):
            while connection.pending_events():
                event = connection.next_event()
                if event.type == X.KeyPress:
                    matched = grabs.get((event.detail, event.state & ~(X.LockMask | X.Mod2Mask)))
                    if matched:
                        emit(matched)
    finally:
        root.ungrab_key(X.AnyKey, X.AnyModifier)
        connection.sync()
        connection.close()


async def portal(stop: Event, emit: Callable[[str], None], status: Callable[[str], None]) -> None:
    from dbus_next import Message, MessageType, Variant
    from dbus_next.aio import MessageBus

    bus = await MessageBus().connect()
    destination = "org.freedesktop.portal.Desktop"
    path = "/org/freedesktop/portal/desktop"
    interface = "org.freedesktop.portal.GlobalShortcuts"
    responses: dict[str, list] = {}
    current_session = None

    def receive(message):
        if message.message_type == MessageType.SIGNAL:
            if message.interface == "org.freedesktop.portal.Request" and message.member == "Response":
                responses[message.path] = message.body
            elif (
                message.interface == interface
                and message.member == "Activated"
                and current_session
                and message.body[0] == current_session
                and message.body[1] in {"activate", "stop"}
            ):
                emit(message.body[1])
        return False

    async def call(member, signature, body):
        reply = await bus.call(
            Message(
                destination=destination, path=path, interface=interface, member=member, signature=signature, body=body
            )
        )
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError("GlobalShortcuts portal unavailable or denied")
        return reply.body[0]

    async def response(handle):
        deadline = asyncio.get_running_loop().time() + 90
        while handle not in responses:
            if stop.is_set() or asyncio.get_running_loop().time() > deadline:
                raise RuntimeError("Global shortcut portal request cancelled")
            await asyncio.sleep(0.1)
        code, values = responses.pop(handle)
        if code != 0:
            raise RuntimeError("Global shortcuts denied or conflicting")
        return values

    try:
        await bus.call(
            Message(
                destination="org.freedesktop.DBus",
                path="/org/freedesktop/DBus",
                interface="org.freedesktop.DBus",
                member="AddMatch",
                signature="s",
                body=["type='signal',sender='org.freedesktop.portal.Desktop'"],
            )
        )
        bus.add_message_handler(receive)
        token = uuid4().hex
        handle = await call(
            "CreateSession",
            "a{sv}",
            [{"handle_token": Variant("s", "request" + token), "session_handle_token": Variant("s", "balaji" + token)}],
        )
        values = await response(handle)
        current_session = values["session_handle"].value
        settings = config.load_settings()
        shortcuts = []
        for action, title, key in (
            ("activate", "Activate Balaji", settings.activate_shortcut),
            ("stop", "Stop Balaji", settings.stop_shortcut),
        ):
            shortcuts.append(
                [action, {"description": Variant("s", title), "preferred_trigger": Variant("s", key.upper())}]
            )
        handle = await call(
            "BindShortcuts",
            "oa(sa{sv})sa{sv}",
            [current_session, shortcuts, "", {"handle_token": Variant("s", "bind" + token)}],
        )
        await response(handle)
        status("Wayland portal shortcuts registered.")
        while not stop.is_set():
            await asyncio.sleep(0.2)
    finally:
        if current_session:
            await bus.call(
                Message(
                    destination=destination,
                    path=current_session,
                    interface="org.freedesktop.portal.Session",
                    member="Close",
                )
            )
        bus.disconnect()


def start(stop: Event, emit: Callable[[str], None], status: Callable[[str], None]) -> Thread:
    def worker():
        try:
            if session() == "x11":
                x11(stop, emit, status)
            elif session() == "wayland":
                asyncio.run(portal(stop, emit, status))
            else:
                status("Global shortcut backend unavailable; use command-line activation.")
        except Exception:  # noqa: BLE001 - desktop-specific conflicts must degrade safely
            status("Global shortcuts unsupported or denied; use tray or balaji activate/stop-task.")

    thread = Thread(target=worker, daemon=True, name="balaji-shortcuts")
    thread.start()
    return thread
