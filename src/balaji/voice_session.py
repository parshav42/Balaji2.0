"""Local hands-free session controller, bounded PCM capture and optional wake word."""

from __future__ import annotations

import math
import os
import re
import select
import shutil
import subprocess
import tempfile
import time
import wave
from array import array
from collections import deque
from collections.abc import Callable, Generator, Iterator
from contextlib import contextmanager, suppress
from enum import StrEnum
from pathlib import Path
from threading import Event, Thread
from typing import Any, Literal

from balaji import agent, config, voice
from balaji.inference_types import Cancellation, Cancelled, InferenceError
from balaji.mcp import state

FRAME_SAMPLES = 1280
FRAME_BYTES = FRAME_SAMPLES * 2
ApprovalDecision = bool | Literal["once", "session", "always"]


class VoiceState(StrEnum):
    IDLE = "idle"
    WAKE = "wake_detected"
    LISTENING = "listening"
    FOLLOWUP_LISTENING = "followup_listening"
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
def microphone(cancel: Cancellation) -> Generator[Iterator[bytes], None, None]:
    settings = config.load_settings()
    from .platforms import current

    with current().audio.microphone(settings.microphone, cancel) as frames:
        yield frames


@contextmanager
def linux_microphone(cancel: Cancellation, device: str) -> Generator[Iterator[bytes], None, None]:
    voice.debug_log(
        f"microphone backend={voice.AUDIO_BACKEND} configured_device={device!r} "
        "format=PCM_S16LE rate=16000 channels=1 frame_ms=80"
    )
    if voice.input_muted(device):
        raise voice.VoiceSetupError(voice.MUTED_INPUT)
    if voice.AUDIO_BACKEND == "alsa" and device == "default" and os.getenv("BALAJI_VOICE_DEBUG") == "1":
        if not shutil.which("wpctl"):
            voice.debug_log("default ALSA capture source could not be resolved (wpctl is unavailable)")
        else:
            try:
                source = subprocess.run(
                    ["wpctl", "inspect", "@DEFAULT_AUDIO_SOURCE@"],
                    capture_output=True,
                    check=False,
                    text=True,
                    timeout=2,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                voice.debug_log(f"default PipeWire source inspection failed: {exc}")
            else:
                if source.returncode:
                    voice.debug_log(f"default PipeWire source inspection failed: {source.stderr.strip()}")
                else:
                    description = re.search(r'node\.description = "([^"]+)"', source.stdout)
                    node = re.search(r'node\.name = "([^"]+)"', source.stdout)
                    voice.debug_log(
                        f"default PipeWire source={description[1] if description else 'unknown'} "
                        f"node={node[1] if node else 'unknown'}"
                    )
    if voice.AUDIO_BACKEND == "pulse":
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-f",
            "pulse",
            "-i",
            device,
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "s16le",
            "pipe:1",
        ]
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
    max_rms = 0.0
    active_frames = 0
    for index, frame in enumerate(frames):
        cancel.check()
        if index >= math.ceil(limit / 0.08):
            break
        volume = amplitude(frame)
        max_rms = max(max_rms, volume)
        active = volume >= max(threshold, noise * 2.5)
        active_frames += int(active)
        if index % 12 == 0:
            voice.debug_log(
                f"audio frame={index} rms={volume:.1f} threshold={max(threshold, noise * 2.5):.1f} "
                f"speech_candidate={active}"
            )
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
    if not started:
        voice.debug_log(
            f"segmentation=no_speech frames={index + 1 if 'index' in locals() else 0} "
            f"max_rms={max_rms:.1f} vad_threshold={threshold}"
        )
        return b""
    pcm = b"".join(recorded)
    samples = array("h", pcm)
    peak = max(abs(min(samples)), max(samples))
    # Only lift quiet utterances after onset. Preserve transients and leave headroom.
    if 0 < peak < 8192:
        gain = min(2.0, 8192 / peak)
        pcm = array("h", (round(sample * gain) for sample in samples)).tobytes()
        voice.debug_log(
            f"segmentation=complete frames={index + 1} active_frames={active_frames} "
            f"quiet_tail_frames={quiet} max_rms={max_rms:.1f} gain={gain:.2f} "
            f"captured_ms={len(pcm) / 32:.0f} raw_audio_persisted=false"
        )
        return pcm
    voice.debug_log(
        f"segmentation=complete frames={index + 1} active_frames={active_frames} "
        f"quiet_tail_frames={quiet} max_rms={max_rms:.1f} gain=1.00 "
        f"captured_ms={len(pcm) / 32:.0f} raw_audio_persisted=false"
    )
    return pcm


