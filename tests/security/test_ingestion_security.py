from fastapi.testclient import TestClient

from balaji import rag, server, storage
from balaji.capabilities import load
from balaji.mcp import lifecycle, state
from balaji.mcp.sdk import inventory


def test_upload_screening_and_dispatcher():
    with TestClient(server.app) as client:
        rejected = client.post(
            "/api/documents/upload", files={"file": ("qa.txt", b"api key = QA_SYNTHETIC_TOKEN_1234")}
        )
        assert rejected.status_code == 400
        assert not storage.documents()
        ok = client.post("/api/documents/upload", files={"file": ("safe.txt", b"orchard fruit")})
        assert ok.status_code == 200
        assert any(
            row["tool_id"] == "documents__ingest_upload" and row["state"] == "completed" for row in lifecycle.history()
        )
        load()
        tool = inventory.get("documents__ingest_upload")
        state.set_permission(tool, "deny")
        denied = client.post("/api/documents/upload", files={"file": ("another.txt", b"harmless")})
        assert denied.status_code == 403
        assert len(storage.documents()) == 1


def test_direct_ingestion_and_legacy_retrieval_reject_sensitive_content():
    import pytest

    with pytest.raises(ValueError, match="Sensitive"):
        rag.ingest_bytes("unsafe.txt", b"api key = QA_SYNTHETIC_TOKEN_1234")
    storage.add_document("old.txt", [(None, 1, "access token = QA_OLD_TOKEN", None)])
    assert not rag.retrieve("QA_OLD_TOKEN", semantic=False)


def test_quarantine_requires_approval_and_preserves_source(tmp_path):
    from balaji.capabilities.documents import sensitive_index_ids
    from balaji.mcp import dispatcher

    load()
    source = tmp_path / "original.txt"
    source.write_text("api key = synthetic-private-value")
    identifier = storage.add_document("original.txt", [(None, 1, source.read_text(), None)])
    assert sensitive_index_ids() == [identifier]
    caller = state.local_caller("quarantine")
    result = dispatcher.invoke("documents__quarantine_index", {"ids": [identifier]}, caller, approval=lambda *_: False)
    assert not result.ok and sensitive_index_ids() == [identifier]
    approved = dispatcher.invoke("documents__quarantine_index", {"ids": [identifier]}, caller, approval=lambda *_: True)
    assert approved.ok and approved.verification == "verified"
    assert source.exists() and not sensitive_index_ids() and not storage.documents()


def test_oversized_upload_is_rejected_before_indexing():
    with TestClient(server.app) as client:
        reply = client.post("/api/documents/upload", files={"file": ("huge.txt", b"x" * (5 * 1024 * 1024 + 20000))})
        assert reply.status_code == 413
        assert not storage.documents()


def test_configured_terms_and_secret_screening_precede_embeddings(monkeypatch):
    import pytest

    from balaji import config

    settings = config.load_settings()
    settings.sensitive_content_terms = ["PRIVATE_QA_MARKER"]
    config.save_settings(settings)
    monkeypatch.setattr(config, "EMBED_MODEL", "nomic-embed-text")
    monkeypatch.setattr(rag, "embed", lambda *args: pytest.fail("sensitive text reached embedding provider"))
    with pytest.raises(ValueError, match="Sensitive"):
        rag.ingest_bytes("sample.txt", b"Technical note PRIVATE_QA_MARKER")
    assert not storage.documents()


def test_structured_credentials_are_rejected():
    import pytest

    for payload in (
        b'{"api_key": "synthetic-value"}',
        b"Authorization: Bearer synthetic-value",
        b"refresh_token=synthetic-value",
    ):
        with pytest.raises(ValueError, match="Sensitive"):
            rag.ingest_bytes("settings.txt", payload)
    assert not storage.documents()
