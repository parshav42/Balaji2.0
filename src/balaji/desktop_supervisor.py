"""Restart the Windows desktop child after unexpected exits without a console."""

from __future__ import annotations

import subprocess
import sys
import time
from collections.abc import Callable, Sequence


def supervise(
    command: Sequence[str],
    *,
    spawn: Callable[..., subprocess.Popen] = subprocess.Popen,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    delay = 1.0
    while True:
        child = spawn(
            list(command),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        exit_code = child.wait()
        if exit_code == 0:
            return 0
        sleep(delay)
        delay = min(delay * 2, 30.0)


def run() -> int:
    return supervise([sys.executable, "-m", "balaji", "desktop"])
