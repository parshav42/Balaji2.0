"""Interactive first-run setup that preserves progress and requires download approval."""

from __future__ import annotations

import importlib.util
import shutil
from collections.abc import Callable

from . import config, hardware, installer, runtime, storage
from .inference_types import InferenceError
from .model_registry import catalog, find_model, fits_now, recommend


def gib(value: int) -> str:
    return f"{value / hardware.GIB:.2f} GiB"


def show_hardware(report: hardware.Hardware, output: Callable[[str], None] = print) -> None:
    def availability(value: bool | None) -> str:
        return "detected" if value is True else "unavailable" if value is False else "unknown"

    output(f"{report.system} · {report.os_version} · {report.architecture} · Python {report.python}")
    output(f"CPU: {report.logical_cores} logical cores, {report.physical_cores or 'unknown'} physical")
    relevant_flags = {"sse4_2", "avx", "avx2", "avx512f", "fma", "asimd", "neon", "dotprod", "sve"}
    acceleration = ", ".join(flag for flag in report.cpu_flags if flag in relevant_flags)
    output(f"CPU acceleration instructions: {acceleration or 'unverified'}")
    output(f"RAM: {gib(report.available_ram)} available of {gib(report.total_ram)}")
    output(
        f"Disk: {gib(report.free_data_disk)} free for Balaji, {gib(report.free_model_disk)} for models (local estimate)"
    )
    for gpu in report.gpus:
        memory = (
            f", {gib(gpu.available_vram)} available VRAM"
            if gpu.available_vram is not None
            else ", available VRAM unknown"
        )
        output(f"GPU: {gpu.name} ({gpu.acceleration}{memory})")
    if not report.gpus:
        output("GPU: no compatible accelerator confirmed; CPU profile")
    from . import voice

    if voice.input_muted(config.load_settings().microphone):
        output(voice.MUTED_INPUT)
    output(f"Microphone: {availability(report.microphone)}; speaker: {availability(report.speaker)}")
    output(
        f"Desktop: {report.desktop or 'unknown'}; session: {report.session_type or 'unknown'}; file opener: {availability(report.can_open_files)}"
    )
    from .platforms import current

    capabilities = current().capabilities
    states = ", ".join(f"{name}={feature.level}" for name, feature in capabilities.features.items())
    output(f"Platform adapter: {capabilities.system} ({'targeted' if capabilities.targeted else 'unsupported'}): {states}")
    for limitation in capabilities.limitations:
        output(f"Platform limitation: {limitation}")


def voice_readiness() -> dict[str, bool]:
    from . import voice
    from .platforms import current

    selected = config.load_settings().voice_name or voice.PIPER_VOICE
    platform = current()
    _, speaker = platform.audio.devices()
    return {
        "whisper": (voice.WHISPER_BIN.is_file() or importlib.util.find_spec("pywhispercpp") is not None)
        and voice.selected_whisper_model().is_file(),
        "piper": (
            importlib.util.find_spec("piper") is not None
            and (voice.VOICE_DIR / f"{selected}.onnx").is_file()
            and (voice.VOICE_DIR / f"{selected}.onnx.json").is_file()
        ),
        "ffmpeg": platform.system == "Windows" or shutil.which("ffmpeg") is not None,
        "playback": speaker is True,
    }


def _yes(prompt: Callable[[str], str], message: str) -> bool:
    return prompt(f"{message} [y/N] ").strip().casefold() in {"y", "yes"}


def run(settings: config.Settings, prompt: Callable[[str], str] = input, output: Callable[[str], None] = print) -> bool:
    import sqlite3

    try:
        return _guided(settings.model_copy(), prompt, output)
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        output(f"Setup incomplete: {exc}. Correct the problem and run balaji setup to resume.")
        return False


