"""Windows global hotkeys registered through the user-session Win32 API."""

from __future__ import annotations

import ctypes
import re
from collections.abc import Callable
from threading import Event, Thread

MODIFIERS = {"ctrl": 0x0002, "control": 0x0002, "alt": 0x0001, "shift": 0x0004, "super": 0x0008, "win": 0x0008}
KEYS = {
    "space": 0x20,
    "enter": 0x0D,
    "escape": 0x1B,
    "tab": 0x09,
    "backspace": 0x08,
    "delete": 0x2E,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pagedown": 0x22,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
}


def parse_shortcut(value: str) -> tuple[int, int]:
    parts = [part.strip().casefold() for part in value.split("+")]
    if len(parts) < 2 or any(not part for part in parts) or len(set(parts)) != len(parts):
        raise ValueError("Use a shortcut with at least one modifier, such as Ctrl+Alt+Space.")
    modifiers = 0
    for modifier in parts[:-1]:
        if modifier not in MODIFIERS:
            raise ValueError("Unsupported Windows shortcut modifier.")
        modifiers |= MODIFIERS[modifier]
    key = parts[-1]
    if key in KEYS:
        virtual_key = KEYS[key]
    elif re.fullmatch(r"[a-z]", key):
        virtual_key = ord(key.upper())
    elif re.fullmatch(r"[0-9]", key):
        virtual_key = ord(key)
    elif re.fullmatch(r"f(?:[1-9]|1[0-9]|2[0-4])", key):
        virtual_key = 0x70 + int(key[1:]) - 1
    else:
        raise ValueError("Unsupported Windows shortcut key.")
    return modifiers, virtual_key


def _run(stop: Event, emit: Callable[[str], None], status: Callable[[str], None]) -> None:
    from ctypes import wintypes

    loader = getattr(ctypes, "WinDLL", None)
    if loader is None:
        raise OSError("The Windows global shortcut API is unavailable on this operating system.")
    user32 = loader("user32", use_last_error=True)
    user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    user32.RegisterHotKey.restype = wintypes.BOOL
    user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.UnregisterHotKey.restype = wintypes.BOOL
    user32.PeekMessageW.argtypes = [
        ctypes.POINTER(wintypes.MSG),
        wintypes.HWND,
        wintypes.UINT,
        wintypes.UINT,
        wintypes.UINT,
    ]
    user32.PeekMessageW.restype = wintypes.BOOL
    from balaji import config

    settings = config.load_settings()
    bindings = (
        (1, "activate", settings.activate_shortcut),
        (2, "stop", settings.stop_shortcut),
    )
    registered: list[int] = []
    try:
        for identifier, _action, shortcut in bindings:
            modifiers, key = parse_shortcut(shortcut)
            if not user32.RegisterHotKey(None, identifier, modifiers | 0x4000, key):
                get_last_error = getattr(ctypes, "get_last_error", lambda: 0)
                status(f"Windows shortcut conflict or denial (error {get_last_error()}).")
                return
            registered.append(identifier)
        status("Windows global shortcuts registered.")
        actions = {identifier: action for identifier, action, _ in bindings}
        message = wintypes.MSG()
        while not stop.wait(0.02):
            while user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 1):
                if message.message == 0x0312 and message.wParam in actions:
                    emit(actions[message.wParam])
    finally:
        for identifier in registered:
            user32.UnregisterHotKey(None, identifier)


def start(stop: Event, emit: Callable[[str], None], status: Callable[[str], None]) -> Thread:
    worker = Thread(target=_run, args=(stop, emit, status), daemon=True, name="balaji-windows-shortcuts")
    worker.start()
    return worker
