"""User-scoped local command channel backed by Qt's native local sockets."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable, Generator
from contextlib import contextmanager
from pathlib import Path
from time import monotonic

from PySide6.QtNetwork import QLocalServer, QLocalSocket

ALLOWED_COMMANDS = {"activate", "stop", "quit", "status", "mute", "dashboard"}
MAX_REQUEST_BYTES = 1024
MAX_RESPONSE_BYTES = 4096


def server_name() -> str:
    local = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")).expanduser()
    identity = hashlib.sha256(os.path.normcase(str(local)).encode("utf-8")).hexdigest()[:24]
    return f"balaji-ai-{identity}"


def send(command: str) -> dict:
    peer = QLocalSocket()
    peer.connectToServer(server_name())
    if not peer.waitForConnected(2000):
        raise OSError("Balaji desktop command channel is unavailable.")
    request = (json.dumps({"command": command}) + "\n").encode("utf-8")
    if len(request) > MAX_REQUEST_BYTES:
        raise ValueError("Desktop command request is too large.")
    peer.write(request)
    if not peer.waitForBytesWritten(1000):
        peer.abort()
        raise TimeoutError("Balaji desktop command channel did not respond.")
    response = bytearray()
    deadline = monotonic() + 2
    while b"\n" not in response:
        remaining = int((deadline - monotonic()) * 1000)
        if remaining <= 0 or not peer.waitForReadyRead(remaining):
            break
        response.extend(peer.readAll().data())
        if len(response) > MAX_RESPONSE_BYTES:
            peer.abort()
            raise ValueError("Desktop command response is too large.")
    peer.disconnectFromServer()
    if b"\n" not in response:
        raise TimeoutError("Balaji desktop command channel did not respond.")
    try:
        value = json.loads(bytes(response).split(b"\n", 1)[0])
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError("Balaji desktop returned an invalid command response.") from exc
    if not isinstance(value, dict):
        raise TypeError("Balaji desktop returned an invalid command response.")
    if "error" in value:
        raise RuntimeError("Balaji desktop command failed.")
    return value


@contextmanager
def serve(handler: Callable[[str], dict]) -> Generator[None, None, None]:
    from PySide6.QtCore import QCoreApplication

    if QCoreApplication.instance() is None:
        raise RuntimeError("The Windows desktop command channel requires a Qt application.")
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if not server.listen(server_name()):
        raise RuntimeError(f"Could not start the private desktop command channel: {server.errorString()}")
    buffers: dict[int, bytearray] = {}

    def handle(peer: QLocalSocket) -> None:
        key = id(peer)
        buffer = buffers.setdefault(key, bytearray())
        buffer.extend(peer.readAll().data())
        if len(buffer) > MAX_REQUEST_BYTES:
            peer.abort()
            buffers.pop(key, None)
            return
        if b"\n" not in buffer:
            return
        line, _ = buffer.split(b"\n", 1)
        buffers.pop(key, None)
        try:
            request = json.loads(line)
            command = request.get("command") if isinstance(request, dict) else None
            if command not in ALLOWED_COMMANDS:
                peer.abort()
                return
            response = json.dumps(handler(command)).encode("utf-8") + b"\n"
        except (UnicodeDecodeError, ValueError, TypeError):
            peer.abort()
            return
        except (OSError, RuntimeError):
            response = b'{"error":"desktop_command_failed"}\n'
        if len(response) > MAX_RESPONSE_BYTES:
            peer.abort()
            return
        peer.write(response)
        peer.flush()
        peer.disconnectFromServer()

    def accept_connections() -> None:
        while server.hasPendingConnections():
            peer = server.nextPendingConnection()
            if peer is not None:
                peer.readyRead.connect(lambda client=peer: handle(client))
                peer.disconnected.connect(lambda client=peer: buffers.pop(id(client), None))

    server.newConnection.connect(accept_connections)
    try:
        yield
    finally:
        server.close()
        QLocalServer.removeServer(server_name())
