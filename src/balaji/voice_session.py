"""Local hands-free session controller, bounded PCM capture and optional wake word."""
from __future__ import annotations

import math
import os
import select
import subprocess
import tempfile
import time
import wave
from array import array
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from enum import StrEnum
from pathlib import Path
from threading import Event, Thread

from balaji import agent, config, voice
from balaji.inference_types import Cancellation, Cancelled
from balaji.mcp import state

FRAME_SAMPLES = 1280
FRAME_BYTES = FRAME_SAMPLES * 2


class VoiceState(StrEnum):
    IDLE = "idle"
    WAKE = "wake_detected"
    LISTENING = "listening"
    TRANSCRIBING = "transcribing"
    THINKING = "thinking"
    EXECUTING = "executing"
    APPROVAL = "awaiting_approval"
    SPEAKING = "speaking"
    COMPLETED = "completed"
    MUTED = "muted"
    CANCELLED = "cancelled"
    ERROR = "error"


@contextmanager
def microphone(cancel: Cancellation) -> Iterator[Iterator[bytes]]:
    settings = config.load_settings()
    device = settings.microphone
    if voice.AUDIO_BACKEND == "pulse":
        cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "pulse", "-i", device, "-ar", "16000", "-ac", "1", "-f", "s16le", "pipe:1"]
    else:
        cmd = ["arecord", "-q", "-D", device, "-f", "S16_LE", "-r", "16000", "-c", "1", "-t", "raw"]
    voice.ensure_executable(cmd[0])
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
    assert process.stdout is not None
    fd = process.stdout.fileno()

    def stop() -> None:
        with suppress(ProcessLookupError):
            process.terminate()

    def frames() -> Iterator[bytes]:
        buffer = bytearray()
        idle_since = time.monotonic()
        while True:
            cancel.check()
            if not select.select([fd], [], [], 0.1)[0]:
                if time.monotonic() - idle_since > 3:
                    raise voice.VoiceSetupError("Microphone is not delivering audio.")
                continue
            raw = os.read(fd, FRAME_BYTES - len(buffer))
            if not raw:
                cancel.check()
                raise voice.VoiceSetupError("Microphone stream closed.")
            idle_since = time.monotonic()
            buffer.extend(raw)
            if len(buffer) == FRAME_BYTES:
                yield bytes(buffer)
                buffer.clear()

    try:
        with cancel.on_cancel(stop):
            yield frames()
    finally:
        stop()
        try:
            process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        process.stdout.close()


def amplitude(frame: bytes) -> float:
    samples = array("h", frame)
    return math.sqrt(sum(sample * sample for sample in samples) / len(samples)) if samples else 0.0


def capture(frames: Iterator[bytes], cancel: Cancellation, limit: int, threshold: int) -> bytes:
    """Adaptive lightweight energy VAD with onset, pre-roll and end silence."""
    pre_roll: deque[bytes] = deque(maxlen=5)
    recorded: list[bytes] = []
    started = False
    quiet = 0
    noise = min(threshold / 2, 100)
    loud = 0
    for index, frame in enumerate(frames):
        cancel.check()
        if index >= math.ceil(limit / 0.08):
            break
        volume = amplitude(frame)
        active = volume >= max(threshold, noise * 2.5)
        if not started:
            pre_roll.append(frame)
            if not active:
                noise = 0.95 * noise + 0.05 * volume
                loud = 0
            else:
                loud += 1
            if loud >= 2:
                started = True
                recorded.extend(pre_roll)
        else:
            recorded.append(frame)
            quiet = 0 if active else quiet + 1
            if quiet >= 10:
                break
    return b"".join(recorded) if started else b""


