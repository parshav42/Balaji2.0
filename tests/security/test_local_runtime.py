from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib import error, request

import pytest

from balaji import config, local_http, runtime


@pytest.mark.parametrize(
    "url",
    [
        "https://localhost:11434",
        "http://192.0.2.1:11434",
        "http://localhost@evil.example",
        "http://user@localhost",
        "http://localhost:11434/sneaky",
        "http://localhost?x=1",
    ],
)
def test_invalid_ollama_origin(monkeypatch, url):
    monkeypatch.setattr(config, "OLLAMA_URL", url)
    with pytest.raises(ValueError):
        config.validate_ollama_url()


def test_local_http_ignores_proxy_and_refuses_redirect(monkeypatch):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/redirect":
                self.send_response(302)
                self.send_header("Location", "http://192.0.2.1/")
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"local")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        monkeypatch.setenv("http_proxy", "http://192.0.2.1:1234")
        monkeypatch.setenv("no_proxy", "")
        origin = f"http://127.0.0.1:{server.server_port}"
        with local_http.open_local(request.Request(origin), timeout=2) as response:
            assert response.read() == b"local"
        with pytest.raises(error.HTTPError, match="redirect refused"):
            local_http.open_local(request.Request(origin + "/redirect"), timeout=2)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_model_validation(monkeypatch):
    for name in ("qwen3:cloud", "qwen3:some-cloud", "https://example.org", "../model"):
        with pytest.raises(ValueError):
            config.validate_model_name(name)
    assert config.validate_model_name("qwen3:0.6b") == "qwen3:0.6b"


def test_runtime_only_accepts_verified_local_model(monkeypatch):
    from balaji.model_registry import catalog

    spec = catalog().models[0]
    monkeypatch.setattr(
        runtime, "installed_models", lambda: [runtime.InstalledModel(spec.name, spec.download_bytes, "wrong")]
    )
    with pytest.raises(runtime.RuntimeErrorLocal, match="unexpected manifest"):
        runtime.require_local_model(spec.name)
    monkeypatch.setattr(
        runtime,
        "installed_models",
        lambda: [runtime.InstalledModel(spec.name, spec.download_bytes, spec.manifest_sha256)],
    )
    assert runtime.require_local_model(spec.name).name == spec.name
    with pytest.raises(runtime.RuntimeErrorLocal, match="unavailable"):
        runtime.require_local_model("another-model")
