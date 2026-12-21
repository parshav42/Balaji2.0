"""Explicit opt-in: never download models, modify the user's database or use cloud inference."""

import os

import pytest

from balaji import benchmark, config

LIVE = os.environ.get("BALAJI_LIVE_TEST") == "1"
MODEL = os.environ.get("BALAJI_LIVE_MODEL", "qwen3:0.6b")
ORIGIN = os.environ.get("BALAJI_OLLAMA_URL", "http://127.0.0.1:11434")


@pytest.mark.skipif(not LIVE, reason="set BALAJI_LIVE_TEST=1 to run installed-model inference")
def test_live_inference_and_cancellation(monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_URL", ORIGIN)
    monkeypatch.setattr(config, "MODEL", config.validate_model_name(MODEL))
    result = benchmark.run(measure_cancellation=True)
    if result.get("code") in {"insufficient_resources", "service_unavailable", "model_unavailable"}:
        pytest.skip(result["detail"])
    assert result["status"] == "completed", result
    assert result["generation"]["time_to_first_token_seconds"] is not None
    assert result["cancellation"]["status"] == "client cancelled", result
    assert result["recovery_generation"]["time_to_first_token_seconds"] is not None
    import json

    print(json.dumps(result, indent=2))
