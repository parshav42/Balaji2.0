"""The installable Balaji command line."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence
from contextlib import ExitStack
from dataclasses import asdict

from . import __version__, config, hardware, inference, runtime, setup
from .inference_types import InferenceError
from .model_registry import catalog, find_model, recommend
from .resource_manager import active_workload, profile_for


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="balaji", description="Balaji AI — local personal assistant")
    parser.add_argument("--version", action="version", version=f"Balaji AI {__version__}")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("desktop", help="Run the native desktop orb in the foreground")
    for command, help_text in (
        ("start", "Start the graphical assistant"),
        ("stop", "Stop the graphical assistant"),
        ("activate", "Activate the graphical assistant"),
        ("stop-task", "Emergency cancellation"),
        ("dashboard", "Open the secondary local dashboard"),
        ("uninstall", "Remove user startup integration"),
    ):
        sub.add_parser(command, help=help_text)
    autostart = sub.add_parser("autostart", help="Explicitly manage graphical login startup")
    autostart.add_argument("action", choices=["enable", "disable"])
    supervisor = sub.add_parser("desktop-service", help="Prepare optional supervised desktop unit")
    supervisor.add_argument("action", choices=["install", "remove", "run"], help=argparse.SUPPRESS)
    service = sub.add_parser("service", help="Manage the optional user-level scheduler service")
    service.add_argument("action", choices=["install", "remove"])
    schedule = sub.add_parser("schedule", help="Manage persistent reminders and scheduled local workflows")
    schedule.add_argument("action", choices=["list", "add", "workflow", "cancel", "history", "service"])
    schedule.add_argument("value", nargs="?")
    schedule.add_argument("--at")
    schedule.add_argument("--repeat", choices=["once", "daily", "weekly"], default="once")
    schedule.add_argument("--missed", choices=["run", "skip"], default="run")
    schedule.add_argument("--inputs", default="{}")
    setup_parser = sub.add_parser("setup", help="guided hardware-aware configuration")
    setup_parser.add_argument(
        "--desktop", action="store_true", help="include optional speech and desktop configuration"
    )
    sub.add_parser("chat", help="interactive terminal assistant")
    sub.add_parser("status", help="show local runtime and setup status")
    sub.add_parser("test-report", help="Print an allowlisted JSON environment report without personal data")
    doctor = sub.add_parser("doctor", help="diagnose hardware and local dependencies")
    doctor.add_argument("--json", action="store_true", help="output a machine-readable report")
    sub.add_parser("config", help="show saved settings and data locations")
    benchmark = sub.add_parser("benchmark", help="measure local inference with synthetic prompts")
    benchmark.add_argument("--cancel", action="store_true", help="also measure client cancellation and verify recovery")
    models = sub.add_parser("models", help="inspect and select local models").add_subparsers(
        dest="model_command", required=True
    )
    models.add_parser("list", help="list known and installed models")
    install_model = models.add_parser("install", help="Install an explicitly approved reviewed local model")
    install_model.add_argument("name")
    select = models.add_parser("select", help="save a reviewed or installed local model")
    select.add_argument("name", nargs="?", help="model name; omit to use the hardware recommendation")
    fallback = models.add_parser("fallback", help="inspect or authorize reviewed local fallback models")
    fallback.add_argument("names", nargs="*", help="authorized catalog model names")
    fallback.add_argument("--clear", action="store_true", help="revoke all automatic fallback authorization")
    voice = sub.add_parser("voice", help="Offline push-to-talk voice")
    voice.add_argument("--hands-free", action="store_true", help="Listen for the configured wake model")
    voice.add_argument("--seconds", type=int, default=5)
    voice.add_argument("--listen-only", action="store_true")
    voice.add_argument("--debug", action="store_true", help="show live pipeline diagnostics; do not retain audio")
    voice.add_argument("--say", help="speak text through the local voice engine")
    voice_config = sub.add_parser("voice-config", help="Configure local speech and wake word")
    voice_config.add_argument("--language", choices=["en", "hi", "mr", "auto"])
    voice_config.add_argument("--app-hints", choices=["on", "off"], help="Hint common desktop names to English Whisper")
    voice_config.add_argument("--continuous", choices=["on", "off"], help="Consent to follow-up microphone capture")
    voice_config.add_argument("--timeout", type=int, help="Follow-up inactivity timeout in seconds (5–300)")
    voice_config.add_argument("--wake-model")
    voice_config.add_argument(
        "--wake-map", nargs=2, action="append", metavar=("PHRASE", "PATH"),
        help="Replace all wake models and disable standby. Repeat for each validated phrase.",
    )
    voice_config.add_argument("--whisper-model")
    voice_config.add_argument("--wake", choices=["on", "off"])
    voice_config.add_argument("--phrase", choices=["Hey Balaji", "Balaji", "Suno"])
    voice_config.add_argument("--microphone")
    voice_config.add_argument("--speaker")
    voice_config.add_argument("--voice")
    voice_config.add_argument("--speed", type=float)
    voice_config.add_argument(
        "--barge-in-headset", choices=["on", "off"], help="Enable wake interruption while wearing headphones"
    )
    voice_models = sub.add_parser("voice-models", help="Discover and explicitly install a reviewed local Piper voice")
    voice_models.add_argument("action", choices=["list", "install"])
    voice_models.add_argument("name", nargs="?", default="en_US-ljspeech-medium")
    web = sub.add_parser("web", help="start the local dashboard")
    web.add_argument("--port", type=int, default=8000, choices=range(1, 65536), metavar="PORT")
    workflow = sub.add_parser("workflow", help="Register and run declarative local workflows")
    workflow.add_argument("action", choices=["list", "add", "run"])
    workflow.add_argument("value", nargs="?")
    workflow.add_argument("--inputs", default="{}")
    browser_config = sub.add_parser(
        "browser-config", help="Approve exact browser origins and configure dedicated profile"
    )
    browser_config.add_argument("action", choices=["list", "add", "remove", "headless", "executable", "search"])
    browser_config.add_argument("value", nargs="?")
    memory_config = sub.add_parser("memory-config", help="Configure optional recall and episodic memory")
    memory_config.add_argument("--recall", choices=["on", "off"])
    memory_config.add_argument("--episodes", choices=["on", "off"])
    index = sub.add_parser("index", help="Manage explicitly approved document indexing")
    index.add_argument("action", choices=["list", "add", "remove", "sync", "sensitive", "quarantine"])
    index.add_argument("path", nargs="?")
    scope = sub.add_parser("scope", help="Manage approved filesystem directories")
    scope.add_argument("action", choices=["list", "add", "remove"])
    scope.add_argument("path", nargs="?")
    offline = sub.add_parser("offline", help="set the application network preference")
    offline.add_argument("--restricted", action="store_true", help="also block setup downloads")
    sub.add_parser("online", help="Allow explicitly approved remote MCP servers")
    from .mcp.admin import add_commands

    add_commands(sub)
    return parser


def _status(settings: config.Settings) -> dict:
    try:
        models = inference.installed_models()
        running = True
    except InferenceError:
        models = []
        running = False
    try:
        inference.local_model(config.MODEL, models)
        installed = True
    except InferenceError:
        installed = False
    from .desktop_commands import status as desktop_status

    snapshot = hardware.resources()
    profile = profile_for(snapshot.total_ram)
    return {
        "version": __version__,
        "setup_complete": settings.setup_complete,
        "model": config.MODEL,
        "model_installed": installed,
        "fallback_models": list(config.FALLBACK_MODELS),
        "resource_profile": profile.name,
        "total_ram_bytes": snapshot.total_ram,
        "available_ram_bytes": snapshot.available_ram,
        "swap_used_bytes": snapshot.swap_used,
        "swap_total_bytes": snapshot.swap_total,
        "gpus": [asdict(gpu) for gpu in snapshot.gpus],
        "cpu_percent": snapshot.cpu_percent,
        "active_workload": active_workload(),
        "ollama_running": running,
        "ollama_binary": runtime.binary_path(settings),
        "installed_models": [model.__dict__ for model in models],
        "network_mode": settings.network_mode,
        "internet_connectivity": "not probed (offline by default; setup requests approval)",
        "database": str(config.DB_PATH),
        "database_exists": config.DB_PATH.is_file(),
        "speech": setup.voice_readiness(),
        "desktop": desktop_status(),
    }


def _doctor(settings: config.Settings, as_json: bool) -> int:
    report = hardware.detect()
    status = _status(settings)
    from importlib.util import find_spec

    status["mcp_sdk_available"] = find_spec("mcp") is not None
    from .desktop_commands import dependencies

    status["desktop_dependencies"] = dependencies()
    status["wake_model_configured"] = bool(settings.wake_model or settings.wake_models)
    spec, fits = recommend(report, {model["name"] for model in status["installed_models"]})
    if as_json:
        print(
            json.dumps(
                {
                    "hardware": hardware.describe(report),
                    "status": status,
                    "recommended_model": spec.name,
                    "fits_now": fits,
                },
                indent=2,
            )
        )
    else:
        setup.show_hardware(report)
        print(f"Setup: {'complete' if status['setup_complete'] else 'pending'}")
        print(
            f"Ollama: {'running' if status['ollama_running'] else 'unavailable'}; executable: {status['ollama_binary'] or 'missing'}"
        )
        print(f"Configured model: {config.MODEL}; {'installed' if status['model_installed'] else 'unavailable'}")
        print(
            f"Recommended model: {spec.name}; {'fits estimated available memory' if fits else 'close other apps before inference'}"
        )
        print(f"Network preference: {settings.network_mode}; internet connectivity: {status['internet_connectivity']}")
        print(f"MCP SDK: {'available' if status['mcp_sdk_available'] else 'missing'}")
        print(
            "Speech:", ", ".join(f"{key} {'ready' if value else 'missing'}" for key, value in status["speech"].items())
        )
        print(f"Local database: {config.DB_PATH} ({'exists' if status['database_exists'] else 'not yet initialized'})")
        if not status["model_installed"] or not settings.setup_complete:
            print("Run balaji setup to configure missing components.")
    return 0


def _models(args: argparse.Namespace, settings: config.Settings) -> int:
    if args.model_command == "install":
        from . import installer

        spec = find_model(args.name)
        if spec is None or settings.network_mode == "restricted":
            raise ValueError("Use a reviewed catalog model in a download-enabled mode.")
        if hardware.detect().free_model_disk < spec.download_bytes + 256 * hardware.MIB:
            raise ValueError("Insufficient estimated free disk space.")
        if input(
            f"Download {spec.name} ({setup.gib(spec.download_bytes)}) from the official registry? [y/N] "
        ).strip().lower() not in {"y", "yes"}:
            return 1
        with runtime.ollama_session(settings) as running:
            if not running:
                raise ValueError("Start an authorized local Ollama runtime first.")
            installer.check_registry_manifest(spec.name, spec.manifest_sha256)
            runtime.pull_model(spec, print)
        print(f"Installed reviewed model {spec.name}.")
        return 0
    if args.model_command == "fallback":
        if args.clear and args.names:
            raise ValueError("Use model names or --clear, separately.")
        if args.clear or args.names:
            authorized = [config.validate_model_name(name) for name in args.names]
            if any(find_model(name) is None for name in authorized):
                raise ValueError("Automatic fallback requires a reviewed catalog model.")
            settings.fallback_models = list(dict.fromkeys(authorized))
            config.save_settings(settings)
            config.apply_settings(settings)
        print("Authorized local fallback models:", ", ".join(settings.fallback_models) or "none")
        return 0
    try:
        installed = runtime.installed_models()
    except runtime.RuntimeErrorLocal:
        installed = []
        print("Local Ollama unavailable; displaying the reviewed model catalog.")
    names = {model.name for model in installed}
    if args.model_command == "list":
        for model in catalog().models:
            marker = "*" if config.MODEL == model.name else " "
            state = (
                "verified installed"
                if runtime.model_verified(model, installed)
                else "installed, digest differs"
                if model.name in names
                else "not installed"
            )
            print(f"{marker} {model.name:15} {setup.gib(model.download_bytes):>10}  {state}")
        for name in sorted(names - {model.name for model in catalog().models}):
            print(f"  {name} (installed locally; outside reviewed catalog)")
        return 0
    recommendation, _ = recommend(hardware.detect(), names)
    name = config.validate_model_name(args.name or recommendation.name)
    spec = find_model(name)
    if not spec and name not in names:
        raise ValueError("Choose a catalog or installed model from balaji models list.")
    settings.model = name
    if spec:
        settings.context_length = spec.context_length
    config.save_settings(settings)
    config.apply_settings(settings)
    ready = runtime.model_verified(spec, installed) if spec else name in names
    print(f"Selected {name}. {'Local model ready.' if ready else 'Run balaji setup to download or verify it.'}")
    if config.MODEL != name:
        print(f"Environment override BALAJI_MODEL={config.MODEL} is active.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "test-report":
        from importlib.util import find_spec

        report: dict[str, object] = {
            "version": __version__,
            "python": f"{sys.version_info.major}.{sys.version_info.minor}",
            "platform": sys.platform if sys.platform in {"linux", "win32"} else "other",
            "modules_present": {
                name: find_spec(name) is not None
                for name in ("PySide6", "piper", "pywhispercpp", "sounddevice", "pywinauto")
            },
        }
        try:
            profile = config.load_settings()
        except ValueError:
            report["settings"] = "unreadable"
        else:
            report.update(
                continuous=profile.continuous_listening_consent,
                timeout=profile.conversation_timeout,
                wake_enabled=profile.wake_enabled,
                wake_configured=bool(profile.wake_models or profile.wake_model),
            )
        print(json.dumps(report, indent=2))
        return 0
    try:
        settings = config.load_settings()
        config.apply_settings(settings)
        if args.command in {
            "start",
            "stop",
            "activate",
            "stop-task",
            "dashboard",
            "autostart",
            "service",
            "desktop-service",
            "uninstall",
        }:
            from . import desktop_commands, desktop_ipc
            from .platforms import current

            if args.command == "start":
                print(json.dumps(desktop_commands.start()))
            elif args.command in {"stop", "activate", "stop-task"}:
                if args.command == "activate" and not desktop_commands.status().get("running"):
                    desktop_commands.start()
                print(
                    json.dumps(
                        desktop_ipc.send({"stop": "quit", "activate": "activate", "stop-task": "stop"}[args.command])
                    )
                )
            elif args.command == "dashboard":
                desktop_commands.dashboard()
            elif args.command == "autostart":
                print(desktop_commands.autostart(args.action == "enable"))
            elif args.command == "desktop-service":
                if args.action == "run":
                    if current().system != "Windows":
                        raise ValueError("The desktop supervisor is only used by the Windows login task.")
                    from .desktop_supervisor import run as supervise_desktop

                    return supervise_desktop()
                print(desktop_commands.desktop_service_file(args.action == "install"))
            elif args.command == "service":
                print(desktop_commands.service_file(args.action == "install"))
                if current().system == "Windows":
                    print("The Windows scheduler task runs at user logon with limited privileges.")
                else:
                    print("Run systemctl --user daemon-reload; enable the scheduler unit explicitly if desired.")
            else:
                if desktop_commands.status().get("running"):
                    desktop_ipc.send("quit")
                desktop_commands.autostart(False)
                desktop_commands.service_file(False)
                desktop_commands.desktop_service_file(False)
                print(
                    "Startup integration removed. Run pip uninstall balaji-ai to remove the Python package. Local data is retained."
                )
            return 0
        if args.command == "schedule":
            from threading import Event

            from . import scheduler, storage
            from .capabilities import load
            from .mcp import dispatcher, state
            from .platforms import current
            from .terminal import approve_in_terminal

            storage.init_db()
            load()
            if args.action == "list":
                print(json.dumps(scheduler.list_jobs(), indent=2))
            elif args.action == "history":
                print(json.dumps(scheduler.history(), indent=2))
            elif args.action == "service":
                stop = Event()
                try:
                    import signal

                    def notify(text: str) -> None:
                        current().notifications.notify("Balaji reminder: " + text)

                    def shutdown(*_args) -> None:
                        stop.set()
                        scheduler.stop_active()

                    signal.signal(signal.SIGTERM, shutdown)
                    signal.signal(signal.SIGINT, shutdown)
                    scheduler.service(stop, notify)
                finally:
                    stop.set()
            elif not args.value:
                raise ValueError("Provide a reminder, workflow name or job ID.")
            elif args.action == "cancel":
                print("Cancelled" if scheduler.cancel_job(args.value) else "No active schedule")
            elif not args.at:
                raise ValueError("Provide --at with an ISO date and local or offset time.")
            elif args.action == "add":
                outcome = dispatcher.invoke(
                    "schedule__reminder",
                    {"title": args.value, "due": args.at, "recurrence": args.repeat, "missed": args.missed},
                    state.local_caller("schedule-cli"),
                    approval=approve_in_terminal,
                )
                print(outcome.text)
                return 0 if outcome.ok else 1
            elif approve_in_terminal(
                "Schedule exact workflow",
                {"workflow": args.value, "due": args.at, "recurrence": args.repeat, "inputs": args.inputs},
            ):
                print(scheduler.add_workflow(args.value, args.at, json.loads(args.inputs), args.repeat, args.missed))
            return 0
        if args.command == "workflow":
            from pathlib import Path

            from . import storage, workflows
            from .mcp import state
            from .terminal import approve_in_terminal

            storage.init_db()
            if args.action == "list":
                print(json.dumps(workflows.list_workflows(), indent=2))
            elif not args.value:
                raise ValueError("Provide a workflow name or definition file.")
            elif args.action == "add":
                path = Path(args.value)
                if path.stat().st_size > 32768:
                    raise ValueError("Workflow definition too large.")
                print(workflows.register(json.loads(path.read_text())))
            else:
                outcome = workflows.run(
                    args.value, json.loads(args.inputs), state.local_caller("workflow"), approval=approve_in_terminal
                )
                print(outcome.text)
                return 0 if outcome.ok else 1
            return 0
        if args.command == "browser-config":
            from .capabilities.browser import approve_origin, origin

            if args.action == "list":
                print(json.dumps(settings.browser_origins, indent=2))
            elif args.value is None:
                raise ValueError("Supply an exact origin or setting value.")
            elif args.action == "add":
                print(approve_origin(args.value))
            elif args.action == "remove":
                settings.browser_origins = [value for value in settings.browser_origins if value != origin(args.value)]
                config.save_settings(settings)
            elif args.action == "search":
                if "{query}" not in args.value or origin(args.value) not in settings.browser_origins:
                    raise ValueError("Approve the search origin and supply a URL containing {query}.")
                settings.browser_search_url = args.value
                config.save_settings(settings)
            elif args.action == "headless":
                settings.browser_headless = args.value == "on"
                config.save_settings(settings)
            else:
                from pathlib import Path

                executable = Path(args.value).expanduser().resolve(strict=True)
                if not executable.is_file():
                    raise ValueError("Choose an existing browser executable.")
                settings.browser_executable = str(executable)
                config.save_settings(settings)
            return 0
        if args.command == "voice-models":
            from . import voice

            if args.action == "list":
                print(json.dumps(voice.installed_voices(), indent=2))
                return 0
            if args.name != "en_US-ljspeech-medium":
                raise ValueError(
                    "Choose the reviewed en_US-ljspeech-medium voice or configure an existing local voice."
                )
            if settings.network_mode == "restricted":
                raise ValueError("Restricted mode blocks model downloads.")
            if input(f"Download reviewed Piper voice {args.name} from upstream? [y/N] ").strip().lower() not in {
                "y",
                "yes",
            }:
                return 1
            voice.install_voice(args.name)
            settings.voice_name = args.name
            config.save_settings(settings)
            print("Piper voice installed and local synthesis validated.")
            return 0
        if args.command == "voice-config":
            updates = {
                "continuous_listening_consent": args.continuous == "on" if args.continuous else None,
                "conversation_timeout": args.timeout,
                "voice_language": args.language,
                "voice_app_hints": args.app_hints == "on" if args.app_hints is not None else None,
                "whisper_model": args.whisper_model,
                "wake_model": args.wake_model,
                "wake_phrase": args.phrase,
                "microphone": args.microphone,
                "speaker": args.speaker,
                "voice_name": args.voice,
                "speaking_speed": args.speed,
                "wake_enabled": args.wake == "on" if args.wake is not None else None,
                "voice_barge_in": args.barge_in_headset == "on" if args.barge_in_headset is not None else None,
            }
            if args.wake_map:
                if args.wake == "on" or args.wake_model is not None or args.phrase:
                    raise ValueError("Configure the wake map separately from legacy options or enabling wake.")
                from pathlib import Path

                paths = {phrase: str(Path(path).expanduser().resolve(strict=True)) for phrase, path in args.wake_map}
                if len(paths) != len(args.wake_map) or any(
                    not Path(path).is_file() or Path(path).suffix not in {".npz", ".onnx"} for path in paths.values()
                ):
                    raise ValueError("Use distinct phrases and existing .npz or .onnx files.")
                updates.update(wake_models=paths, wake_model="", wake_enabled=False, voice_barge_in=False)
            config.save_settings(
                config.Settings.model_validate(
                    settings.model_dump() | {k: v for k, v in updates.items() if v is not None}
                )
            )
            print("Voice settings saved.")
            return 0
        if args.command == "memory-config":
            if args.recall is not None:
                settings.automatic_memory = args.recall == "on"
            if args.episodes is not None:
                settings.save_episodes = args.episodes == "on"
            config.save_settings(settings)
            print(json.dumps({"automatic_memory": settings.automatic_memory, "episodes": settings.save_episodes}))
            return 0
        if args.command == "index":
            from . import storage
            from .capabilities import load, memory
            from .mcp import dispatcher, state
            from .terminal import approve_in_terminal

            storage.init_db()
            load()
            if args.action == "list":
                print(json.dumps(settings.index_roots, indent=2))
            elif args.action in {"sensitive", "quarantine"}:
                from .capabilities.documents import sensitive_index_ids

                identifiers = sensitive_index_ids()
                print(f"Sensitive index records detected: {len(identifiers)} (IDs only): {identifiers[:500]}")
                if args.action == "quarantine" and identifiers:
                    quarantine_result = dispatcher.invoke(
                        "documents__quarantine_index",
                        {"ids": identifiers[:500]},
                        state.local_caller(),
                        approval=approve_in_terminal,
                    )
                    print(quarantine_result.text)
                    return 0 if quarantine_result.ok else 1
            elif args.action == "sync":
                index_result = dispatcher.invoke(
                    "documents__sync_index",
                    {"root": args.path} if args.path else {},
                    state.local_caller(),
                    approval=approve_in_terminal,
                )
                print(index_result.text)
                return 0 if index_result.ok else 1
            elif not args.path:
                raise ValueError("Supply an approved directory path.")
            elif args.action == "add":
                print(memory.approve_index(args.path))
            else:
                memory.remove_index(args.path)
            return 0
        if args.command == "scope":
            from pathlib import Path

            from .capabilities.scopedfs import approve_root

            if args.action == "list":
                print(json.dumps(settings.file_roots, indent=2))
            elif not args.path:
                raise ValueError("Supply an exact directory path.")
            elif args.action == "add":
                print("Approved directory: " + approve_root(args.path))
            else:
                target = str(Path(args.path).expanduser().resolve())
                settings.file_roots = [root for root in settings.file_roots if root != target]
                removed_indexes = [root for root in settings.index_roots if Path(root).is_relative_to(Path(target))]
                settings.index_roots = [root for root in settings.index_roots if root not in removed_indexes]
                config.save_settings(settings)
                if removed_indexes:
                    from .capabilities.memory import remove_index

                    for root in removed_indexes:
                        remove_index(root)
                print("Scope removed.")
            return 0
        if args.command == "doctor":
            return _doctor(settings, args.json)
        if args.command == "benchmark":
            from .benchmark import run

            result = run(measure_cancellation=args.cancel)
            print(json.dumps(result, indent=2))
            return 0 if result.get("status") == "completed" else 1
        if args.command == "status":
            print(json.dumps(_status(settings), indent=2))
            return 0
        if args.command == "config":
            print(
                json.dumps(
                    {
                        "settings": settings.model_dump(),
                        "effective_model": config.MODEL,
                        "settings_path": str(config.SETTINGS_PATH),
                        "database": str(config.DB_PATH),
                    },
                    indent=2,
                )
            )
            return 0
        if args.command == "models":
            return _models(args, settings)
        if args.command in {"mcp", "permissions", "tools", "audit"}:
            from .mcp.admin import run as run_mcp

            return run_mcp(args)
        if args.command in {"offline", "online"}:
            settings.network_mode = (
                "online" if args.command == "online" else "restricted" if args.restricted else "offline"
            )
            config.save_settings(settings)
            print(f"Network preference saved: {settings.network_mode}.")
            return 0
        if args.command == "desktop":
            from .desktop_commands import available, desktop_environment

            if not available():
                raise ValueError("Run balaji setup in a graphical session, or use balaji chat.")
            env = desktop_environment(settings)
            if env.get("QT_QPA_PLATFORM") != os.getenv("QT_QPA_PLATFORM") or env.get("LD_LIBRARY_PATH") != os.getenv(
                "LD_LIBRARY_PATH"
            ):
                os.execve(sys.executable, [sys.executable, "-m", "balaji", "desktop"], env)
            from .desktop import run as desktop_run

            with runtime.ollama_session(settings):
                return desktop_run()
        if args.command == "setup" or not settings.setup_complete:
            if not sys.stdin.isatty():
                print("Guided setup requires an interactive terminal. Run balaji setup.", file=sys.stderr)
                return 2
            if not setup.run(settings):
                return 1
            if args.command == "setup":
                if getattr(args, "desktop", False):
                    setup.configure_desktop(config.load_settings())
                return 0
            settings = config.load_settings()
            config.apply_settings(settings)
        if args.command is None and settings.desktop_enabled:
            from . import desktop_commands

            if desktop_commands.available():
                print(json.dumps(desktop_commands.start()))
                return 0
        if args.command == "voice" and args.debug:
            from . import storage, voice
            from .mcp import state
            from .voice_session import VoiceSession

            if not sys.stdin.isatty():
                raise ValueError("Voice debug mode requires an interactive terminal.")
            os.environ["BALAJI_VOICE_DEBUG"] = "1"
            storage.init_db()
            state.recover()
            controller = VoiceSession(
                lambda value: print(f"[voice-state] {value.value}", flush=True),
                lambda pending: voice.approve_in_terminal(pending["tool_name"], pending["arguments"]),
            )
            print("Voice debug mode: press Enter, speak one command, then wait for the spoken result.")
            print("Diagnostics include transcript and routing only; raw microphone audio is not retained.")
            try:
                while input("[Enter: listen | q: quit] > ").strip().casefold() not in {"q", "quit", "exit"}:
                    print(f"Balaji: {controller.run()}", flush=True)
            except KeyboardInterrupt:
                print("\nVoice debug mode stopped.")
            return 0
        with ExitStack() as stack:
            from .mcp.client import close_all

            stack.callback(close_all)
            try:
                running = stack.enter_context(runtime.ollama_session(settings))
            except runtime.RuntimeErrorLocal as exc:
                print(str(exc))
                running = False
            if not running:
                print("Local inference is unavailable. Run balaji setup or balaji doctor.")
            if args.command == "web":
                import uvicorn

                from . import api_auth
                from .server import app

                if api_auth.required():
                    api_auth.token()
                    print(f"Local dashboard login token: {api_auth.path()}")
                uvicorn.run(app, host="127.0.0.1", port=args.port)
            elif args.command == "voice":
                from . import voice

                if args.hands_free:
                    from . import storage
                    from .voice_session import VoiceSession, VoiceState

                    storage.init_db()
                    if not settings.wake_enabled or not (settings.wake_model or settings.wake_models):
                        raise ValueError("Configure and explicitly enable a local wake model using voice-config first.")
                    controller = VoiceSession(
                        lambda value: print(value.value, flush=True),
                        lambda pending: voice.approve_in_terminal(pending["tool_name"], pending["arguments"]),
                    )
                    while True:
                        print(
                            controller.run_conversation(
                                wake=not controller.barge_in_requested,
                                followups=settings.continuous_listening_consent,
                                inactivity_timeout=settings.conversation_timeout,
                            ),
                            flush=True,
                        )
                        if controller.status in {VoiceState.ERROR, VoiceState.CANCELLED}:
                            break
                    return 0
                voice_args = ["--seconds", str(args.seconds)]
                if args.listen_only:
                    voice_args.append("--listen-only")
                if args.say is not None:
                    voice_args.extend(["--say", args.say])
                voice.main(voice_args)
            else:
                from . import terminal

                terminal.main()
        return 0
    except (ValueError, OSError, InferenceError, runtime.RuntimeErrorLocal) as exc:
        print(f"Balaji: {exc}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted. Run balaji setup to resume configuration if needed.")
        return 130
