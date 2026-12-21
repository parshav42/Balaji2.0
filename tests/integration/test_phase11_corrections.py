import csv
from datetime import datetime, timedelta

from balaji import agent, scheduler, storage
from balaji.capabilities import load, scopedfs
from balaji.mcp import dispatcher, state


def test_natural_time_memory_ram_and_relative_reminder(tmp_path):
    load()
    for phrase in ("What is the current time?", "Tell me the local time"):
        assert datetime.now().astimezone().strftime("%Y-%m-%d %H:%M") in agent.ask(phrase)["answer"]
    for phrase in ("Check my available memory", "Tell me my free RAM", "How much memory do I have left?"):
        assert "Available RAM" in agent.ask(phrase)["answer"]
    pending = agent.ask("Remember that my favorite programming language is Python", "memory")["pending_approval"]
    assert pending and not storage.notes()
    assert agent.decide_approval(pending["id"], True)["status"] == "approved"
    assert storage.notes()[0]["fact"] == "my favorite programming language is Python"
    before = datetime.now(scheduler.local_zone())
    due, title = scheduler.natural_reminder("Remind me in two minutes to study")
    assert title == "study"
    assert timedelta(seconds=119) <= datetime.fromisoformat(due) - before <= timedelta(seconds=121)


def test_csv_daily_workbook_and_memory_duplicate(tmp_path):
    from openpyxl import load_workbook

    root = tmp_path / "qa"
    root.mkdir()
    scopedfs.approve_root(str(root))
    load()
    caller = state.local_caller()
    result = dispatcher.invoke(
        "documents__generate",
        {"path": str(root / "report.csv"), "rows": [["Name", "Value"], ["a,b", "=1+1"]]},
        caller,
        approval=lambda *_: True,
    )
    assert result.ok and list(csv.reader((root / "report.csv").open()))[-1] == ["a,b", "'=1+1"]
    answer = agent.ask("Create an Excel file containing five daily tasks", approval=lambda *_: True)
    assert "Saved document" in answer["answer"]
    wb = load_workbook(root / "daily_tasks.xlsx", read_only=True)
    assert len(list(wb.active.values)) == 6
    wb.close()
    one = dispatcher.invoke("memory__create", {"fact": "Python"}, caller, approval=lambda *_: True)
    two = dispatcher.invoke("memory__create", {"fact": "Rust"}, caller, approval=lambda *_: True)
    assert one.ok and two.ok
    assert not dispatcher.invoke(
        "memory__update", {"id": two.data["id"], "fact": "Python"}, caller, approval=lambda *_: True
    ).ok
    assert len(storage.notes("Python")) == 1


def test_email_draft_is_local():
    result = agent.ask("Prepare an email thanking a colleague for the test meeting. Do not send it.")
    assert "Subject:" in result["answer"] and "test meeting" in result["answer"]
    assert result["pending_approval"] is None


def test_explicit_session_fact_recall_without_model():
    storage.add_turn("one", "For this conversation the reference marker is sunflower. Reply OK.", "OK.")
    storage.add_turn("two", "For this session the reference marker is rose.", "OK.")
    assert "sunflower" in agent.ask("What is the reference marker I gave you?", "one")["answer"]
    assert "rose" in agent.ask("What is the reference marker I gave you?", "two")["answer"]


def test_xwayland_backend_selection(monkeypatch, tmp_path):
    from balaji import config, desktop_commands

    monkeypatch.delenv("QT_QPA_PLATFORM", raising=False)
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    library = tmp_path / "runtime" / "xcb" / "lib" / "libxcb-cursor.so.0"
    library.parent.mkdir(parents=True)
    library.touch()
    env = desktop_commands.desktop_environment(config.Settings())
    assert env["QT_QPA_PLATFORM"] == "xcb"
    assert str(library.parent) in env["LD_LIBRARY_PATH"]
    assert (
        desktop_commands.desktop_environment(config.Settings(desktop_backend="wayland"))["QT_QPA_PLATFORM"] == "wayland"
    )


def test_index_provenance_distinguishes_same_basename(tmp_path):
    from balaji import rag
    from balaji.capabilities import memory

    load()
    first = tmp_path / "first"
    second = tmp_path / "second"
    for folder, content in ((first, "orchard alpha fruit"), (second, "orchard beta fruit")):
        folder.mkdir()
        (folder / "notes.txt").write_text(content)
        scopedfs.approve_root(str(folder))
        memory.approve_index(str(folder))
    result = dispatcher.invoke("documents__sync_index", {}, state.local_caller(), approval=lambda *_: True)
    assert result.ok
    hits = rag.retrieve("orchard", semantic=False)
    assert len(hits) == 2
    assert {hit["citation"].partition(" chunk")[0] for hit in hits} == {
        str(first / "notes.txt"),
        str(second / "notes.txt"),
    }


def test_reviewed_voice_digest_rejects_invalid_download(tmp_path):
    import pytest

    from balaji import voice

    for name in voice.REVIEWED_PIPER_DIGESTS:
        (tmp_path / name).write_bytes(b"incorrect fake model")
    with pytest.raises(voice.VoiceSetupError, match="differ"):
        voice.verify_reviewed_voice(tmp_path)


