from datetime import datetime, timedelta
from threading import Event, Thread

import pytest

from balaji import desktop_ipc, scheduler
from balaji.capabilities import load
from balaji.mcp import dispatcher, state


def test_persistent_reminder_once_and_cancel():
    load()
    future = datetime.now(scheduler.local_zone()) + timedelta(hours=1)
    result = dispatcher.invoke(
        "schedule__reminder",
        {"title": "Study", "due": future.isoformat()},
        state.local_caller(),
        approval=lambda *_: True,
    )
    assert result.ok and result.verification == "verified"
    delivered = []
    assert scheduler.tick(delivered.append, now=future.timestamp() + 1)
    assert not scheduler.tick(delivered.append, now=future.timestamp() + 2)
    assert delivered == ["Study"] and scheduler.history()[0]["state"] == "completed"
    identifier = scheduler.add("reminder", "Cancel me", future.isoformat())
    assert scheduler.cancel_job(identifier)
    assert not scheduler.tick(delivered.append, now=future.timestamp() + 2)


def test_recurring_and_missed_policy():
    future = datetime.now(scheduler.local_zone()) + timedelta(hours=1)
    scheduler.add("reminder", "Daily", future.isoformat(), "daily", "skip")
    delivered = []
    assert scheduler.tick(delivered.append, now=future.timestamp() + 3600)
    assert delivered == [] and scheduler.history()[0]["state"] == "skipped"
    assert scheduler.list_jobs()[0]["due"] > future.timestamp() + 3600


def test_private_desktop_ipc(tmp_path):
    ready = Event()
    received = []
    done = Event()

    def work():
        with desktop_ipc.serve(lambda value: received.append(value) or {"accepted": True}):
            ready.set()
            done.wait(3)

    worker = Thread(target=work)
    worker.start()
    try:
        assert ready.wait(2)
        assert desktop_ipc.socket_path().stat().st_mode & 0o777 == 0o600
        assert desktop_ipc.send("activate") == {"accepted": True}
        assert received == ["activate"]
    finally:
        done.set()
        worker.join(3)
    assert not desktop_ipc.socket_path().exists()


def test_small_nonactivating_orb_offscreen(monkeypatch):
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from balaji.desktop import Orb
    from balaji.voice_session import VoiceState

    app = QApplication.instance() or QApplication(["test"])
    orb = Orb()
    assert not orb.isVisible() and orb.width() == orb.height() == 54
    assert orb.windowFlags() & Qt.WindowType.FramelessWindowHint
    assert orb.windowFlags() & Qt.WindowType.WindowDoesNotAcceptFocus
    assert orb.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    orb.set_state(VoiceState.LISTENING)
    app.processEvents()
    assert orb.isVisible() and orb.timer.isActive()
    orb.set_state(VoiceState.IDLE)
    assert not orb.isVisible() and not orb.timer.isActive()
    orb.close()
