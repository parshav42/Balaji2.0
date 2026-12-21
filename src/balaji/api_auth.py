"""Owner-only local API token and same-origin browser credential exchange."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import stat
import time
from pathlib import Path

from . import config

COOKIE = "balaji_auth"


def required() -> bool:
    return config.API_AUTH_REQUIRED


def path() -> Path:
    return config.DATA_DIR / "api-token"


def token() -> str:
    config.private_directory(config.DATA_DIR)
    target = path()
    try:
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd, "w") as handle:
            handle.write(secrets.token_urlsafe(32) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    for _ in range(10):
        fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "r") as handle:
            info = os.fstat(handle.fileno())
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.getuid()
                or info.st_nlink != 1
                or info.st_mode & 0o077
            ):
                raise ValueError("Local API token must be a private owner-only regular file.")
            value = handle.read(100).strip()
        if re.fullmatch(r"[A-Za-z0-9_-]{43}", value):
            return value
        time.sleep(0.01)
    raise ValueError("Invalid local API token. Review the private token file.")


def cookie_value(secret: str) -> str:
    return hmac.new(secret.encode(), b"balaji-api-browser-v1", hashlib.sha256).hexdigest()


def matches(supplied: str, expected: str) -> bool:
    try:
        return hmac.compare_digest(supplied.encode(), expected.encode())
    except (UnicodeError, ValueError):
        return False


def authorized(header: str | None, cookie: str | None) -> bool:
    if not required():
        return True
    secret = token()
    return bool(
        header
        and header.startswith("Bearer ")
        and matches(header[7:], secret)
        or cookie
        and matches(cookie, cookie_value(secret))
    )