def test_scheduled_workflow_permission_and_recovery(tmp_path):
    from zoneinfo import ZoneInfo

    from balaji import workflows

    load()
    root = tmp_path / "scheduled"
    root.mkdir()
    scopedfs.approve_root(str(root))
    file = root / "must-not-create.txt"
    workflows.register(
        {
            "name": "scheduled-write",
            "steps": [{"tool": "files__create_file", "arguments": {"path": str(file), "content": "test"}}],
        }
    )
    due = datetime.now(scheduler.local_zone()) + timedelta(seconds=1)
    identifier = scheduler.add_workflow("scheduled-write", due.isoformat(), {})
    assert scheduler.tick(lambda _: None, now=due.timestamp() + 1)
    assert not file.exists()
    assert next(j for j in scheduler.list_jobs() if j["id"] == identifier)["state"] == "failed"
    job = scheduler.add("reminder", "interrupted", (due + timedelta(seconds=2)).isoformat())
    with storage.connection() as db:
        db.execute("UPDATE scheduled_jobs SET state='running' WHERE id=?", (job,))
    scheduler.recover()
    assert next(j for j in scheduler.list_jobs() if j["id"] == job)["state"] == "uncertain"
    zone = ZoneInfo("America/New_York")
    original = datetime(2026, 3, 7, 9, 0, tzinfo=zone)
    next_due = scheduler.recurring_due(original.timestamp(), str(zone), "daily", original.timestamp() + 1)
    assert datetime.fromtimestamp(next_due, zone).hour == 9


def test_explicit_xcb_uses_local_dependency(monkeypatch):
    from balaji import config, desktop_commands

    library = config.DATA_DIR / "runtime/xcb/lib/libxcb-cursor.so.0"
    library.parent.mkdir(parents=True, exist_ok=True)
    library.touch()
    monkeypatch.delenv("QT_QPA_PLATFORM", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.setenv("LD_LIBRARY_PATH", "/existing")
    for backend in ("auto", "xcb"):
        env = desktop_commands.desktop_environment(config.Settings(desktop_backend=backend))
        assert env["LD_LIBRARY_PATH"] == f"{library.parent}:/existing"


def test_reminder_verification_beyond_first_page():
    load()
    due = datetime.now(scheduler.local_zone()) + timedelta(hours=1)
    for i in range(100):
        scheduler.add("reminder", str(i), due.isoformat())
    result = dispatcher.invoke(
        "schedule__reminder",
        {"title": "later", "due": (due + timedelta(minutes=1)).isoformat()},
        state.local_caller(),
        approval=lambda *_: True,
    )
    assert result.ok and result.verification == "verified"


def test_old_memory_update_verified_by_id():
    load()
    identifier = storage.add_note("original")
    with storage.connection() as db:
        db.executemany("INSERT INTO notes(fact,created_at) VALUES(?,?)", [(str(i), storage.now()) for i in range(500)])
    result = dispatcher.invoke(
        "memory__update", {"id": identifier, "fact": "changed"}, state.local_caller(), approval=lambda *_: True
    )
    assert result.ok and result.verification == "verified"


def test_real_time_memory_expiry():
    import time

    from balaji.capabilities import memory
    from balaji.inference_types import Cancellation

    deadline = time.time() + 1
    storage.add_note("orchid", deadline)
    with storage.connection() as db:
        db.execute(
            "INSERT INTO episodes(session_id,summary,created_at,expires_at) VALUES(?,?,?,?)",
            ("local", "orchid", storage.now(), deadline),
        )
    before = memory.recall({"query": "orchid"}, Cancellation()).data
    assert before["memories"] and before["episodes"]
    time.sleep(max(0, deadline - time.time()) + 0.05)
    assert memory.recall({"query": "orchid"}, Cancellation()).data == {"memories": [], "episodes": []}
    memory.purge_expired()
    with storage.connection() as db:
        assert not db.execute("SELECT id FROM notes UNION ALL SELECT id FROM episodes").fetchall()


def test_crash_during_reminder_does_not_repeat(tmp_path):
    import os
    import subprocess
    import sys

    from balaji import config

    marker = tmp_path / "notification"
    due = datetime.now(scheduler.local_zone()) + timedelta(minutes=1)
    identifier = scheduler.add("reminder", "once", due.isoformat())
    child = """
import os, sys
from pathlib import Path
from balaji import scheduler
def notify(title):
    Path(sys.argv[1]).write_text(title)
    os._exit(73)
scheduler.tick(notify, now=float(sys.argv[2]))
"""
    result = subprocess.run(
        [sys.executable, "-c", child, str(marker), str(due.timestamp() + 1)],
        check=False,
        env=dict(os.environ, BALAJI_DB=str(config.DB_PATH), BALAJI_HOME=str(config.DATA_DIR)),
        timeout=15,
    )
    assert result.returncode == 73 and marker.read_text() == "once"
    scheduler.recover()
    assert not scheduler.tick(lambda _: marker.write_text("duplicate"), now=due.timestamp() + 2)
    assert marker.read_text() == "once"
    assert scheduler.history()[0]["state"] == "uncertain"
    assert scheduler.list_jobs()[0]["id"] == identifier
    assert scheduler.list_jobs()[0]["state"] == "uncertain"