class WakeDetector:
    """Load only an explicitly configured, local ONNX wake-word model."""

    def __init__(self, model: str, threshold: float):
        path = Path(model).expanduser()
        if not path.is_file() or path.suffix.lower() not in {".onnx", ".npz"}:
            raise voice.VoiceSetupError("Configure a trained local wake-word ONNX or NPZ model first.")
        if path.suffix.lower() == ".npz":
            from .wake_model import LinearWake

            self.model = LinearWake(path)
            self.threshold = threshold
            self.consecutive = 0
            return
        try:
            from openwakeword.model import Model  # type: ignore[import-not-found]
        except ImportError as exc:
            raise voice.VoiceSetupError("Install the optional wake extra to enable wake detection.") from exc
        self.model = Model(wakeword_models=[str(path)], inference_framework="onnx")
        self.threshold = threshold
        self.consecutive = 0

    def detected(self, frame: bytes) -> bool:
        import numpy as np  # type: ignore[import-not-found]

        scores = self.model.predict(np.frombuffer(frame, dtype=np.int16))
        self.consecutive = self.consecutive + 1 if max(scores.values(), default=0) >= self.threshold else 0
        return self.consecutive >= 2


def wait_for_wake(cancel: Cancellation, detector: WakeDetector | None = None) -> None:
    settings = config.load_settings()
    detector = detector or WakeDetector(settings.wake_model, settings.wake_threshold)
    detector.consecutive = 0
    detector.model.reset()
    with microphone(cancel) as frames:
        for frame in frames:
            if detector.detected(frame):
                return
    cancel.check()


