"""BALAJI push-to-talk offline voice for supported desktop platforms.

Audio path: local microphone -> Whisper.cpp -> Ollama-backed BALAJI Python agent
-> Piper -> local speaker. Linux audio uses ALSA/PulseAudio; Windows uses
sounddevice through the platform adapter.

Requires model downloads only once. Speech execution is local afterwards.
Run: python voice.py
Diagnostics: python voice.py --say 'Hello' / python voice.py --listen-only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from contextlib import suppress
from pathlib import Path

from balaji import agent, config, storage
from balaji.inference_types import Cancellation, Cancelled, InferenceError
from balaji.resource_manager import workload


def approve_in_terminal(name: str, args: dict) -> bool:
    print(f"\n[Approval required] {name}: {args}")
    return input("Allow? [y/N]: ").strip().lower() in {"y", "yes"}


MODEL = config.MODEL

HERE = Path(__file__).resolve().parent
WHISPER_ROOT = Path(os.environ.get("BALAJI_WHISPER_ROOT", str(Path.home() / "whisper.cpp"))).expanduser()
WHISPER_BIN = Path(os.environ.get("BALAJI_WHISPER_BIN", str(WHISPER_ROOT / "build/bin/whisper-cli"))).expanduser()
WHISPER_MODEL = Path(os.environ.get("BALAJI_WHISPER_MODEL", str(WHISPER_ROOT / "models/ggml-tiny.en.bin"))).expanduser()
VOICE_DIR = Path(
    os.environ.get(
        "BALAJI_VOICE_DIR",
        str(config.ROOT / "voices" if (config.ROOT / "voices").is_dir() else config.DATA_DIR / "voices"),
    )
).expanduser()
# Keep an existing explicitly installed legacy voice usable. New installations use
# the upstream public-domain LJSpeech training corpus voice.
DEFAULT_VOICE = "en_US-lessac-medium" if (VOICE_DIR / "en_US-lessac-medium.onnx").is_file() else "en_US-ljspeech-medium"
PIPER_VOICE = os.environ.get("BALAJI_PIPER_VOICE", DEFAULT_VOICE)
AUDIO_BACKEND = os.environ.get("BALAJI_AUDIO_BACKEND", "alsa")
MAX_SPEECH_CHARS = 750
REPEAT_PROMPT = "I couldn't understand. Please repeat."
REVIEWED_PIPER_DIGESTS = {
    "en_US-ljspeech-medium.onnx": "6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22",
    "en_US-ljspeech-medium.onnx.json": "141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860",
}


def input_muted(device: str) -> bool:
    """Read default PipeWire mute without changing any audio settings."""
    if device != "default" or not shutil.which("wpctl"):
        return False
    try:
        probe = subprocess.run(
            ["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"],
            check=False,
            capture_output=True,
            timeout=1,
            text=True,
            env={**os.environ, "LC_ALL": "C"},
        )
        return probe.returncode == 0 and "[MUTED]" in probe.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


MUTED_INPUT = "The system microphone is muted. Unmute it in Sound settings, then activate Balaji again."


def debug_log(message: str) -> None:
    if os.environ.get("BALAJI_VOICE_DEBUG") == "1":
        print(f"[voice-debug] {message}", file=sys.stderr, flush=True)


class VoiceSetupError(RuntimeError):
    """One dependency or local audio device is not ready."""


class UncertainSpeech(VoiceSetupError):
    """Recognition was too uncertain to dispatch an action."""


def speech_gate(phrase: str) -> str:
    from .intents import incomplete_application_request, public_info_tool

    phrase = phrase.casefold().rstrip("?!.")
    if phrase in {"stop", "cancel", "cancel the current task", "stop the current task"}:
        return "cancel"
    if incomplete_application_request(phrase):
        return "clarification"
    if public_info_tool(phrase):
        return "public-read"
    if re.fullmatch(
        r"(?:open|launch|start) (?:the )?(?:calculator|terminal|brave(?:(?: web)? browser)?|visual studio code|vs code|v s code|chrome|firefox|file manager)",
        phrase,
    ):
        return "confirmed-launch"
    return "standard"


def confident_transcript(metadata: dict) -> bool:
    """Use Whisper scores cautiously; direct requests rely on explicit intent matching."""
    scores = [
        float(token["p"])
        for segment in metadata["transcription"]
        for token in segment["tokens"]
        if not token["text"].startswith("<|") and any(char.isalnum() for char in token["text"])
    ]
    if not scores or not all(0 <= score <= 1 for score in scores):
        return False
    # Short, closed vocabulary requests with no write or private data access.
    phrase = " ".join(segment["text"].strip() for segment in metadata["transcription"]).casefold().rstrip("?!.")
    gate = speech_gate(phrase)
    if gate in {"cancel", "clarification"}:
        return True
    if gate == "public-read":
        return min(scores) >= 0.15
    if gate == "confirmed-launch":
        return min(scores) >= 0.30 and sum(scores) / len(scores) >= 0.50
    return min(scores) >= 0.30 and scores[0] >= 0.50 and sum(scores) / len(scores) >= 0.70


class VoiceProcessError(VoiceSetupError):
    """A local speech subprocess returned an error."""


def ensure_executable(name: str) -> None:
    if shutil.which(name) is None:
        raise VoiceSetupError(f"'{name}' is missing from PATH. Check the platform setup instructions.")


def execute(
    args: list[str],
    *,
    label: str,
    timeout: int = 120,
    input_text: str | None = None,
    cancel: Cancellation | None = None,
) -> None:
    if cancel is not None:
        cancel.check()
        from .platforms import current

        platform = current()
        process = platform.processes.spawn(
            args,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
            detached=platform.system == "Windows",
        )

        def stop() -> None:
            with suppress(ProcessLookupError):
                process.terminate()

        try:
            with cancel.on_cancel(stop):
                process.communicate(input_text, timeout=timeout)
            cancel.check()
            if process.returncode:
                raise VoiceProcessError(f"{label} failed (exit code {process.returncode}).")
        except subprocess.TimeoutExpired as exc:
            raise VoiceSetupError(f"{label} timed out.") from exc
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()
        return
    try:
        subprocess.run(
            args,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            input=input_text,
        )
    except subprocess.CalledProcessError as e:
        message = (e.stderr or "").strip()[-1600:]
        raise VoiceProcessError(f"{label} failed (exit code {e.returncode}). {message}") from e
    except subprocess.TimeoutExpired as e:
        raise VoiceSetupError(f"{label} timed out. Try a shorter recording or reply.") from e
    except OSError as e:
        raise VoiceSetupError(f"{label} cannot start: {e}") from e


def record_audio(raw_path: Path, seconds: int) -> None:
    if not 1 <= seconds <= 15:
        raise ValueError("Recording length must be from 1 to 15 seconds.")
    from .platforms import current

    current().audio.record(raw_path, seconds, config.load_settings().microphone)
    if not raw_path.is_file() or raw_path.stat().st_size < 100:
        raise VoiceSetupError("Recorded audio is empty. Check your microphone permissions and device.")


def convert_audio(
    source: Path, destination: Path, *, input_format: str | None = None, max_seconds: int | None = None
) -> None:
    if input_format is None:
        from .platforms import current

        if current().system == "Windows" and _convert_pcm_wav(source, destination, max_seconds):
            return
    ensure_executable("ffmpeg")
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror", "-y"]
    if input_format:
        cmd += ["-protocol_whitelist", "file", "-f", input_format]
    if input_format == "mov":
        cmd += ["-enable_drefs", "0"]
    cmd += ["-i", str(source), "-map", "0:a:0", "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le"]
    if max_seconds is not None:
        cmd += ["-t", str(max_seconds + 1)]
    execute([*cmd, str(destination)], label="WAV conversion", timeout=30)
    try:
        with wave.open(str(destination), "rb") as wav:
            if (
                wav.getnframes() <= 0
                or wav.getframerate() != 16000
                or wav.getnchannels() != 1
                or wav.getsampwidth() != 2
            ):
                raise ValueError("The recording contains no usable audio.")
            if max_seconds is not None and wav.getnframes() > 16000 * max_seconds:
                raise ValueError(f"Recordings must be {max_seconds} seconds or shorter.")
    except (EOFError, wave.Error) as exc:
        raise ValueError("The recording contains no usable audio.") from exc


def _convert_pcm_wav(source: Path, destination: Path, max_seconds: int | None) -> bool:
    import numpy as np

    if source.suffix.casefold() != ".wav" or destination.suffix.casefold() != ".wav":
        return False
    try:
        if source.stat().st_size > 10 * 1024 * 1024:
            return False
        with wave.open(str(source), "rb") as audio:
            channels = audio.getnchannels()
            rate = audio.getframerate()
            frames = audio.getnframes()
            if (
                audio.getcomptype() != "NONE"
                or audio.getsampwidth() != 2
                or channels not in {1, 2}
                or not 8000 <= rate <= 96000
                or frames <= 0
            ):
                return False
            if max_seconds is not None and frames > rate * max_seconds:
                raise ValueError(f"Recordings must be {max_seconds} seconds or shorter.")
            if frames > rate * 60:
                return False
            samples = np.frombuffer(audio.readframes(frames), dtype=np.int16)
            if samples.size != frames * channels:
                return False
    except (OSError, EOFError, wave.Error):
        return False
    if channels == 2:
        samples = np.rint(samples.reshape((-1, 2)).astype(np.int32).mean(axis=1)).astype(np.int16)
    if rate != 16000:
        target_frames = round(len(samples) * 16000 / rate)
        source_positions = np.arange(len(samples), dtype=np.float64)
        target_positions = np.arange(target_frames, dtype=np.float64) * rate / 16000
        samples = np.rint(np.interp(target_positions, source_positions, samples)).astype(np.int16)
    with wave.open(str(destination), "wb") as converted:
        converted.setnchannels(1)
        converted.setsampwidth(2)
        converted.setframerate(16000)
        converted.writeframes(samples.tobytes())
    return True


def selected_whisper_model() -> Path:
    settings = config.load_settings()
    if settings.whisper_model:
        return Path(settings.whisper_model).expanduser()
    if os.environ.get("BALAJI_WHISPER_MODEL"):
        return WHISPER_MODEL
    multilingual = WHISPER_ROOT / "models" / "ggml-tiny.bin"
    if settings.voice_language != "en" and multilingual.is_file():
        return multilingual
    return WHISPER_MODEL


def transcribe(wav_path: Path, output_stem: Path, *, cancel: Cancellation | None = None) -> str:
    model = selected_whisper_model()
    external = WHISPER_BIN.is_file() and os.access(WHISPER_BIN, os.X_OK)
    if not model.is_file():
        raise VoiceSetupError(f"Whisper model missing: {model}. Run balaji setup.")
    language = config.load_settings().voice_language
    if language != "en" and ".en." in model.name:
        raise VoiceSetupError("Select a multilingual Whisper model for Hindi, Marathi or auto detection.")
    with workload("speech recognition", cancel):
        command = [
            *(
                [str(WHISPER_BIN), "-otxt", "-ojf", "-nt"]
                if external
                else [sys.executable, "-m", "balaji.whisper_worker"]
            ),
            "-m",
            str(model),
            "-f",
            str(wav_path),
            "-of",
            str(output_stem),
            "-l",
            language,
        ]
        if language == "en" and config.load_settings().voice_app_hints:
            settings = config.load_settings()
            base_prompt = "Desktop applications include Brave, Terminal, Calculator, Visual Studio Code, Firefox, Chrome, GitHub, Ollama and Balaji."
            vocabulary = [term.strip() for term in settings.personal_vocabulary if term.strip()]
            hints = base_prompt
            if vocabulary:
                hints += " Personal and technical vocabulary includes " + ", ".join(vocabulary[:100]) + "."
            command.extend(
                [
                    "--prompt",
                    hints,
                ]
            )
        if cancel:
            execute(command, label="Whisper transcription", cancel=cancel)
        else:
            execute(command, label="Whisper transcription")
    transcript_file = Path(str(output_stem) + ".txt")
    if not transcript_file.exists():
        raise VoiceSetupError("Whisper finished but did not write the transcript. Run balaji doctor.")
    text = transcript_file.read_text(encoding="utf-8").strip()
    debug_log(f"whisper transcription={text!r}")
    if text and language == "en":
        try:
            metadata = json.loads(Path(str(output_stem) + ".json").read_text(encoding="utf-8"))
            scores = [
                float(token["p"])
                for segment in metadata["transcription"]
                for token in segment["tokens"]
                if not token["text"].startswith("<|") and any(char.isalnum() for char in token["text"])
            ]
            phrase = " ".join(segment["text"].strip() for segment in metadata["transcription"])
            same_text = text.split() == phrase.split()
            certain = confident_transcript(metadata) and same_text
            if scores and all(0 <= score <= 1 for score in scores):
                debug_log(
                    "whisper confidence "
                    f"min={min(scores):.3f} mean={sum(scores) / len(scores):.3f} "
                    f"gate={speech_gate(phrase)} "
                    f"accepted={certain}"
                )
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            certain = False
            debug_log("whisper confidence metadata unavailable or invalid; rejecting transcript")
        if not certain:
            raise UncertainSpeech(REPEAT_PROMPT)
    return text


def hear(seconds: int) -> str:
    if not 1 <= seconds <= 15:
        raise ValueError("Recording length must be from 1 to 15 seconds.")
    with tempfile.TemporaryDirectory(prefix="balaji_voice_") as tmp:
        root = Path(tmp)
        raw = root / "raw.wav"
        audio = root / "speech.wav"
        stem = root / "transcript"
        print(f"[Microphone] Speak now for {seconds} seconds...")
        record_audio(raw, seconds)
        from .platforms import current

        if current().system == "Windows":
            audio = raw
        else:
            convert_audio(raw, audio)
        return transcribe(audio, stem)


def installed_voices() -> list[str]:
    return sorted(path.stem for path in VOICE_DIR.glob("*.onnx") if path.with_suffix(".onnx.json").is_file())


def verify_reviewed_voice(directory: Path) -> None:
    for name, expected in REVIEWED_PIPER_DIGESTS.items():
        with (directory / name).open("rb") as handle:
            actual = hashlib.file_digest(handle, "sha256").hexdigest()
        if actual != expected:
            raise VoiceSetupError(
                "Voice files differ from the reviewed upstream version. Keep existing files and review the model source."
            )


def install_voice(name: str) -> None:
    """Download a reviewed Piper voice only after the CLI has obtained consent."""
    if name != "en_US-ljspeech-medium":
        raise ValueError("Only the reviewed LJSpeech voice is available for automatic installation")
    config.private_directory(VOICE_DIR)
    if name in installed_voices():
        verify_reviewed_voice(VOICE_DIR)
        return
    with tempfile.TemporaryDirectory(prefix=".voice-install-", dir=VOICE_DIR) as temporary:
        staging = Path(temporary)
        execute(
            [sys.executable, "-m", "piper.download_voices", "--download-dir", str(staging), name],
            label="Piper voice download",
            timeout=300,
        )
        model = staging / f"{name}.onnx"
        metadata = staging / f"{name}.onnx.json"
        if not model.is_file() or not metadata.is_file():
            raise VoiceSetupError("Voice download did not produce both files")
        verify_reviewed_voice(staging)
        if not isinstance(json.loads(metadata.read_text()), dict):
            raise VoiceSetupError("Voice configuration is invalid")
        probe = staging / "diagnostic.wav"
        with workload("speech synthesis"):
            execute(
                [sys.executable, "-m", "piper", "-m", str(model), "--config", str(metadata), "-f", str(probe)],
                input_text="Balaji voice diagnostic.",
                label="Piper voice validation",
                timeout=60,
            )
        with wave.open(str(probe), "rb") as audio:
            if not audio.getnframes():
                raise VoiceSetupError("Downloaded voice failed to synthesize audio")
        # Record the locally verified pinned upstream file hashes.
        manifest = {}
        for path in (model, metadata):
            with path.open("rb") as handle:
                manifest[path.name] = hashlib.file_digest(handle, "sha256").hexdigest()
        for path in (model, metadata):
            path.replace(VOICE_DIR / path.name)
        (VOICE_DIR / f"{name}.integrity.json").write_text(json.dumps(manifest, indent=2) + "\n")


def synthesize(message: str, destination: Path, *, cancel: Cancellation | None = None) -> None:
    """Generate a WAV with the configured local Piper voice."""
    settings = config.load_settings()
    voice_name = settings.voice_name or PIPER_VOICE
    if Path(voice_name).name != voice_name:
        raise VoiceSetupError("Select a local voice name.")
    voice_model = VOICE_DIR / f"{voice_name}.onnx"
    voice_config = VOICE_DIR / f"{voice_name}.onnx.json"
    if not voice_model.is_file() or not voice_config.is_file():
        raise VoiceSetupError(f"Piper voice files missing in {VOICE_DIR}. Download {PIPER_VOICE}.")
    with workload("speech synthesis", cancel):
        command = [
            sys.executable,
            "-m",
            "piper",
            "-m",
            str(voice_model),
            "--config",
            str(voice_config),
            "-f",
            str(destination),
        ]
        if settings.speaking_speed != 1.0:
            command.extend(["--length-scale", str(1 / settings.speaking_speed)])
        if cancel:
            execute(command, label="Piper synthesis", input_text=message + "\n", cancel=cancel)
        else:
            execute(command, label="Piper synthesis", input_text=message + "\n")
    try:
        with wave.open(str(destination), "rb") as wav:
            if wav.getnframes() > 0:
                return
    except (OSError, EOFError, wave.Error) as exc:
        raise VoiceSetupError(
            "Piper could not produce playable audio. Check the Piper installation and voice files."
        ) from exc
    raise VoiceSetupError("Piper produced no speech. Check the voice model and configuration.")


def speak(message: str, *, cancel: Cancellation | None = None) -> None:
    message = " ".join(message.split())[:MAX_SPEECH_CHARS]
    if not message:
        return
    with tempfile.TemporaryDirectory(prefix="balaji_speech_") as tmp:
        speech = Path(tmp) / "reply.wav"
        synthesize(message, speech, **({"cancel": cancel} if cancel else {}))
        from .platforms import current

        current().audio.play(speech, config.load_settings().speaker, cancel)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="BALAJI offline voice assistant for Linux")
    parser.add_argument("--seconds", type=int, default=5, help="push-to-talk recording duration 1..15 seconds")
    parser.add_argument("--listen-only", action="store_true", help="record and transcribe; do not call Ollama")
    parser.add_argument("--say", metavar="TEXT", help="test Piper TTS without Ollama or microphone")
    args = parser.parse_args(argv)
    try:
        if args.say is not None:
            speak(args.say)
            print("Piper speaking test finished.")
            return
        if args.listen_only:
            print("Transcription:", hear(args.seconds) or "<empty audio>")
            return
        storage.init_db()
        from .mcp import state

        state.recover()
        print(f"BALAJI voice | Model: {config.MODEL} | backend: {AUDIO_BACKEND}")
        print("Press Enter to record. Type q then Enter to quit. Mutating tools still require keyboard approval.")
        while True:
            command = input("\n[Enter: talk | q: quit] > ").strip().lower()
            if command in {"q", "quit", "exit"}:
                break
            try:
                question = hear(args.seconds)
            except UncertainSpeech as exc:
                print(exc)
                speak(REPEAT_PROMPT)
                continue
            if not question:
                print("[Whisper] No speech detected. Try again with a quieter room or longer duration.")
                speak(REPEAT_PROMPT)
                continue
            print("You:", question)
            try:
                result = agent.ask(question, "voice", approve_in_terminal)
                if notice := result.get("notice"):
                    print(notice)
                reply = result["answer"]
                print("BALAJI:", reply)
                speak(reply)
            except Cancelled:
                print("Generation stopped. Press Enter to ask again.")
            except InferenceError as exc:
                print(f"Local inference: {exc}")
    except (VoiceSetupError, InferenceError, OSError, ValueError) as e:
        print(f"\n[Setup problem] {e}", file=sys.stderr)
        raise SystemExit(1) from e
    except KeyboardInterrupt:
        print("\nGoodbye!")


if __name__ == "__main__":
    main()
