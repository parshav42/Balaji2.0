"""Minimal native Qt orb, shared agent voice controller and secure local activation."""

from __future__ import annotations

import json
import math
import signal
import subprocess
import sys
import time
from threading import Event, Thread

from PySide6.QtCore import QPoint, QRectF, Qt, QTimer, Signal  # type: ignore[import-not-found]
from PySide6.QtGui import QAction, QColor, QCursor, QIcon, QPainter, QPixmap, QRadialGradient  # type: ignore[import-not-found]
from PySide6.QtWidgets import (  # type: ignore[import-not-found]
    QApplication,
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from . import config, desktop_ipc, scheduler, storage
from .capabilities import load
from .platforms import current
from .voice_session import ApprovalDecision, VoiceSession, VoiceState

COLORS = {
    VoiceState.WAKE: "#f9a537",
    VoiceState.LISTENING: "#ef8b23",
    VoiceState.FOLLOWUP_LISTENING: "#ef8b23",
    VoiceState.TRANSCRIBING: "#ffb554",
    VoiceState.THINKING: "#7766df",
    VoiceState.EXECUTING: "#4586eb",
    VoiceState.SPEAKING: "#f28b25",
    VoiceState.APPROVAL: "#eab53c",
    VoiceState.COMPLETED: "#40bd82",
    VoiceState.ERROR: "#e75753",
    VoiceState.CANCELLED: "#a29a91",
    VoiceState.MUTED: "#aaa7a2",
}


class Orb(QWidget):
    clicked = Signal()
    menu_requested = Signal(QPoint)

    def __init__(self):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        size = config.load_settings().orb_size
        self.setFixedSize(size, size)
        self.nonactivating_surface = not QApplication.platformName().startswith("wayland")
        self.status = VoiceState.IDLE
        self.started = time.monotonic()
        self.timer = QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self.update)
        self.setAccessibleName("Balaji assistant")
        self.setToolTip("Balaji assistant")
        self.press = None
        self.dragged = False
        self.hide()

    def position(self) -> None:
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        if screen is None:
            return
        settings = config.load_settings()
        area = screen.availableGeometry()
        self.move(
            area.x() + int((area.width() - self.width()) * settings.orb_x),
            area.y() + int((area.height() - self.height()) * settings.orb_y),
        )

    def set_state(self, value: VoiceState) -> None:
        self.status = value
        self.started = time.monotonic()
        self.setAccessibleName(f"Balaji {value.value.replace('_', ' ')}")
        self.setToolTip(self.accessibleName())
        if not self.nonactivating_surface or value == VoiceState.IDLE or value == VoiceState.MUTED:
            self.timer.stop()
            self.hide()
            return
        if not self.isVisible():
            self.position()
            self.show()
        self.timer.start()
        self.update()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        phase = (time.monotonic() - self.started) * (
            3.7 if self.status in {VoiceState.THINKING, VoiceState.SPEAKING} else 2.5
        )
        center = self.width() / 2
        radius = center - 2.5 + math.sin(phase) * 1.3
        if self.status in {VoiceState.APPROVAL, VoiceState.COMPLETED, VoiceState.ERROR}:
            radius = center - 2.5
        gradient = QRadialGradient(center - 5 + math.sin(phase) * 3, center - 8 + math.cos(phase) * 3, radius * 1.6)
        gradient.setColorAt(0, QColor("#fff9e9"))
        gradient.setColorAt(0.38, QColor(COLORS.get(self.status, "#ea8c2b")))
        gradient.setColorAt(
            1,
            QColor("#60300f")
            if self.status in {VoiceState.LISTENING, VoiceState.SPEAKING, VoiceState.WAKE}
            else QColor("#273344"),
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gradient)
        painter.drawEllipse(QRectF(center - radius, center - radius, radius * 2, radius * 2))
        painter.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.press = event.globalPosition().toPoint()
            self.dragged = False
        elif event.button() == Qt.MouseButton.RightButton:
            self.menu_requested.emit(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if self.press is not None:
            point = event.globalPosition().toPoint()
            delta = point - self.press
            if delta.manhattanLength() > 4 or self.dragged:
                self.move(self.pos() + delta)
                self.press = point
                self.dragged = True

    def mouseReleaseEvent(self, event):
        if self.press is not None and event.button() == Qt.MouseButton.LeftButton:
            if not self.dragged:
                self.clicked.emit()
            else:
                screen = self.screen()
                area = screen.availableGeometry()
                settings = config.load_settings()
                settings.orb_x = max(0, min(1, (self.x() - area.x()) / max(1, area.width() - self.width())))
                settings.orb_y = max(0, min(1, (self.y() - area.y()) / max(1, area.height() - self.height())))
                config.save_settings(settings)
            self.press = None

    def icon(self) -> QIcon:
        image = QPixmap(64, 64)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        gradient = QRadialGradient(25, 24, 38)
        gradient.setColorAt(0, QColor("#fff9ef"))
        gradient.setColorAt(0.5, QColor("#f49a35"))
        gradient.setColorAt(1, QColor("#a44c12"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gradient)
        painter.drawEllipse(4, 4, 56, 56)
        painter.end()
        return QIcon(image)


class Controller(QWidget):
    changed = Signal(object)
    finished = Signal(str)
    approval = Signal(object)
    command = Signal(str)
    diagnostic = Signal(str)
    reminder = Signal(str)

    def __init__(self, app: QApplication):
        super().__init__()
        self.app = app
        self.orb = Orb()
        self.orb.clicked.connect(self.controls)
        self.orb.menu_requested.connect(self.menu)
        self.changed.connect(self.state_changed)
        self.finished.connect(self.done)
        self.approval.connect(self.approve_ui)
        self.command.connect(self.handle)
        self.diagnostic.connect(self.show_diagnostic)
        self.reminder.connect(self.notify)
        self.session = VoiceSession(self.changed.emit, self.request_approval)
        self.worker: Thread | None = None
        self.pending: QDialog | None = None
        self.dialog: QDialog | None = None
        self.quit_event = Event()
        self.next_text: str | None = None
        self.restart_manual = False
        self.paused = False
        self.quitting = False
        self.last_result = ""
        self.shortcut_status = "Checking shortcuts"
        self.tray = QSystemTrayIcon(self.orb.icon(), self)
        self.tray.setToolTip("Balaji · local assistant")
        self.tray_menu = QMenu()
        self.tray.setContextMenu(self.tray_menu)
        self.populate_menu(self.tray_menu)
        self.tray.activated.connect(
            lambda reason: self.activate() if reason == QSystemTrayIcon.ActivationReason.Trigger else None
        )
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.shortcut_worker = current().shortcuts.start(self.quit_event, self.command.emit, self.diagnostic.emit)
        self.scheduler_worker = Thread(
            target=scheduler.service, args=(self.quit_event, self.reminder.emit), daemon=True
        )
        self.scheduler_worker.start()
        QTimer.singleShot(100, self.idle)

    def idle(self):
        if self.quitting or self.paused or self.session.muted or self.worker and self.worker.is_alive():
            return
        if self.session.status in {VoiceState.COMPLETED, VoiceState.CANCELLED}:
            self.session.transition(VoiceState.IDLE)
        self.orb.set_state(VoiceState.IDLE)
        settings = config.load_settings()
        if settings.wake_enabled and (settings.wake_model or settings.wake_models):
            self.begin(wake=True)

    def begin(self, text=None, wake=False):
        if self.quitting or self.session.muted:
            return
        if self.worker and self.worker.is_alive():
            self.next_text = text
            self.restart_manual = True
            self.session.stop()
            return
        from .inference_types import Cancellation

        token = Cancellation()
        self.session.cancel = token

        def run():
            try:
                settings = config.load_settings()
                answer = self.session.run_conversation(
                    text,
                    wake=wake,
                    followups=settings.continuous_listening_consent,
                    inactivity_timeout=settings.conversation_timeout,
                    cancel=token,
                )
            except Exception as exc:  # noqa: BLE001 - release the UI even after unexpected provider failures
                self.session.transition(VoiceState.ERROR)
                answer = f"Voice session failed ({type(exc).__name__}). Activate Balaji to retry."
            self.finished.emit(answer)

        self.worker = Thread(target=run, name="balaji-desktop-voice", daemon=True)
        self.worker.start()

    def activate(self):
        self.paused = False
        if self.session.muted:
            self.notify("Microphone is muted. Unmute from Balaji controls.")
            self.orb.set_state(VoiceState.APPROVAL)
            return
        self.orb.set_state(VoiceState.LISTENING)
        self.begin()

    def state_changed(self, status):
        if not self.quitting:
            previous = self.orb.status
            self.orb.set_state(status)
            if not self.orb.nonactivating_surface:
                self.tray.setToolTip(f"Balaji · {status.value.replace('_', ' ')}")
                if status == VoiceState.LISTENING and previous != VoiceState.LISTENING:
                    self.notify("Balaji is listening.")

    def done(self, answer):
        self.worker = None
        if self.pending:
            self.pending.close()
            self.pending = None
        if self.quitting:
            return
        if self.restart_manual:
            self.restart_manual = False
            text, self.next_text = self.next_text, None
            self.begin(text)
            return
        if self.session.barge_in_requested:
            self.begin()
            return
        self.last_result = self.session.last_answer or answer
        if (
            self.last_result
            and self.session.status != VoiceState.ERROR
            and (not self.orb.nonactivating_surface or "Speech unavailable:" in self.last_result)
        ):
            self.notify(self.last_result)
        if self.session.status == VoiceState.ERROR:
            self.paused = True
            self.notify(answer)
        if self.session.stop_listening_requested:
            self.paused = True
        QTimer.singleShot(config.load_settings().orb_hide_ms, self.idle)
        if self.paused or self.session.muted:
            QTimer.singleShot(config.load_settings().orb_hide_ms, self.hide_if_inactive)

    def hide_if_inactive(self):
        if not self.worker:
            self.orb.hide()

    def request_approval(self, pending):
        event = Event()
        decision: list[ApprovalDecision] = [False]
        self.approval.emit((pending, event, decision))
        deadline = time.monotonic() + 590
        while not event.wait(0.1):
            if self.session.cancel.cancelled or time.monotonic() >= deadline:
                return False
        return decision[0]

    def popup(self, title, label):
        dialog = QDialog(
            self.orb, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
        )
        dialog.setWindowTitle(title)
        dialog.setStyleSheet(
            "QDialog{background:#fff6ea;border:1px solid #dfcbb5;border-radius:12px} QLabel{color:#433022} QPushButton{padding:7px 12px;color:#433022;background:#f6e4cf;border-radius:7px}"
        )
        dialog.setFixedWidth(320)
        layout = QVBoxLayout(dialog)
        heading = QLabel(title)
        heading.setStyleSheet("font-size:15px;font-weight:600")
        layout.addWidget(heading)
        body = QLabel(label + "\n\nPersistent grants are limited to local low-risk read capabilities.")
        body.setTextFormat(Qt.TextFormat.PlainText)
        body.setWordWrap(True)
        layout.addWidget(body)
        dialog.adjustSize()
        screen = self.orb.screen().availableGeometry()
        x = max(screen.left(), min(self.orb.x() - 130, screen.right() - dialog.width()))
        dialog.move(x, max(screen.top(), self.orb.y() - dialog.height() - 12))
        return dialog, layout

    def approve_ui(self, request):
        pending, event, decision = request
        text = f"{pending['tool_name']}\n{pending.get('destination', '')}"
        dialog, layout = self.popup("Permission required", text)
        arguments = QPlainTextEdit(json.dumps(pending["arguments"], ensure_ascii=False, indent=2))
        arguments.setReadOnly(True)
        arguments.setFixedHeight(140)
        layout.addWidget(arguments)
        self.pending = dialog
        buttons = QHBoxLayout()
        for label, value in (
            ("Deny", False),
            ("Allow once", "once"),
            ("Allow this session (safe reads)", "session"),
            ("Always allow (safe reads)", "always"),
        ):
            button = QPushButton(label)

            def choose(_checked=False, value=value):
                decision[0] = value
                event.set()
                dialog.close()

            button.clicked.connect(choose)
            buttons.addWidget(button)
        layout.addLayout(buttons)
        dialog.finished.connect(lambda _: event.set())
        dialog.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        dialog.adjustSize()
        dialog.show()

    def controls(self):
        if self.dialog and self.dialog.isVisible():
            self.dialog.close()
            return
        dialog, layout = self.popup("Balaji", self.last_result[:1000] or "Speak or enter a command.")
        self.dialog = dialog
        entry = QLineEdit()
        entry.setPlaceholderText("Ask Balaji…")
        layout.addWidget(entry)
        button = QPushButton("Send")

        def submit():
            text = entry.text().strip()
            if text:
                dialog.close()
                self.begin(text)

        button.clicked.connect(submit)
        entry.returnPressed.connect(submit)
        layout.addWidget(button)
        copy = QPushButton("Copy result")
        copy.clicked.connect(lambda: QApplication.clipboard().setText(self.last_result))
        layout.addWidget(copy)
        if self.last_result.startswith("Saved document "):
            button = QPushButton("Open generated file")
            button.clicked.connect(
                lambda: (
                    dialog.close(),
                    self.begin("/open-file " + self.last_result.removeprefix("Saved document ").rstrip(".")),
                )
            )
            layout.addWidget(button)
        dialog.adjustSize()
        dialog.show()
        entry.setFocus()

    def notify(self, text):
        current().notifications.notify(text, self.tray)

    def show_diagnostic(self, text):
        self.shortcut_status = text
        self.tray.setToolTip("Balaji · " + text)

    def stop(self):
        self.restart_manual = False
        self.session.stop()
        scheduler.stop_active()
        if self.pending:
            self.pending.reject()
        self.orb.set_state(VoiceState.CANCELLED)
        QTimer.singleShot(500, self.hide_if_inactive)

    def mute(self):
        self.session.muted = not self.session.muted
        if self.session.muted:
            self.stop()
            self.orb.set_state(VoiceState.MUTED)
        else:
            self.idle()
        self.tray.setToolTip("Balaji · microphone muted" if self.session.muted else "Balaji · microphone enabled")
        self.tray_menu.clear()
        self.populate_menu(self.tray_menu)

    def pause(self):
        self.paused = True
        self.stop()

    def resume(self):
        self.paused = False
        self.idle()

    def dashboard(self):
        current().processes.spawn(
            [sys.executable, "-m", "balaji", "dashboard"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            detached=True,
        )

    def settings_ui(self):
        settings = config.load_settings()
        dialog, layout = self.popup("Assistant settings", "Choose local wake and orb settings.")
        size = QSpinBox()
        size.setRange(48, 56)
        size.setValue(settings.orb_size)
        layout.addWidget(QLabel("Orb diameter"))
        layout.addWidget(size)
        wake = QCheckBox("Enable wake listener")
        wake.setChecked(settings.wake_enabled)
        layout.addWidget(wake)
        models = settings.wake_models.copy()
        if settings.wake_model:
            models.setdefault(settings.wake_phrase, settings.wake_model)
        model_fields = {}
        for phrase in ("Hey Balaji", "Balaji", "Suno"):
            layout.addWidget(QLabel(f"{phrase} model"))
            field = QLineEdit(models.get(phrase, ""))
            field.setPlaceholderText("Optional trained local ONNX or NPZ model path")
            model_fields[phrase] = field
            layout.addWidget(field)
        followups = QCheckBox("Allow 30-second follow-up microphone listening after activation")
        followups.setChecked(settings.continuous_listening_consent)
        layout.addWidget(followups)
        timeout = QSpinBox()
        timeout.setRange(5, 300)
        timeout.setSuffix(" s inactivity timeout")
        timeout.setValue(settings.conversation_timeout)
        layout.addWidget(timeout)
        save = QPushButton("Save")

        def commit():
            configured_models = {
                phrase: field.text().strip() for phrase, field in model_fields.items() if field.text().strip()
            }
            if wake.isChecked() and not configured_models:
                self.notify("Choose and evaluate at least one local wake model before enabling wake listening.")
                return
            current = config.load_settings()
            current.orb_size = size.value()
            current.wake_models = configured_models
            current.wake_model = configured_models.get(current.wake_phrase, "")
            current.wake_enabled = wake.isChecked()
            current.continuous_listening_consent = followups.isChecked()
            current.conversation_timeout = timeout.value()
            config.save_settings(current)
            self.orb.setFixedSize(current.orb_size, current.orb_size)
            self.session.detector = None
            self.session.stop()
            self.paused = False
            dialog.close()
            QTimer.singleShot(300, self.idle)

        save.clicked.connect(commit)
        layout.addWidget(save)
        self.dialog = dialog
        dialog.adjustSize()
        dialog.show()

    def populate_menu(self, menu):
        items = [
            ("Activate Balaji", self.activate),
            ("Unmute microphone" if self.session.muted else "Mute microphone", self.mute),
            ("Pause assistant", self.pause),
            ("Resume assistant", self.resume),
            ("Open dashboard", self.dashboard),
            ("Settings", self.settings_ui),
            ("Diagnostics", lambda: self.notify(self.shortcut_status)),
            ("Stop current task", self.stop),
            ("Exit Balaji", self.shutdown),
        ]
        for title, callback in items:
            action = QAction(title, menu)
            action.triggered.connect(callback)
            menu.addAction(action)

    def menu(self, point):
        self.tray_menu.popup(point)

    def handle(self, command):
        actions = {
            "activate": self.activate,
            "stop": self.stop,
            "quit": self.shutdown,
            "mute": self.mute,
            "dashboard": self.dashboard,
        }
        if command in actions:
            actions[command]()

    def ipc(self, command: str) -> dict:
        if command == "status":
            return {
                "running": True,
                "voice": self.session.status.value,
                "muted": self.session.muted,
                "shortcut": self.shortcut_status,
                "platform": QApplication.platformName(),
                "orb_supported": self.orb.nonactivating_surface,
            }
        self.command.emit(command)
        return {"accepted": True}

    def shutdown(self):
        self.quitting = True
        self.quit_event.set()
        self.stop()
        self.tray.hide()
        self.orb.hide()
        self.app.quit()


def run() -> int:
    storage.init_db()
    load()
    controller: Controller | None = None

    def ipc(command: str) -> dict:
        return controller.ipc(command) if controller else {"running": False, "starting": True}

    with desktop_ipc.serve(ipc):
        state_recover()
        existing = QApplication.instance()
        app = existing if isinstance(existing, QApplication) else QApplication(["balaji"])
        app.setQuitOnLastWindowClosed(False)
        controller = Controller(app)
        signal.signal(signal.SIGTERM, lambda *_: controller.command.emit("quit"))
        signal.signal(signal.SIGINT, lambda *_: controller.command.emit("quit"))
        heartbeat = QTimer()
        heartbeat.timeout.connect(lambda: None)
        heartbeat.start(250)
        try:
            return app.exec()
        finally:
            controller.shutdown()
            if controller.worker:
                controller.worker.join(timeout=4)
            controller.scheduler_worker.join(timeout=2)
            from .capabilities.browser import browser
            from .mcp.client import close_all

            close_all()
            browser.close()


def state_recover() -> None:
    from .mcp import state

    state.recover()
