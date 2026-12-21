"""Fixed-operation AT-SPI bridge for distro Python with GI installed."""

from __future__ import annotations

import json
import sys
from typing import Any


def run(request: dict) -> dict:
    import gi  # type: ignore[import-not-found]

    gi.require_version("Atspi", "2.0")
    from gi.repository import Atspi  # type: ignore[import-not-found]

    Atspi.init()
    desktop = Atspi.get_desktop(0)
    operation = request["operation"]
    if operation == "windows":
        windows = []
        for i in range(min(desktop.get_child_count(), 100)):
            app = desktop.get_child_at_index(i)
            if not app:
                continue
            for j in range(min(app.get_child_count(), 16)):
                window = app.get_child_at_index(j)
                if (
                    window
                    and window.get_role() in {Atspi.Role.FRAME, Atspi.Role.WINDOW}
                    and window.get_state_set().contains(Atspi.StateType.SHOWING)
                ):
                    windows.append(app.get_name() or "")
                    break
        return {"windows": windows}
    if operation == "inspect":
        result: list[dict] = []
        queue: list[tuple[Any, list[int], int]] = [(desktop, [], 0)]
        while queue and len(result) < 120:
            node, path, depth = queue.pop(0)
            if node is None:
                continue
            role = node.get_role_name() or ""
            name = (node.get_name() or "")[:200]
            if "password" in role.casefold():
                continue
            states = node.get_state_set()
            if path and name and len(name) <= 100 and states.contains(Atspi.StateType.SHOWING):
                result.append(
                    {
                        "id": ".".join(map(str, path)),
                        "name": name,
                        "role": role,
                        "pid": node.get_process_id(),
                        "object": node.path,
                        "focused": states.contains(Atspi.StateType.FOCUSED),
                        "enabled": states.contains(Atspi.StateType.ENABLED),
                    }
                )
            if depth < 6:
                for index in range(min(node.get_child_count(), 40)):
                    if len(queue) < 200:
                        queue.append((node.get_child_at_index(index), path + [index], depth + 1))
        return {"elements": result}
    path = [int(value) for value in request["id"].split(".")]
    if not 1 <= len(path) <= 7 or any(not 0 <= value < 40 for value in path):
        raise ValueError("invalid accessible target")
    node = desktop
    for index in path:
        node = node.get_child_at_index(index)
        if node is None:
            raise ValueError("accessible target disappeared")
    if (
        node.get_process_id() != request["pid"]
        or node.path != request["object"]
        or node.get_role_name() != request["role"]
        or not node.get_state_set().contains(Atspi.StateType.SHOWING)
    ):
        raise ValueError("Accessible target changed")
    if node.get_name() != request["name"] or "password" in (node.get_role_name() or "").casefold():
        raise ValueError("accessible target changed or is sensitive")
    if operation == "focus":
        return {"accepted": bool(node.grab_focus())}
    if operation == "close":
        for index in range(min(node.get_n_actions(), 20)):
            action = node.get_action_name(index).casefold()
            if action in {"close", "close window", "quit", "exit"}:
                return {"accepted": bool(node.do_action(index))}
        raise ValueError("semantic close unavailable")
    if operation == "focused":
        return {
            "accepted": bool(
                node.get_state_set().contains(Atspi.StateType.FOCUSED)
                or node.get_state_set().contains(Atspi.StateType.ACTIVE)
            )
        }
    if operation == "click":
        for index in range(min(node.get_n_actions(), 20)):
            if node.get_action_name(index).casefold() in {"click", "press", "activate"}:
                return {"accepted": bool(node.do_action(index))}
        raise ValueError("semantic click unavailable")
    if operation == "text":
        return {"accepted": bool(node.set_text_contents(request["text"]))}
    if operation == "read":
        return {"text": Atspi.Text.get_text(node, 0, min(node.get_character_count(), 12000))}
    if operation == "selection":
        if node.get_n_selections() != 1:
            raise ValueError("select one text range first")
        selection = node.get_selection(0)
        return {
            "text": Atspi.Text.get_text(
                node, selection.start_offset, min(selection.end_offset, selection.start_offset + 12000)
            )
        }
    raise ValueError("unsupported accessibility operation")


if __name__ == "__main__":
    try:
        request = json.loads(sys.stdin.read(32768))
        print(json.dumps(run(request), ensure_ascii=False))
    except Exception:  # noqa: BLE001 - bridge errors contain no private UI content
        print(json.dumps({"error": "AT-SPI target or operation unavailable"}))
        sys.exit(1)
