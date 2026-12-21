from fastapi.testclient import TestClient

from balaji import cli, config, inference, runtime, server
from balaji.inference_types import ServiceUnavailable


def test_status_and_saved_model(monkeypatch, capsys):
    def unavailable():
        raise runtime.RuntimeErrorLocal("Offline")

    monkeypatch.setattr(runtime, "installed_models", unavailable)

    def inference_unavailable():
        raise ServiceUnavailable("Offline")

    monkeypatch.setattr(inference, "installed_models", inference_unavailable)
    assert cli.main(["models", "select", "qwen3:1.7b"]) == 0
    assert config.load_settings().model == "qwen3:1.7b"
    assert cli.main(["status"]) == 0
    assert '"ollama_running": false' in capsys.readouterr().out
    assert cli.main(["offline", "--restricted"]) == 0
    assert config.load_settings().network_mode == "restricted"


def test_legacy_react_chat_and_packaged_dashboard(monkeypatch):
    monkeypatch.setattr(inference, "chat", lambda messages, **_kwargs: {"content": "Local response"})
    with TestClient(server.app) as client:
        reply = client.post("/api/chat", json={"messages": [{"role": "user", "content": "Hi"}]})
        assert reply.json() == {"reply": "Local response"}
        assert client.get("/").status_code == 200
        assert client.get("/dashboard.js").status_code == 200
        assert client.post("/api/chat", json={"messages": [{"role": "assistant", "content": "Hi"}]}).status_code == 422