def _guided(settings: config.Settings, prompt: Callable[[str], str], output: Callable[[str], None]) -> bool:
    from . import desktop_commands, provision, voice

    output(f"Checking hardware. Local settings and memory live in {config.DATA_DIR}.")
    report = hardware.detect()
    show_hardware(report, output)
    output("Checking system dependencies")
    limited = bool(provision.system_checks(settings, output))
    running = runtime.is_running()
    installed = runtime.installed_models() if running else []
    names = {item.name for item in installed}
    binary = runtime.binary_path(settings)
    release = None if running or binary else provision.ollama_release()
    output(f"Ollama: {binary or ('running' if running else 'missing')}.")
    output(
        "Installed models: "
        + (
            ", ".join(sorted(names))
            if running and names
            else "none visible. Stopped services are rechecked before downloading."
        )
    )
    choices = catalog().models
    spec, _ = recommend(report, names)
    if report.total_ram <= 4 * hardware.GIB:
        spec = choices[0]
    if config.SETTINGS_PATH.exists():
        spec = find_model(settings.model) or spec
    for i, candidate in enumerate(choices, 1):
        status = "installed" if candidate.name in names else gib(candidate.download_bytes)
        output(f"{i}) {candidate.name} · {status} · {candidate.ram_gib} GB RAM suggested")
    choice = prompt(f"Choose model number or Enter for {spec.name}: ").strip()
    while choice and choice not in {str(i) for i in range(1, len(choices) + 1)}:
        choice = prompt("Enter a listed number or press Enter: ").strip()
    if choice:
        spec = choices[int(choice) - 1]
    settings.model = spec.name
    settings.context_length = spec.context_length
    settings.keep_alive = "0s" if report.total_ram < 8 * hardware.GIB else "2m"
    settings.setup_complete = False
    config.apply_settings(settings)
    chosen = find_model(config.MODEL)
    files = provision.speech_files(settings)
    missing = {path: item for path, item in files.items() if not provision.present(path, item)}
    llm_size = chosen.download_bytes if chosen and chosen.name not in names else 0
    archive_size = release.size if release else 0
    speech_size = sum(item.size for item in missing.values())
    output(
        f"Ollama {release.version if release else 'local'} · MIT source, separate bundled library terms · {archive_size:,} bytes"
    )
    output(
        f"{config.MODEL} · {catalog().license if chosen else 'external model, check its license'} · up to {llm_size:,} bytes"
    )
    output(
        "Whisper tiny.en · MIT. Piper CLI · GPL-3.0-or-later. LJSpeech voice · MIT repository, public-domain corpus."
    )
    for path, item in files.items():
        output(f"{item.version} · {f'{item.size:,} bytes' if path in missing else 'verified locally'}")
    reserve = archive_size * 4 + speech_size + llm_size + (256 * hardware.MIB if llm_size else 0)
    output(
        f"Maximum download {archive_size + speech_size + llm_size:,} bytes. Allow {gib(reserve)} free disk, including extraction space."
    )
    output("Local document search uses no embedding download. Setup never records or plays microphone audio.")
    restricted = settings.network_mode == "restricted"
    if restricted:
        output("Restricted mode blocks downloads. Only local resources will be used.")
    approved = _yes(
        prompt,
        "Allow local Ollama startup as needed, local diagnostics and "
        + ("no downloads?" if restricted else "the listed missing downloads from GitHub, Ollama and Hugging Face?"),
    )
    download = approved and not restricted
    config.save_settings(settings)
    output("Configuring local AI")
    if approved:
        if release and download:
            settings.ollama_binary = str(installer.install(release, output))
        if runtime.binary_path(settings):
            settings.auto_start_ollama = True
        config.save_settings(settings)
    ready = False
    if running or approved:
        with runtime.ollama_session(settings) as online:
            if online:
                local = runtime.installed_models()
                ready = runtime.model_verified(chosen, local) if chosen else any(m.name == config.MODEL for m in local)
                if chosen and not ready and any(m.name == chosen.name for m in local):
                    raise installer.InstallError(
                        "Local model digest differs from catalog. Review the installed model or choose another"
                    )
                if chosen and download and llm_size and not ready:
                    if report.free_model_disk < llm_size + 256 * hardware.MIB:
                        raise installer.InstallError(
                            "Insufficient model storage. Free space in Ollama's model directory"
                        )
                    installer.check_registry_manifest(chosen.name, chosen.manifest_sha256)
                    runtime.pull_model(chosen, output)
                    ready = True
                if ready and approved and chosen:
                    if fits_now(chosen, hardware.detect()):
                        from . import inference

                        try:
                            reply = inference.chat([{"role": "user", "content": "Reply with the word OK."}])
                            if not reply.get("content", "").strip():
                                raise ValueError("empty inference response")
                            output("Local inference returned a response.")
                        except (InferenceError, ValueError) as exc:
                            output(f"Inference check failed: {exc}. Run balaji doctor.")
                            limited = True
                    else:
                        output("Low available memory. Close applications and run balaji benchmark to test inference.")
                        limited = True
    if not ready and not running and not binary and not release:
        if report.system == "Windows":
            output("Install Ollama for Windows from https://ollama.com/download, then rerun balaji setup.")
        else:
            output("Automatic Ollama installation needs Linux x86-64 or ARM64. See https://ollama.com/download.")
    if not ready:
        output("Local inference unavailable. Start Ollama or rerun balaji setup to install a reviewed model.")
        limited = True
    for title, is_whisper in (("Preparing English speech recognition", True), ("Preparing voice synthesis", False)):
        output(title)
        for path, item in missing.items():
            if (item == provision.WHISPER) == is_whisper and download:
                provision.fetch(path, item, output)
    output("Configuring desktop orb")
    if not desktop_commands.available():
        if report.system == "Windows":
            output("No Windows desktop session or required Qt components detected.")
        else:
            output("No Qt graphical session detected. Sign into a Linux desktop before balaji start.")
        limited = True
    elif desktop_commands.desktop_environment(settings).get("QT_QPA_PLATFORM", "") == "wayland" or (
        report.session_type == "wayland" and desktop_commands.dependencies()["selected_backend"] == "auto"
    ):
        output(
            "Native Wayland hides the orb. Use X11 or install XWayland and the XCB cursor library, then restart Balaji."
        )
        limited = True
    output("Checking microphone")
    if voice.input_muted(settings.microphone):
        output(voice.MUTED_INPUT)
        limited = True
    if not report.microphone:
        output(
            "Input unconfirmed. Check Windows Sound settings."
            if report.system == "Windows"
            else "Input unconfirmed. Check system sound settings and arecord -l."
        )
        limited = True
    output("Checking speaker")
    if not report.speaker:
        output(
            "Output unconfirmed. Check Windows Sound settings."
            if report.system == "Windows"
            else "Output unconfirmed. Check system sound settings and aplay -l."
        )
        limited = True
    output("Running functionality tests")
    storage.init_db()
    with storage.connection() as db:
        db.execute("SELECT 1").fetchone()
    output("SQLite passed.")
    speech = voice_readiness()
    if not all(speech.values()):
        output(
            "Speech missing: "
            + ", ".join(k for k, v in speech.items() if not v)
            + ". Install missing utilities and rerun balaji setup."
        )
        limited = True
    elif approved and settings.voice_language == "en":
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            try:
                voice.synthesize("What time is it?", root / "sample.wav")
                voice.convert_audio(root / "sample.wav", root / "input.wav")
                text = voice.transcribe(root / "input.wav", root / "result")
                if text.lower().strip(" .?!") != "what time is it":
                    raise ValueError(f"unexpected synthetic transcript {text!r}")
                output("Local synthetic speech round trip passed.")
            except (RuntimeError, OSError, ValueError, InferenceError) as exc:
                output(f"Speech test failed: {exc}. Check balaji doctor and balaji voice --debug.")
                limited = True
    settings.setup_complete = True
    config.save_settings(settings)
    output(
        "Setup completed"
        + (" in limited mode" if limited else "")
        + ". Run balaji start, then balaji activate. Use balaji doctor for details."
    )
    return True


