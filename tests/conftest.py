import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from balaji import config, hardware, inference, storage
from balaji.model_registry import catalog
from balaji.ollama_client import OllamaProvider
from balaji.ollama_transport import Timeouts


@pytest.fixture(autouse=True)
def local_db(monkeypatch, tmp_path):
    # Legacy API regression fixtures explicitly exercise the local development mode.
    monkeypatch.setattr(config, "API_AUTH_REQUIRED", False)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "app")
    monkeypatch.setattr(config, "SETTINGS_PATH", config.DATA_DIR / "settings.json")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "balaji-test.sqlite3")
    monkeypatch.setattr(config, "MODEL", "qwen3:0.6b")
    monkeypatch.setattr(config, "FALLBACK_MODELS", ())
    monkeypatch.setattr(config, "CONTEXT_LENGTH", 2048)
    monkeypatch.setattr(config, "KEEP_ALIVE", "0s")
    monkeypatch.setattr(config, "EMBED_MODEL", "")
    monkeypatch.setattr(config, "OLLAMA_URL", "http://127.0.0.1:1")
    monkeypatch.setattr(inference, "_provider", None)
    monkeypatch.delenv("BALAJI_MODEL", raising=False)
    storage.init_db()
    yield
    from balaji.mcp import client

    client.close_all()


class Loopback:
    def __init__(self):
        self.requests = []
        self.residents = []
        self.models = [
            {"name": spec.name, "size": spec.download_bytes, "digest": spec.manifest_sha256}
            for spec in catalog().models[:2]
        ]
        self.snapshot = hardware.Resources(4 * hardware.GIB, 3 * hardware.GIB, 0, 4 * hardware.GIB, 5)
        self.respond = self.default_response

    @staticmethod
    def default_response(handler, _payload):
        handler.frames(
            [
                b'{"message":{"content":"Hello "},"done":false}\n',
                b'{"message":{"content":"from stream"},"done":false}\n',
                b'{"done":true,"eval_count":3,"eval_duration":1000000000}\n',
            ]
        )


@pytest.fixture
def loopback(monkeypatch):
    peer = Loopback()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_args):
            pass

        def json(self, body, status=200):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(data)

        def start_stream(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.send_header("Connection", "close")
            self.end_headers()

        def frames(self, frames):
            self.start_stream()
            for frame in frames:
                self.wfile.write(frame)
                self.wfile.flush()

        def do_GET(self):
            if self.path == "/api/tags":
                self.json({"models": peer.models})
            elif self.path == "/api/ps":
                self.json({"models": peer.residents})
            else:
                self.json({"error": "not found"}, 404)

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            peer.requests.append((self.path, payload))
            try:
                if self.path == "/api/chat":
                    peer.respond(self, payload)
                elif self.path == "/api/embed":
                    self.json({"embeddings": [[0.1, 0.2]]})
                else:
                    self.json({"error": "not found"}, 404)
            except (BrokenPipeError, ConnectionResetError):
                pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    monkeypatch.setattr(config, "OLLAMA_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(hardware, "resources", lambda: peer.snapshot)
    monkeypatch.setattr(inference, "_provider", OllamaProvider(Timeouts(connect=1, first=2, idle=2, total=5)))
    try:
        yield peer
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
