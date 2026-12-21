import pytest

from balaji.capabilities import load, scopedfs
from balaji.capabilities.linux import session
from balaji.inference_types import Cancellation
from balaji.mcp import dispatcher, state
from balaji.mcp.sdk import inventory


def test_scoped_files_and_symlink_rejection(tmp_path):
    root = tmp_path / "authorized"
    root.mkdir()
    scopedfs.approve_root(str(root))
    target = root / "note.txt"
    outside = tmp_path / "private.txt"
    outside.write_text("private")
    (root / "link.txt").symlink_to(outside)
    load()
    caller = state.local_caller("files")
    approve = lambda *_: True
    denied = dispatcher.invoke(
        "files__create_file", {"path": str(target), "content": "hello"}, caller, approval=lambda *_: False
    )
    assert not denied.ok and not target.exists()
    result = dispatcher.invoke(
        "files__create_file", {"path": str(target), "content": "hello"}, caller, approval=approve
    )
    assert result.ok and result.verification == "verified" and target.read_text() == "hello"
    with pytest.raises((OSError, RuntimeError)):
        scopedfs.read_bytes(str(root / "link.txt"))
    with pytest.raises(RuntimeError):
        scopedfs.read_bytes(str(outside))
    with pytest.raises(RuntimeError):
        scopedfs.read_bytes(str(root / ".." / "private.txt"))
    moved = root / "moved.txt"
    result = dispatcher.invoke(
        "files__move_file", {"source": str(target), "destination": str(moved)}, caller, approval=approve
    )
    assert result.ok and result.verification == "verified" and moved.read_text() == "hello" and not target.exists()
    found = scopedfs.search({"query": "moved"}, Cancellation())
    assert found.data == {"paths": [str(moved)]}
    assert not dispatcher.invoke(
        "files__create_file", {"path": str(moved), "content": "overwrite"}, caller, approval=approve
    ).ok
    assert moved.read_text() == "hello"


def test_linux_monitor_and_capability_session(monkeypatch):
    load()
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    assert session() == "wayland"
    outcome = dispatcher.invoke("linux__system_info", {}, state.local_caller())
    assert outcome.ok and outcome.data["ram_available"] > 0
    assert inventory.get("linux__click_element").confirmation_required