class VoiceSession:
    """Single shared agent turn with exact deferred approval and interruptible speech."""

    def __init__(self, emit: Callable[[VoiceState], None], approve: Callable[[dict], bool],
                 *, session: str = "desktop"):
        self.emit = emit
        self.approve = approve
        self.session = session
        self.cancel = Cancellation()
        self.status = VoiceState.IDLE
        self.last_answer = ""
        self.muted = False
        self.detector: WakeDetector | None = None
        self.barge_in_requested = False

    def transition(self, status: VoiceState) -> None:
        transitions = {
            VoiceState.IDLE: {VoiceState.WAKE, VoiceState.LISTENING, VoiceState.THINKING, VoiceState.MUTED},
            VoiceState.WAKE: {VoiceState.LISTENING}, VoiceState.LISTENING: {VoiceState.TRANSCRIBING, VoiceState.IDLE},
            VoiceState.TRANSCRIBING: {VoiceState.THINKING, VoiceState.IDLE},
            VoiceState.THINKING: {VoiceState.EXECUTING, VoiceState.APPROVAL, VoiceState.SPEAKING},
            VoiceState.EXECUTING: {VoiceState.EXECUTING, VoiceState.APPROVAL, VoiceState.SPEAKING},
            VoiceState.APPROVAL: {VoiceState.EXECUTING, VoiceState.SPEAKING},
            VoiceState.SPEAKING: {VoiceState.COMPLETED},
            VoiceState.COMPLETED: {VoiceState.IDLE}, VoiceState.CANCELLED: {VoiceState.IDLE},
            VoiceState.MUTED: {VoiceState.IDLE}, VoiceState.ERROR: {VoiceState.IDLE},
        }
        if status != self.status and status not in transitions.get(self.status, set()) | {VoiceState.CANCELLED, VoiceState.ERROR, VoiceState.MUTED}:
            raise RuntimeError(f"Invalid voice state transition: {self.status} to {status}")
        self.status = status
        self.emit(status)

    def stop(self) -> None:
        self.cancel.cancel()

    def speak(self, answer: str) -> None:
        settings = config.load_settings()
        if not settings.voice_barge_in or not settings.wake_enabled or not self.detector:
            voice.speak(answer, cancel=self.cancel)
            return
        # Barge-in is explicitly opt-in for a headset to keep speaker audio away
        # from the microphone. Wake detection alone runs alongside speech.
        speech, listen = Cancellation(), Cancellation()
        triggered = Event()

        def interrupt() -> None:
            try:
                wait_for_wake(listen, self.detector)
                triggered.set()
                speech.cancel()
            except (Cancelled, RuntimeError, OSError):
                pass

        worker = Thread(target=interrupt, daemon=True)
        worker.start()
        try:
            with self.cancel.on_cancel(speech.cancel):
                voice.speak(answer, cancel=speech)
        except Cancelled:
            if not triggered.is_set():
                raise
            self.cancel.check()
            self.barge_in_requested = True
        finally:
            listen.cancel()
            worker.join(timeout=2)

    def run(self, text: str | None = None, *, wake: bool = False, cancel: Cancellation | None = None) -> str:
        if self.status != VoiceState.IDLE:
            self.transition(VoiceState.IDLE)
        self.barge_in_requested = False
        if self.muted:
            self.transition(VoiceState.MUTED)
            return "Microphone muted."
        self.cancel = cancel or Cancellation()
        settings = config.load_settings()
        caller = state.local_caller(self.session)
        pending = None
        try:
            self.cancel.check()
            if text is None:
                if wake:
                    if not self.detector:
                        self.detector = WakeDetector(settings.wake_model, settings.wake_threshold)
                    wait_for_wake(self.cancel, self.detector)
                    self.transition(VoiceState.WAKE)
                self.transition(VoiceState.LISTENING)
                with microphone(self.cancel) as frames:
                    recorded = capture(frames, self.cancel, settings.recording_limit, settings.vad_threshold)
                if not recorded:
                    self.transition(VoiceState.IDLE)
                    return "No speech detected."
                self.transition(VoiceState.TRANSCRIBING)
                with tempfile.TemporaryDirectory(prefix="balaji-voice-") as directory:
                    path = Path(directory) / "voice.wav"
                    with wave.open(str(path), "wb") as audio:
                        audio.setnchannels(1)
                        audio.setsampwidth(2)
                        audio.setframerate(16000)
                        audio.writeframes(recorded)
                    text = voice.transcribe(path, Path(directory) / "transcript", cancel=self.cancel)
            if not text.strip():
                self.transition(VoiceState.IDLE)
                return "No speech recognized."
            if text.strip().casefold().rstrip("!.") in {"stop", "balaji stop", "hey balaji stop"}:
                self.transition(VoiceState.CANCELLED)
                return "Stopped."
            self.transition(VoiceState.THINKING)
            result = None
            def approve_action(label: str, arguments: dict) -> bool:
                self.transition(VoiceState.APPROVAL)
                approved = self.approve({"tool_name": label, "arguments": arguments})
                self.transition(VoiceState.EXECUTING)
                return approved and not self.cancel.cancelled

            for event in agent.ask_stream(text, self.session, approval=approve_action, cancel=self.cancel, caller=caller):
                if event["type"] == "tool":
                    self.transition(VoiceState.EXECUTING)
                if event["type"] == "done":
                    result = event
            if result is None:
                raise RuntimeError("No agent response")
            answer = result["answer"]
            if pending := result.get("pending_approval"):
                self.transition(VoiceState.APPROVAL)
                decision = self.approve(pending)
                self.cancel.check()
                self.transition(VoiceState.EXECUTING)
                decision_result = agent.decide_approval(pending["id"], decision, caller=caller, cancel=self.cancel)
                answer = decision_result["result"] if decision_result else "Approval expired."
                pending = None
            self.last_answer = answer
            self.transition(VoiceState.SPEAKING)
            self.speak(answer)
            self.transition(VoiceState.COMPLETED)
            return answer
        except Cancelled:
            if pending:
                agent.decide_approval(pending["id"], False, caller=caller, cancel=self.cancel)
            self.transition(VoiceState.CANCELLED)
            return "Stopped. Completed actions remain in execution history."
        except (OSError, RuntimeError, ValueError) as exc:
            self.transition(VoiceState.ERROR)
            return str(exc)[:400]
        finally:
            self.cancel.cancel()
