"""Isolated authenticated HTTPS Streamable HTTP fixture; no external transmissions."""

import socket
import ssl
import subprocess
import time
from threading import Thread

import pytest
import uvicorn
from fastapi.responses import JSONResponse, RedirectResponse
from mcp.server.fastmcp import FastMCP

from balaji import config
from balaji.mcp import client, dispatcher, registry, state
from balaji.mcp.types import ToolError


@pytest.fixture
def https_mcp(tmp_path):
    cert, key = tmp_path / "cert.pem", tmp_path / "key.pem"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            str(key),
            "-out",
            str(cert),
            "-days",
            "1",
            "-subj",
            "/CN=localhost",
            "-addext",
            "subjectAltName=DNS:localhost,IP:127.0.0.1",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=15,
    )
    peer = FastMCP("tls-fixture", json_response=True, stateless_http=True, log_level="ERROR")
    calls, requests = [], []

    @peer.tool()
    def echo(value: str) -> str:
        calls.append(value)
        return f"Received {value}"

    app = peer.streamable_http_app()

    async def authenticated(scope, receive, send):
        if scope["type"] == "http":
            headers = dict(scope["headers"])
            requests.append((scope["path"], headers.get(b"authorization")))
            if headers.get(b"authorization") != b"Bearer synthetic-phase3-token":
                await JSONResponse({"error": "unauthorized"}, status_code=401)(scope, receive, send)
                return
            if scope["path"] == "/redirect":
                await RedirectResponse("/mcp", status_code=307)(scope, receive, send)
                return
        await app(scope, receive, send)

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    instance = uvicorn.Server(
        uvicorn.Config(
            authenticated,
            host="127.0.0.1",
            port=port,
            ssl_keyfile=str(key),
            ssl_certfile=str(cert),
            log_level="error",
            access_log=False,
        )
    )
    thread = Thread(target=instance.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 5
    while not instance.started and time.monotonic() < deadline:
        time.sleep(0.02)
    assert instance.started
    try:
        yield f"https://127.0.0.1:{port}", ssl.create_default_context(cafile=str(cert)), calls, requests
    finally:
        client.close_all()
        instance.should_exit = True
        thread.join(timeout=5)


def register_remote(server_id, endpoint):
    options = registry.validated_options(server_id, {"kind": "remote", "url": endpoint})
    state.register(server_id, options, registry.fingerprint(server_id, options))


def test_remote_network_policy_tls_auth_confirmation_and_redirect(https_mcp, monkeypatch):
    origin, tls_context, calls, requests = https_mcp
    register_remote("remote", origin + "/mcp")
    lookups = []

    def token(registration):
        lookups.append(registration.id)
        return "synthetic-phase3-token"

    monkeypatch.setattr(registry, "get_token", token)
    # Both modes block before secure-store lookup, DNS/connect, or discovery.
    for mode in ("offline", "restricted"):
        config.save_settings(config.Settings(network_mode=mode))
        with pytest.raises(ToolError, match="remote_network_blocked"):
            client.discover("remote")
    assert lookups == requests == []
    config.save_settings(config.Settings(network_mode="online"))
    # The platform certificate store must reject a self-signed fixture certificate.
    with pytest.raises(ToolError):
        client.discover("remote")
    assert requests == []
    client.close_all()
    monkeypatch.setattr(client, "_tls_verify", lambda: tls_context)
    discovered = client.discover("remote")
    tool = discovered.tools[0]
    assert tool.id == "remote__echo"
    caller = state.local_caller("remote")
    assert dispatcher.invoke(tool.id, {"value": "private synthetic"}, caller).status == "denied"
    assert calls == []
    state.set_permission(tool, "ask")

    shown = []
    denied = dispatcher.invoke(
        tool.id, {"value": "private synthetic"}, caller, approval=lambda name, args: shown.append((name, args)) or False
    )
    assert denied.status == "denied" and calls == []
    assert origin in shown[0][0] and shown[0][1] == {"value": "private synthetic"}
    approved = dispatcher.invoke(tool.id, {"value": "private synthetic"}, caller, approval=lambda *_: True)
    assert approved.ok and calls == ["private synthetic"]
    assert all(auth == b"Bearer synthetic-phase3-token" for _, auth in requests)
    register_remote("redirect", origin + "/redirect")
    before = len([path for path, _ in requests if path == "/mcp"])
    with pytest.raises(ToolError):
        client.discover("redirect")
    assert any(path == "/redirect" for path, _ in requests)
    assert len([path for path, _ in requests if path == "/mcp"]) == before
    config.save_settings(config.Settings(network_mode="restricted"))
    count = len(requests)
    assert dispatcher.invoke(tool.id, {"value": "must not leave"}, caller, approval=lambda *_: True).status == "denied"
    assert len(requests) == count and calls == ["private synthetic"]


def test_remote_credentials_are_scoped_to_registration_revision(monkeypatch):
    class SecureStore:
        def __init__(self):
            self.values = {}

        def set_password(self, service, name, token):
            self.values[service, name] = token

        def get_password(self, service, name):
            return self.values.get((service, name))

    store = SecureStore()
    monkeypatch.setattr(registry, "secure_keyring", lambda: store)
    endpoint = "https://example.invalid/mcp"  # Metadata-only test; no connection.
    register_remote("one", endpoint)
    registry.save_token(registry.get("one"), "synthetic")
    assert registry.get_token(registry.get("one")) == "synthetic"
    register_remote("two", endpoint)
    with pytest.raises(ToolError, match="remote_credential_missing"):
        registry.get_token(registry.get("two"))
    register_remote("one", endpoint)
    with pytest.raises(ToolError, match="remote_credential_missing"):
        registry.get_token(registry.get("one"))
