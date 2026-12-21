"""Operator-approved exact server registration and credential references."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from balaji import config

from . import state
from .types import ToolError, digest, valid_server_id


@dataclass(frozen=True)
class Registration:
    id: str
    kind: str
    options: dict
    fingerprint: str
    revision: str
    approved: bool

    @property
    def destination(self) -> str:
        if self.kind == "builtin":
            return "Balaji local database/system (this device)"
        if self.kind == "remote":
            return self.options["url"]
        return "Local process " + self.options["command"]


def _file_digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def validated_options(server_id: str, options: dict) -> dict:
    if not valid_server_id(server_id) or server_id == "builtin":
        raise ValueError("Use a unique lowercase server ID, excluding builtin.")
    kind = options.get("kind")
    if kind == "stdio":
        raw = options.get("command")
        args = options.get("args", [])
        if not isinstance(raw, str) or not Path(raw).is_absolute() or not isinstance(args, list):
            raise ValueError("Supply an absolute executable and structured arguments.")
        path = Path(os.path.abspath(raw))  # Preserve virtualenv executable paths.
        if (
            not path.is_file()
            or not os.access(path, os.X_OK)
            or not all(isinstance(a, str) and "\0" not in a for a in args)
        ):
            raise ValueError("The local executable or arguments are invalid.")
        return {"kind": "stdio", "command": str(path), "args": args}
    if kind == "remote":
        url = options.get("url")
        if not isinstance(url, str):
            raise ValueError("Supply an approved HTTPS MCP endpoint.")
        parsed = urlsplit(url)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("An HTTPS endpoint without credentials, query or fragment is required.")
        _ = parsed.port
        return {"kind": "remote", "url": url}
    raise ValueError("Server must be stdio or remote.")


def fingerprint(server_id: str, options: dict) -> str:
    files = []
    if options["kind"] == "stdio":
        paths = [
            options["command"],
            *(arg for arg in options["args"] if Path(arg).is_absolute() and Path(arg).is_file()),
        ]
        for path in paths:
            files.append([path, _file_digest(Path(path))])
    return digest([server_id, options, files])


def _registration(row: dict) -> Registration:
    options = row["configuration"]
    try:
        current = fingerprint(row["id"], options)
    except OSError:
        current = "unavailable"
    return Registration(
        row["id"],
        options["kind"],
        options,
        current,
        row["revision"],
        row["approved"] is not None and row["approved"] == current,
    )


def registrations() -> list[Registration]:
    return [get("builtin"), *(_registration(row) for row in state.servers())]


def get(server_id: str) -> Registration:
    if server_id == "builtin":
        return Registration("builtin", "builtin", {}, "builtin", "builtin", True)
    row = state.server(server_id)
    if row:
        return _registration(row)
    raise ToolError("unknown_server", "denied")


def authorized(server_id: str) -> Registration:
    registration = get(server_id)
    if not state.server_enabled(server_id):
        raise ToolError("server_disconnected", "denied")
    if not registration.approved:
        raise ToolError("server_not_approved", "denied")
    if registration.kind == "remote" and config.load_settings().network_mode != "online":
        raise ToolError("remote_network_blocked", "denied")
    return registration


def secure_keyring():
    import keyring

    backend = keyring.get_keyring()
    secure = (
        "keyring.backends.SecretService",
        "keyring.backends.kwallet",
        "keyring.backends.macOS",
        "keyring.backends.Windows",
    )
    if not type(backend).__module__.startswith(secure):
        raise ToolError("secure_credential_store_unavailable", "denied")
    return backend


def save_token(registration: Registration, token: str) -> None:
    if not token.strip():
        raise ValueError("An authentication token is required.")
    try:
        secure_keyring().set_password("balaji-ai-mcp", digest([registration.fingerprint, registration.revision]), token)
    except ToolError:
        raise
    except Exception as exc:
        raise ToolError("secure_credential_store_unavailable", "denied") from exc


def get_token(registration: Registration) -> str:
    try:
        token = secure_keyring().get_password(
            "balaji-ai-mcp", digest([registration.fingerprint, registration.revision])
        )
    except ToolError:
        raise
    except Exception as exc:
        raise ToolError("secure_credential_store_unavailable", "denied") from exc
    if not token:
        raise ToolError("remote_credential_missing", "denied")
    return token