class WakeDetector:
    """Load only explicitly configured local models, independently per phrase."""

    def __init__(self, model: str | dict[str, str], threshold: float, phrase: str = "Hey Balaji"):
        configured = model if isinstance(model, dict) else {phrase: model}
        if not configured:
            raise voice.VoiceSetupError("Configure a trained local model for at least one wake phrase.")
        self.models: dict[str, Any] = {}
        self.threshold = threshold
        self.consecutive = {name: 0 for name in configured}
        self.last_phrase = ""
        for name, value in configured.items():
            path = Path(value).expanduser()
            self.models[name] = self._load(path)

    @staticmethod
    def _load(path: Path) -> Any:
        if not path.is_file() or path.suffix.lower() not in {".onnx", ".npz"}:
            raise voice.VoiceSetupError("Configure a trained local wake-word ONNX or NPZ model first.")
        if path.suffix.lower() == ".npz":
            from .wake_model import LinearWake

            return LinearWake(path)
        try:
            from openwakeword.model import Model  # type: ignore[import-not-found]
        except ImportError as exc:
            raise voice.VoiceSetupError("Install the optional wake extra to enable wake detection.") from exc
        return Model(wakeword_models=[str(path)], inference_framework="onnx")

    def reset(self) -> None:
        for name, model in self.models.items():
            model.reset()
            self.consecutive[name] = 0
        self.last_phrase = ""

    def detected(self, frame: bytes) -> bool:
        import numpy as np  # type: ignore[import-not-found]

        samples = np.frombuffer(frame, dtype=np.int16)
        for name, model in self.models.items():
            scores = model.predict(samples)
            self.consecutive[name] = (
                self.consecutive[name] + 1 if max(scores.values(), default=0) >= self.threshold else 0
            )
            if self.consecutive[name] >= 2:
                self.last_phrase = name
                return True
        return False


def configured_wake_models(settings: config.Settings) -> dict[str, str]:
    models = settings.wake_models.copy()
    if settings.wake_model:
        models.setdefault(settings.wake_phrase, settings.wake_model)
    return models


def wait_for_wake(cancel: Cancellation, detector: WakeDetector | None = None) -> None:
    settings = config.load_settings()
    detector = detector or WakeDetector(configured_wake_models(settings), settings.wake_threshold, settings.wake_phrase)
    detector.reset()
    with microphone(cancel) as frames:
        for frame in frames:
            if detector.detected(frame):
                return
    cancel.check()


