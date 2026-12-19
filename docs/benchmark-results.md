# Phase 2 benchmark results

Measured on Linux x86-64, Python 3.12, 2026-12-19. Phase 1's host has 3.61 GiB physical RAM and an available local Ollama installation. No model weights were downloaded.

## Actual local admission measurement

Command executed with an isolated temporary BALAJI_HOME and the already installed model:

```bash
BALAJI_MODEL=qwen3:1.7b balaji benchmark --cancel
```

| Metric | Observed |
| --- | --- |
| Detected profile | 4 GB |
| Available physical RAM | 784,691,200 bytes (0.73 GiB) |
| Used swap | 3,918,921,728 bytes |
| Balaji initial RSS | 35,704,832 bytes |
| Balaji sampled peak RSS | 36,966,400 bytes |
| Clean installed offline chat startup | 0.15 seconds to prompt |
| Clean installed offline chat idle RSS | 37.04 MiB |
| Local admission | Refused, insufficient resources |
| Ollama runner peak RSS | Unavailable, no runner loaded |
| Live first-token latency / tokens per second | Unverified |
| Live model loading / total generation time | Unverified |
| Live cancellation latency / runner stop | Unverified |

The installed 1.7B model did not safely fit; the other installed 4B chat model was larger. No suitable smaller installed chat model was discovered. The request was stopped before generation. The separately invoked opt-in live integration test also skipped at 0.74 GiB available RAM with the same admission error. The admission-check RSS and separately measured clean installed offline startup/idle RSS describe the Balaji application process. Live Ollama runner memory and peak inference usage remain unmeasured. Swap was excluded from admission.

## Run the live benchmark

When a compatible local model is already installed and fits available memory:

```bash
balaji models list
balaji benchmark
balaji benchmark --cancel
```

These commands send only synthetic prompts to the configured local model. The JSON report includes elapsed wall time to first visible token, total wall generation time, Ollama-reported load/evaluation durations and token counts where supplied, sampled Balaji RSS, aggregate sampled RSS of identifiable Ollama runner processes, and optional client cancellation latency and recovery generation. The runner sample can include other local applications' runners. Short-lived peaks between samples may be missed.

The optional live integration test can also be run explicitly:

```bash
BALAJI_LIVE_TEST=1 BALAJI_LIVE_MODEL=qwen3:1.7b python -m pytest -q -s tests/integration/test_live_inference.py
```

Choose an already installed model that fits the actual hardware. The live test skips when the provider is missing, the model is absent or resource admission refuses the load. It finishes a synthetic answer, cancels a separate synthetic long request after output begins, then checks the next request completes. Client cancellation latency measures transport/worker cleanup; server computation stopping is not asserted.

## Controlled verification

Loopback tests use deterministic synthetic NDJSON streams. They cover cancellation before and during streaming, first-event and idle deadlines, total deadlines, malformed/truncated streams, concurrent rejection, fallback and a separate subprocess receiving SIGINT during a real blocked loopback HTTP request. The cancellation tests check client resources are released within one second and subsequent requests succeed. These are transport/control-flow tests, not model performance benchmarks. Default pytest execution requires no model or network downloads.
