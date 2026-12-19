import pytest

from balaji import config, storage


@pytest.fixture(autouse=True)
def local_db(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "app")
    monkeypatch.setattr(config, "SETTINGS_PATH", config.DATA_DIR / "settings.json")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "balaji-test.sqlite3")
    monkeypatch.setattr(config, "EMBED_MODEL", "")
    monkeypatch.delenv("BALAJI_MODEL", raising=False)
    storage.init_db()