class VoiceSession:
    """Single shared agent turn with exact deferred approval and interruptible speech."""

    def __init__(
        self,
        emit: Callable[[VoiceState], None],
        approve: Callable[[dict], ApprovalDecision],
        *,
        session: str = "desktop",
    ):
        self.emit = emit
        self.approve = approve
        self.session = session
        self.cancel = Cancellation()
        self.status = VoiceState.IDLE
        self.last_answer = ""
        self.last_transcript = ""
        self.muted = False
        self.detector: WakeDetector | None = None
        self.barge_in_requested = False
        self.dismissed_requested = False
        self.stop_listening_requested = False
        self.stop_event = Event()

    def transition(self, status: VoiceState) -> None:
        transitions = {
            VoiceState.IDLE: {
                VoiceState.WAKE,
                VoiceState.LISTENING,
                VoiceState.FOLLOWUP_LISTENING,
                VoiceState.THINKING,
                VoiceState.MUTED,
            },
            VoiceState.WAKE: {VoiceState.LISTENING},
            VoiceState.LISTENING: {VoiceState.TRANSCRIBING, VoiceState.THINKING, VoiceState.IDLE},
            VoiceState.FOLLOWUP_LISTENING: {
                VoiceState.TRANSCRIBING,
                VoiceState.THINKING,
                VoiceState.IDLE,
            },
            VoiceState.TRANSCRIBING: {VoiceState.THINKING, VoiceState.IDLE},
            VoiceState.THINKING: {VoiceState.EXECUTING, VoiceState.APPROVAL, VoiceState.SPEAKING},
            VoiceState.EXECUTING: {VoiceState.EXECUTING, VoiceState.APPROVAL, VoiceState.SPEAKING},
            VoiceState.APPROVAL: {VoiceState.EXECUTING, VoiceState.SPEAKING},
            VoiceState.SPEAKING: {VoiceState.COMPLETED},
            VoiceState.COMPLETED: {VoiceState.IDLE, VoiceState.FOLLOWUP_LISTENING},
            VoiceState.CANCELLED: {VoiceState.IDLE},
            VoiceState.MUTED: {VoiceState.IDLE},
            VoiceState.ERROR: {VoiceState.IDLE},
        }
        if status != self.status and status not in transitions.get(self.status, set()) | {
            VoiceState.CANCELLED,
            VoiceState.ERROR,
            VoiceState.MUTED,
        }:
            raise RuntimeError(f"Invalid voice state transition: {self.status} to {status}")
        self.status = status
        voice.debug_log(f"state={status.value}")
        self.emit(status)

    def stop(self) -> None:
        self.stop_event.set()
        self.cancel.cancel()

    def run_conversation(
        self,
        text: str | None = None,
        *,
        wake: bool = False,
        followups: bool = False,
        inactivity_timeout: int = 30,
        cancel: Cancellation | None = None,
    ) -> str:
        """Run one activated turn, then optionally listen for contextual follow-ups."""
        self.stop_event.clear()
        self.dismissed_requested = False
        self.stop_listening_requested = False
        answer = self.run(text, wake=wake, cancel=cancel)
        if (
            not followups
            or self.stop_event.is_set()
            or self.dismissed_requested
            or self.stop_listening_requested
            or self.muted
            or self.status in {VoiceState.CANCELLED, VoiceState.ERROR}
        ):
            if self.status == VoiceState.COMPLETED:
                self.transition(VoiceState.IDLE)
            return answer

        timeout = max(1, inactivity_timeout)
        deadline = time.monotonic() + timeout
        settings = config.load_settings()
        while not self.stop_event.is_set():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                if self.status == VoiceState.FOLLOWUP_LISTENING:
                    self.transition(VoiceState.IDLE)
                return answer
            turn_cancel = Cancellation()
            self.cancel = turn_cancel
            self.transition(VoiceState.FOLLOWUP_LISTENING)
            turn_answer = self.run(
                followup=True,
                silent_if_empty=True,
                capture_timeout=max(1, min(settings.recording_limit, math.ceil(remaining))),
                cancel=turn_cancel,
            )
            if (
                self.last_transcript
                or self.dismissed_requested
                or self.stop_listening_requested
                or self.status in {VoiceState.CANCELLED, VoiceState.ERROR}
            ):
                answer = turn_answer
            if (
                self.stop_event.is_set()
                or self.dismissed_requested
                or self.stop_listening_requested
                or self.muted
                or self.status in {VoiceState.CANCELLED, VoiceState.ERROR}
            ):
                if self.status == VoiceState.COMPLETED:
                    self.transition(VoiceState.IDLE)
                return answer
            if self.last_transcript:
                deadline = time.monotonic() + timeout
        return answer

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

    def speak_response(self, answer: str) -> str:
        voice.debug_log(f"spoken response={answer!r}")
        try:
            self.speak(answer)
            voice.debug_log(f"playback={'interrupted' if self.barge_in_requested else 'completed'}")
        except (voice.VoiceSetupError, OSError) as exc:
            voice.debug_log(f"playback failed: {exc}")
            answer = f"{answer}\nSpeech unavailable: {exc}"
        self.last_answer = answer
        return answer

    def run(
        self,
        text: str | None = None,
        *,
        wake: bool = False,
        followup: bool = False,
        silent_if_empty: bool = False,
        capture_timeout: int | None = None,
        cancel: Cancellation | None = None,
    ) -> str:
        if self.status != VoiceState.IDLE and not (followup and self.status == VoiceState.FOLLOWUP_LISTENING):
            self.transition(VoiceState.IDLE)
        self.barge_in_requested = False
        self.last_answer = ""
        self.last_transcript = ""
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
                voice.debug_log(
                    f"turn started language={settings.voice_language} "
                    f"vad_threshold={settings.vad_threshold} record_limit={settings.recording_limit}s"
                )
                if wake:
                    if not self.detector:
                        self.detector = WakeDetector(
                            configured_wake_models(settings), settings.wake_threshold, settings.wake_phrase
                        )
                    wait_for_wake(self.cancel, self.detector)
                    self.transition(VoiceState.WAKE)
                if not followup:
                    self.transition(VoiceState.LISTENING)
                with microphone(self.cancel) as frames:
                    recorded = capture(
                        frames,
                        self.cancel,
                        min(settings.recording_limit, capture_timeout or settings.recording_limit),
                        settings.vad_threshold,
                    )
                if not recorded:
                    if silent_if_empty:
                        if not followup:
                            self.transition(VoiceState.IDLE)
                        return ""
                    self.transition(VoiceState.THINKING)
                    self.transition(VoiceState.SPEAKING)
                    answer = self.speak_response(voice.REPEAT_PROMPT)
                    self.transition(VoiceState.COMPLETED)
                    return answer
                self.transition(VoiceState.TRANSCRIBING)
                with tempfile.TemporaryDirectory(prefix="balaji-voice-") as directory:
                    path = Path(directory) / "voice.wav"
                    with wave.open(str(path), "wb") as audio:
                        audio.setnchannels(1)
                        audio.setsampwidth(2)
                        audio.setframerate(16000)
                        audio.writeframes(recorded)
                    del recorded
                    try:
                        text = voice.transcribe(path, Path(directory) / "transcript", cancel=self.cancel)
                    except voice.UncertainSpeech:
                        self.transition(VoiceState.THINKING)
                        self.transition(VoiceState.SPEAKING)
                        answer = self.speak_response(voice.REPEAT_PROMPT)
                        self.transition(VoiceState.COMPLETED)
                        return answer
                self.last_transcript = text.strip()
            if not text.strip():
                self.transition(VoiceState.THINKING)
                self.transition(VoiceState.SPEAKING)
                answer = self.speak_response(voice.REPEAT_PROMPT)
                self.transition(VoiceState.COMPLETED)
                return answer
            command = " ".join(re.sub(r"[^\w\s]", "", text.casefold()).split())
            if command in {
                "go to sleep",
                "stop listening",
                "thats all",
                "goodbye",
                "bye",
                "goodbye balaji",
                "thank you",
                "thank you balaji",
            }:
                self.dismissed_requested = command != "stop listening"
                self.stop_listening_requested = command == "stop listening"
                message = "Listening paused." if self.stop_listening_requested else "Goodbye."
                self.transition(VoiceState.THINKING)
                self.transition(VoiceState.SPEAKING)
                answer = self.speak_response(message)
                self.transition(VoiceState.COMPLETED)
                return answer
            if command in {
                "stop",
                "balaji stop",
                "hey balaji stop",
                "cancel",
                "cancel the current task",
                "stop the current task",
                "cancel the running task",
            }:
                self.transition(VoiceState.CANCELLED)
                return "Stopped."
            self.transition(VoiceState.THINKING)
            result = None

            def approve_action(label: str, arguments: dict) -> ApprovalDecision:
                self.transition(VoiceState.APPROVAL)
                voice.debug_log(f"permission=prompt tool={label}")
                approved = self.approve({"tool_name": label, "arguments": arguments})
                self.transition(VoiceState.EXECUTING)
                voice.debug_log(f"approval={approved}")
                if self.cancel.cancelled:
                    return False
                if approved in {"once", "session", "always"}:
                    return approved
                return bool(approved)

            try:
                for event in agent.ask_stream(
                    text, self.session, approval=approve_action, cancel=self.cancel, caller=caller
                ):
                    if event["type"] == "tool":
                        self.transition(VoiceState.EXECUTING)
                    if event["type"] == "done":
                        result = event
            except Cancelled:
                raise
            except InferenceError as exc:
                # A failed generation must not replay an earlier tool or turn.
                result = {"answer": str(exc)[:400]}
            if result is None:
                raise RuntimeError("No agent response")
            answer = result["answer"]
            if pending := result.get("pending_approval"):
                self.transition(VoiceState.APPROVAL)
                decision = self.approve(pending)
                self.cancel.check()
                self.transition(VoiceState.EXECUTING)
                grant_mode: Literal["session", "always"] | None = (
                    decision if decision == "session" else "always" if decision == "always" else None
                )
                decision_result = agent.decide_approval(
                    pending["id"],
                    bool(decision),
                    caller=caller,
                    cancel=self.cancel,
                    grant_mode=grant_mode,
                )
                answer = decision_result["result"] if decision_result else "Approval expired."
                pending = None
            self.last_answer = answer
            self.transition(VoiceState.SPEAKING)
            answer = self.speak_response(answer)
            self.transition(VoiceState.COMPLETED)
            return self.last_answer
        except Cancelled:
            if pending:
                agent.decide_approval(pending["id"], False, caller=caller, cancel=self.cancel)
            self.transition(VoiceState.CANCELLED)
            return "Stopped. Completed actions remain in execution history."
        except (OSError, RuntimeError, ValueError) as exc:
            voice.debug_log(f"pipeline failure: {exc}")
            self.transition(VoiceState.ERROR)
            return self.speak_response(str(exc)[:400])
        finally:
            self.cancel.cancel()
