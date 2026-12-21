from fastapi.testclient import TestClient

from balaji import api_auth, config, server, storage


def test_authenticated_local_api(monkeypatch):
    monkeypatch.setattr(config, "API_AUTH_REQUIRED", True)
    with TestClient(server.app, base_url="http://localhost") as client:
        assert client.get("/api/tasks").status_code == 401
        assert (
            client.post(
                "/api/tools/builtin__create_task/invoke", json={"arguments": {"description": "Unexpected"}}
            ).status_code
            == 401
        )
        assert not storage.tasks()
        token = api_auth.token()
        assert api_auth.path().stat().st_mode & 0o777 == 0o600
        assert client.post("/api/auth", json={"token": "incorrect"}).status_code == 403
        assert (
            client.post("/api/auth", json={"token": token}, headers={"Origin": "https://evil.invalid"}).status_code
            == 403
        )
        assert (
            client.post("/api/auth", json={"token": token}, headers={"Origin": "http://localhost"}).status_code == 200
        )
        assert client.get("/api/tasks").status_code == 200
        assert (
            client.post(
                "/api/tools/builtin__get_current_time/invoke", json={}, headers={"Origin": "https://evil.invalid"}
            ).status_code
            == 403
        )
    with TestClient(server.app) as client:
        assert client.get("/api/tasks", headers={"Authorization": "Bearer " + token}).status_code == 200