def configure_desktop(
    settings: config.Settings, prompt: Callable[[str], str] = input, output: Callable[[str], None] = print
) -> None:
    from pathlib import Path

    from . import desktop_commands, voice
    from .platforms import current

    platform = current()

    output(
        "Native desktop readiness: "
        + (
            "Qt graphical session available"
            if desktop_commands.available()
            else "desktop optional dependencies or display unavailable"
        )
    )
    output("Speech readiness: " + ", ".join(f"{name}={ready}" for name, ready in voice_readiness().items()))
    if platform.system == "Windows":
        for direction in ("input", "output"):
            devices = platform.audio.device_names(direction)
            output(f"Available {direction} devices: " + (", ".join(devices) or "none detected"))
    language = prompt("Speech language [en/hi/mr/auto, Enter to keep]: ").strip().lower()
    if language in {"en", "hi", "mr", "auto"}:
        settings = config.Settings.model_validate(settings.model_dump() | {"voice_language": language})
    microphone = prompt("Microphone device [Enter for current]: ").strip()
    if microphone:
        settings.microphone = microphone
    speaker = prompt("Speaker device [Enter for current]: ").strip()
    if speaker:
        settings.speaker = speaker
    voice_name = prompt("Installed Piper voice name [Enter for current]: ").strip()
    if voice_name:
        settings.voice_name = voice_name
    model = prompt("Trained local .npz or .onnx wake model [Enter to defer]: ").strip()
    if model:
        path = Path(model).expanduser().resolve()
        if path.is_file() and path.suffix in {".npz", ".onnx"}:
            settings.wake_model = str(path)
            settings.wake_enabled = _yes(prompt, "Enable the local microphone wake listener?")
        else:
            output("Wake model unavailable. Training instructions are in docs/speech.md.")
    config.save_settings(settings)
    if _yes(prompt, "Test the configured microphone and Whisper model now?"):
        try:
            output("Recognized: " + voice.hear(3))
        except (RuntimeError, OSError, ValueError) as exc:
            output(f"Microphone/recognition unavailable: {exc}")
    if _yes(prompt, "Play a short local speech diagnostic now?"):
        try:
            voice.speak("Balaji audio diagnostic.")
            output("Audio playback command completed. Confirm you heard it.")
        except (RuntimeError, OSError, ValueError) as exc:
            output(f"Speech unavailable: {exc}")
    if desktop_commands.available() and _yes(prompt, "Enable Balaji graphical startup at login?"):
        desktop_commands.autostart(True)
    output(
        "Configuration saved. Run balaji doctor and balaji start. Wake activation requires a separately trained model."
    )
