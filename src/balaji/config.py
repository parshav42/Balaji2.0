"""Private, persistent local settings with legacy environment overrides."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


def data_directory() -> Path:
    from .platforms import current

    return current().paths.data_directory(os.environ.get("BALAJI_HOME"))


def validate_model_name(value: str) -> str:
    import re

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./:-]{0,199}", value):
        raise ValueError("Invalid Ollama model name.")
    if any(part in {"", ".", ".."} for part in value.split("/")) or "cloud" in value.casefold():
        raise ValueError("Choose a local Ollama model.")
    return value


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    setup_complete: bool = False
    model: str = "qwen3:0.6b"
    fallback_models: list[str] = Field(default_factory=list)
    context_length: int = Field(default=2048, ge=512, le=32768)
    keep_alive: str = "0s"
    auto_start_ollama: bool = False
    ollama_binary: str | None = None
    index_roots: list[str] = Field(default_factory=list)
    voice_language: Literal["en", "hi", "mr", "auto"] = "en"
    whisper_model: str = ""
    microphone: str = "default"
    speaker: str = "default"
    voice_app_hints: bool = True
    application_aliases: dict[str, str] = Field(default_factory=dict, max_length=64)
    personal_vocabulary: list[str] = Field(default_factory=list, max_length=100)
    voice_name: str = ""
    speaking_speed: float = Field(default=1.0, ge=0.5, le=2.0)
    wake_enabled: bool = False
    wake_phrase: Literal["Hey Balaji", "Balaji", "Suno"] = "Hey Balaji"
    wake_model: str = ""
    wake_models: dict[str, str] = Field(default_factory=dict, max_length=3)
    wake_threshold: float = Field(default=0.6, ge=0.05, le=1.0)
    continuous_listening_consent: bool = False
    conversation_timeout: int = Field(default=30, ge=5, le=300)
    vad_threshold: int = Field(default=350, ge=50, le=8000)
    recording_limit: int = Field(default=15, ge=2, le=30)
    voice_barge_in: bool = False
    sensitive_content_terms: list[str] = Field(default_factory=list, max_length=100)
    automatic_memory: bool = False
    save_episodes: bool = False
    memory_retention_days: int = Field(default=365, ge=1, le=3650)
    desktop_enabled: bool = True
    desktop_backend: Literal["auto", "wayland", "xcb"] = "auto"
    orb_size: int = Field(default=54, ge=48, le=56)
    orb_x: float = Field(default=0.5, ge=0, le=1)
    orb_y: float = Field(default=0.92, ge=0, le=1)
    orb_hide_ms: int = Field(default=1800, ge=200, le=10000)
    activate_shortcut: str = "Ctrl+Alt+Space"
    stop_shortcut: str = "Ctrl+Alt+X"
    timezone: str = ""
    autostart: bool = False
    browser_search_url: str = ""
    browser_origins: list[str] = Field(default_factory=list)
    browser_headless: bool = False
    browser_executable: str = ""
    file_roots: list[str] = Field(default_factory=list)
    audit_retention_days: int = Field(default=30, ge=1, le=3650)
    network_mode: Literal["offline", "online", "restricted"] = "offline"

    _local_model = field_validator("model")(validate_model_name)

    @field_validator("wake_models")
    @classmethod
    def validate_wake_models(cls, models: dict[str, str]) -> dict[str, str]:
        phrases = {"Hey Balaji", "Balaji", "Suno"}
        if any(phrase not in phrases or not path.strip() for phrase, path in models.items()):
            raise ValueError("Wake models must map supported phrases to non-empty local model paths.")
        return {phrase: path.strip() for phrase, path in models.items()}

    @field_validator("fallback_models")
    @classmethod
    def validate_fallback_models(cls, names: list[str]) -> list[str]:
        return list(dict.fromkeys(validate_model_name(name) for name in names))


def private_directory(path: Path) -> None:
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    if os.name == "posix" and (path == DATA_DIR or DATA_DIR in path.parents):
        path.chmod(0o700)


def load_settings(path: Path | None = None) -> Settings:
    path = path or SETTINGS_PATH
    if not path.exists():
        return Settings()
    try:
        return Settings.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValidationError) as exc:
        raise ValueError(f"Cannot read settings at {path}. Correct or move the file, then run balaji setup.") from exc


def save_settings(settings: Settings, path: Path | None = None) -> None:
    path = path or SETTINGS_PATH
    private_directory(path.parent)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(settings.model_dump_json(indent=2) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


DATA_DIR = data_directory()
SETTINGS_PATH = DATA_DIR / "settings.json"
# An editable checkout may already hold the original assistant database.
ROOT = Path(__file__).resolve().parents[2]
LEGACY_DB = ROOT / "data" / "balaji.sqlite3"
_default_db = (
    LEGACY_DB
    if (ROOT / "pyproject.toml").exists() and LEGACY_DB.is_file() and not os.environ.get("BALAJI_HOME")
    else DATA_DIR / "balaji.sqlite3"
)
DB_PATH = Path(os.environ.get("BALAJI_DB", str(_default_db))).expanduser()
OLLAMA_URL = os.environ.get("BALAJI_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
MODEL = os.environ.get("BALAJI_MODEL", Settings().model)
EMBED_MODEL = os.environ.get("BALAJI_EMBED_MODEL", "").strip()
FALLBACK_MODELS: tuple[str, ...] = ()
CONTEXT_LENGTH = 2048
KEEP_ALIVE = "0s"
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_HISTORY = 16
API_AUTH_REQUIRED = os.environ.get("BALAJI_API_DEV", "0") != "1"


def apply_settings(settings: Settings) -> None:
    global MODEL, FALLBACK_MODELS, CONTEXT_LENGTH, KEEP_ALIVE
    MODEL = validate_model_name(os.environ.get("BALAJI_MODEL", settings.model))
    FALLBACK_MODELS = tuple(settings.fallback_models)
    CONTEXT_LENGTH = settings.context_length
    KEEP_ALIVE = settings.keep_alive


def validate_ollama_url() -> None:
    """Accept only a loopback HTTP origin."""
    url = urlsplit(OLLAMA_URL)
    if (
        url.scheme != "http"
        or url.hostname not in {"localhost", "127.0.0.1", "::1"}
        or url.username is not None
        or url.password is not None
        or url.path not in {"", "/"}
        or url.query
        or url.fragment
    ):
        raise ValueError("BALAJI_OLLAMA_URL must be a local HTTP origin (localhost or 127.0.0.1).")
    _ = url.port  # Validate the port as well.


def ollama_origin() -> str:
    validate_ollama_url()
    url = urlsplit(OLLAMA_URL)
    # Resolve localhost ourselves to avoid a hosts-file or DNS redirect.
    host = "[::1]" if url.hostname == "::1" else "127.0.0.1"
    return f"http://{host}:{url.port or 80}"


if SETTINGS_PATH.is_file():
    # Legacy Python and web entry points use the same saved configuration.
    # CLI loads settings explicitly so corrupt settings produce an actionable error.
    try:
        apply_settings(load_settings())
    except ValueError:
        pass
