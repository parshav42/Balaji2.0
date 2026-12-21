"""Private local command channel for one desktop assistant instance."""

from __future__ import annotations

import json
import os
import socket
import struct
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path
from threading import Event, Thread

from . import config


def socket_path() -> Path:
    return config.DATA_DIR / "desktop.sock"


def send(command: str) -> dict:
    if os.name == "nt":
        from .platforms.windows_ipc import send as send_windows

        return send_windows(command)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as peer:
        peer.settimeout(2)
        peer.connect(str(socket_path()))
        peer.sendall((json.dumps({"command": command}) + "\n").encode())
        data = peer.recv(4096)
        return json.loads(data)


@contextmanager
def serve(handler: Callable[[str], dict]):
    if os.name == "nt":
        from .platforms.windows_ipc import serve as serve_windows

        with serve_windows(handler):
            yield
        return
    import fcntl

    config.private_directory(config.DATA_DIR)
    lock_path = config.DATA_DIR / "desktop.lock"
    with lock_path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("Balaji desktop is already running") from exc
        path = socket_path()
        path.unlink(missing_ok=True)
        done = Event()
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
            server.bind(str(path))
            path.chmod(0o600)
            server.listen(4)
            server.settimeout(0.2)

            def receive():
                while not done.is_set():
                    try:
                        peer, _ = server.accept()
                    except TimeoutError:
                        continue
                    except OSError:
                        return
                    with peer:
                        peer.settimeout(0.5)
                        try:
                            _, uid, _ = struct.unpack("3i", peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
                            if uid != os.getuid():
                                continue
                            data = peer.recv(1024)
                            command = json.loads(data).get("command")
                            if command not in {"activate", "stop", "quit", "status", "mute", "dashboard"}:
                                continue
                            peer.sendall(json.dumps(handler(command)).encode())
                        except (OSError, ValueError, AttributeError):
                            continue

            worker = Thread(target=receive, daemon=True)
            worker.start()
            try:
                yield
            finally:
                done.set()
                server.close()
                worker.join(timeout=1)
                path.unlink(missing_ok=True)
