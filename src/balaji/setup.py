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


def voice_readiness() -> dict[str, bool]:
    from . import voice

    selected = config.load_settings().voice_name or voice.PIPER_VOICE
    return {
        "whisper": voice.WHISPER_BIN.is_file() and voice.selected_whisper_model().is_file(),
        "piper": (
            importlib.util.find_spec("piper") is not None
            and (voice.VOICE_DIR / f"{selected}.onnx").is_file()
            and (voice.VOICE_DIR / f"{selected}.onnx.json").is_file()
        ),
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "playback": shutil.which("aplay") is not None,
    }


def _yes(prompt: Callable[[str], str], message: str) -> bool:
    return prompt(f"{message} [y/N] ").strip().casefold() in {"y", "yes"}


def run(settings: config.Settings, prompt: Callable[[str], str] = input, output: Callable[[str], None] = print) -> bool:
    """Return true once the user finishes setup, including explicitly deferred inference."""
    output("\nWelcome to Balaji AI. Your settings, memory and conversations are stored on this device.")
    output(f"Settings: {config.SETTINGS_PATH}\nDatabase: {config.DB_PATH}")
    report = hardware.detect()
    show_hardware(report, output)

    previous_selection = find_model(settings.model) if config.SETTINGS_PATH.exists() else None
    settings = settings.model_copy(update={"setup_complete": False})
    config.apply_settings(settings)

    if not runtime.is_running():
        if binary := runtime.binary_path(settings):
            output(f"Ollama executable found: {binary}")
        elif installer.supported() and settings.network_mode != "restricted":
            if _yes(prompt, "Contact GitHub for official Ollama release information?"):
                try:
                    release = installer.release_info()
                    output(
                        f"Ollama {release.version}: {gib(release.size)} download; allow at least {gib(release.size * 4)} for installation."
                    )
                    if _yes(prompt, f"Download and install this verified release under {config.DATA_DIR / 'runtime'}?"):
                        settings.ollama_binary = str(installer.install(release, output))
                        config.save_settings(settings)
                except installer.InstallError as exc:
                    output(f"Installation unavailable: {exc}")
        else:
            output("Automatic Ollama installation is unavailable here. See https://ollama.com/download.")
        if runtime.binary_path(settings) and not settings.auto_start_ollama:
            settings.auto_start_ollama = _yes(prompt, "Allow Balaji to start a local Ollama server when needed?")
            config.save_settings(settings)

    try:
        with runtime.ollama_session(settings) as running:
            if running:
                installed = runtime.installed_models()
                output("Local Ollama is running.")
            else:
                installed = []
                output("Local Ollama is unavailable. Inference can be configured later.")
            installed_names = {item.name for item in installed}
            spec, fits = recommend(report, installed_names)
            output(
                f"Recommended: {spec.name}, {spec.quantization}, download {gib(spec.download_bytes)}, context {spec.context_length} tokens."
            )
            if not fits:
                output(
                    "Available memory is currently below the estimate for even the smallest candidate. Close other applications before inference."
                )
            choices = catalog().models
            for index, item in enumerate(choices, 1):
                status = "installed" if item.name in installed_names else gib(item.download_bytes) + " download"
                suitability = "fits current estimate" if fits_now(item, report) else "low available memory"
                output(f"  {index}) {item.name} — {status}; {suitability}")
            if previous_selection is not None:
                spec = previous_selection
                output(f"Saved model choice: {spec.name}.")
            selection = prompt(f"Choose model number, or Enter for {spec.name}: ").strip()
            while selection and (not selection.isdecimal() or not 1 <= int(selection) <= len(choices)):
                selection = prompt("Enter a listed number, or Enter for the recommendation: ").strip()
            if selection:
                spec = choices[int(selection) - 1]
            settings.model = spec.name
            settings.context_length = spec.context_length
            settings.keep_alive = "0s" if report.total_ram < 8 * hardware.GIB else "2m"
            config.apply_settings(settings)
            config.save_settings(settings)

            selected = config.MODEL
            if selected != settings.model:
                output(f"Active BALAJI_MODEL environment override: {selected}")
            chosen = find_model(selected)
            ready = bool(
                running and (runtime.model_verified(chosen, installed) if chosen else selected in installed_names)
            )
            if chosen and running and not ready and selected in installed_names:
                output(
                    "Installed model digest differs from the reviewed catalog; setup will only use the reviewed version."
                )
            if not ready and chosen and running and settings.network_mode != "restricted":
                if report.free_model_disk < chosen.download_bytes + 256 * hardware.MIB:
                    output("Insufficient estimated model storage. Free disk space, then retry setup.")
                elif _yes(
                    prompt, f"Download {chosen.name} ({gib(chosen.download_bytes)}) from the public Ollama registry?"
                ):
                    try:
                        installer.check_registry_manifest(chosen.name, chosen.manifest_sha256)
                        runtime.pull_model(chosen, output)
                        ready = True
                    except (installer.InstallError, runtime.RuntimeErrorLocal) as exc:
                        output(f"Model download needs attention: {exc}")
            elif settings.network_mode == "restricted" and not ready:
                output("Restricted mode blocks network downloads.")

            if (
                ready
                and settings.network_mode != "restricted"
                and _yes(prompt, "Check internet connectivity using the public Ollama model registry?")
            ):
                try:
                    installer.check_registry_manifest(spec.name, spec.manifest_sha256)
                    output("Connectivity: public model registry reachable.")
                except installer.InstallError as exc:
                    output(f"Connectivity check: {exc}")
            health = "unavailable"
            if ready:
                health = "model installed; inference untested"
                if chosen and not fits_now(chosen, report):
                    output("Inference health test may exhaust available RAM.")
                if _yes(prompt, "Run a short local inference health test now?"):
                    from . import inference

                    try:
                        reply = inference.chat([{"role": "user", "content": "Reply with the word OK."}])
                        health = "passed" if reply.get("content", "").strip() else "failed: empty response"
                    except (InferenceError, ValueError) as exc:
                        health = f"failed: {exc}"
            output(f"Inference health: {health}")
    except runtime.RuntimeErrorLocal as exc:
        ready = False
        health = "unavailable"
        output(str(exc))

    if not _yes(prompt, "Initialize or open the local SQLite database?"):
        output("Setup saved but incomplete. Run balaji setup to continue.")
        return False
    storage.init_db()
    with storage.connection() as db:
        db.execute("SELECT 1").fetchone()
    output("SQLite database health: passed. Local document storage is initialized.")
    output(
        "Speech readiness: "
        + ", ".join(f"{name} {'ready' if available else 'missing'}" for name, available in voice_readiness().items())
    )
    output(
        "Use balaji setup --desktop for optional speech and desktop configuration, scope/index commands for approved directories, and mcp commands for integrations."
    )
    if (not ready or health.startswith("failed")) and not _yes(
        prompt, "Finish setup in limited mode and configure inference later?"
    ):
        output("Setup progress saved. Run balaji setup to resume.")
        return False
    settings.setup_complete = True
    config.save_settings(settings)
    output("Setup saved. Run balaji chat, balaji doctor or balaji setup to revisit configuration.")
    return True


def configure_desktop(
    settings: config.Settings, prompt: Callable[[str], str] = input, output: Callable[[str], None] = print
) -> None:
    from pathlib import Path

    from . import desktop_commands, voice

    output(
        "Native desktop readiness: "
        + (
            "Qt graphical session available"
            if desktop_commands.available()
            else "desktop optional dependencies or display unavailable"
        )
    )
    output("Speech readiness: " + ", ".join(f"{name}={ready}" for name, ready in voice_readiness().items()))
    language = prompt("Speech language [en/hi/mr/auto, Enter to keep]: ").strip().lower()
    if language in {"en", "hi", "mr", "auto"}:
        settings = config.Settings.model_validate(settings.model_dump() | {"voice_language": language})
    microphone = prompt("Microphone device [Enter for current]: ").strip()
    if microphone:
        settings.microphone = microphone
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
        "Configuration saved. Run balaji doctor and balaji start. Speech and wake models must be installed separately with your authorization."
    )
