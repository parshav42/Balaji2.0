from fastapi.testclient import TestClient

from balaji import cli, config, ollama_client, runtime, server


def test_status_and_saved_model(monkeypatch, capsys):
    def unavailable():
        raise runtime.RuntimeErrorLocal("Offline")
    monkeypatch.setattr(runtime, "installed_models", unavailable)
    assert cli.main(["models", "select", "qwen3:1.7b"]) == 0
    assert config.load_settings().model == "qwen3:1.7b"
    assert cli.main(["status"]) == 0
    assert '"ollama_running": false' in capsys.readouterr().out
    assert cli.main(["offline", "--restricted"]) == 0
    assert config.load_settings().network_mode == "restricted"


def test_legacy_react_chat_and_packaged_dashboard(monkeypatch):
    monkeypatch.setattr(ollama_client, "chat", lambda messages: {"content": "Local response"})
    with TestClient(server.app) as client:
        reply = client.post("/api/chat", json={"messages": [{"role": "user", "content": "Hi"}]})
        assert reply.json() == {"reply": "Local response"}
        assert client.get("/").status_code == 200
        assert client.get("/dashboard.js").status_code == 200
        assert client.post("/api/chat", json={"messages": [{"role": "assistant", "content": "Hi"}]}).status_code == 422
