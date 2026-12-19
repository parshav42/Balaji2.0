"""The installable Balaji command line."""
from __future__ import annotations

import argparse
import json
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
    sub.add_parser("setup", help="guided hardware-aware configuration")
    sub.add_parser("chat", help="interactive terminal assistant")
    sub.add_parser("status", help="show local runtime and setup status")
    doctor = sub.add_parser("doctor", help="diagnose hardware and local dependencies")
    doctor.add_argument("--json", action="store_true", help="output a machine-readable report")
    sub.add_parser("config", help="show saved settings and data locations")
    benchmark = sub.add_parser("benchmark", help="measure local inference with synthetic prompts")
    benchmark.add_argument("--cancel", action="store_true", help="also measure client cancellation and verify recovery")
    models = sub.add_parser("models", help="inspect and select local models").add_subparsers(dest="model_command", required=True)
    models.add_parser("list", help="list known and installed models")
    select = models.add_parser("select", help="save a reviewed or installed local model")
    select.add_argument("name", nargs="?", help="model name; omit to use the hardware recommendation")
    fallback = models.add_parser("fallback", help="inspect or authorize reviewed local fallback models")
    fallback.add_argument("names", nargs="*", help="authorized catalog model names")
    fallback.add_argument("--clear", action="store_true", help="revoke all automatic fallback authorization")
    voice = sub.add_parser("voice", help="Linux push-to-talk voice")
    voice.add_argument("--seconds", type=int, default=5)
    voice.add_argument("--listen-only", action="store_true")
    voice.add_argument("--say", help="speak text through the local voice engine")
    web = sub.add_parser("web", help="start the local dashboard")
    web.add_argument("--port", type=int, default=8000, choices=range(1, 65536), metavar="PORT")
    offline = sub.add_parser("offline", help="set the application network preference")
    offline.add_argument("--restricted", action="store_true", help="also block setup downloads")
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
    }


def _doctor(settings: config.Settings, as_json: bool) -> int:
    report = hardware.detect()
    status = _status(settings)
    spec, fits = recommend(report, {model["name"] for model in status["installed_models"]})
    if as_json:
        print(json.dumps({"hardware": hardware.describe(report), "status": status,
                          "recommended_model": spec.name, "fits_now": fits}, indent=2))
    else:
        setup.show_hardware(report)
        print(f"Setup: {'complete' if status['setup_complete'] else 'pending'}")
        print(f"Ollama: {'running' if status['ollama_running'] else 'unavailable'}; executable: {status['ollama_binary'] or 'missing'}")
        print(f"Configured model: {config.MODEL}; {'installed' if status['model_installed'] else 'unavailable'}")
        print(f"Recommended model: {spec.name}; {'fits estimated available memory' if fits else 'close other apps before inference'}")
        print(f"Network preference: {settings.network_mode}; internet connectivity: {status['internet_connectivity']}")
        print("Speech:", ", ".join(f"{key} {'ready' if value else 'missing'}" for key, value in status["speech"].items()))
        print(f"Local database: {config.DB_PATH} ({'exists' if status['database_exists'] else 'not yet initialized'})")
        if not status["model_installed"] or not settings.setup_complete:
            print("Run balaji setup to configure missing components.")
    return 0


def _models(args: argparse.Namespace, settings: config.Settings) -> int:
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
            state = "verified installed" if runtime.model_verified(model, installed) else "installed, digest differs" if model.name in names else "not installed"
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
    try:
        settings = config.load_settings()
        config.apply_settings(settings)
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
            print(json.dumps({"settings": settings.model_dump(), "effective_model": config.MODEL,
                              "settings_path": str(config.SETTINGS_PATH), "database": str(config.DB_PATH)}, indent=2))
            return 0
        if args.command == "models":
            return _models(args, settings)
        if args.command == "offline":
            settings.network_mode = "restricted" if args.restricted else "offline"
            config.save_settings(settings)
            print(f"Network preference saved: {settings.network_mode}.")
            return 0
        if args.command == "setup" or not settings.setup_complete:
            if not sys.stdin.isatty():
                print("Guided setup requires an interactive terminal. Run balaji setup.", file=sys.stderr)
                return 2
            if not setup.run(settings):
                return 1
            if args.command == "setup":
                return 0
            settings = config.load_settings()
            config.apply_settings(settings)
        with ExitStack() as stack:
            try:
                running = stack.enter_context(runtime.ollama_session(settings))
            except runtime.RuntimeErrorLocal as exc:
                print(str(exc))
                running = False
            if not running:
                print("Local inference is unavailable. Run balaji setup or balaji doctor.")
            if args.command == "web":
                import uvicorn

                from .server import app

                uvicorn.run(app, host="127.0.0.1", port=args.port)
            elif args.command == "voice":
                from . import voice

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
