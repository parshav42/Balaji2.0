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

# Phase 3 synthetic and local-protocol measurements

Measured 2026-12-20 on the same Linux x86-64 host, physical RAM 3.61 GiB, Python 3.12. The baseline used a temporary archive of the Phase 2 `046e640` commit with the same Python interpreter, isolated application home, the same CLI startup harness, and a deliberately unavailable loopback Ollama endpoint. Phase 3 ran with 1,380.56 MiB available physical RAM. Host load and disk cache vary between runs. All numbers below are observed wall-clock measurements from synthetic local commands, SQLite operations and an actual local stdio MCP exchange. They do not measure live-model throughput.

| Metric | Phase 2 | Phase 3 |
| --- | ---: | ---: |
| CLI `--help` startup (median of three) | 161.391 ms | 181.629 ms |
| Terminal startup to offline prompt (one observation) | 159.55 ms | 217.63 ms |
| Terminal idle RSS | 32.60 MiB | 36.15 MiB |
| Static/native discovery median | <0.001 ms | 0.028 ms |
| Scoped permission check median | Not available | 0.414 ms |
| Deterministic time execution median | 0.009 ms | 42.113 ms |
| First native tool execution | Not sampled | 77.792 ms |
| Warm native process RSS | Not sampled | 39.93 MiB |
| Cold MCP discovery and initialization | Not available | 631.666 ms |
| Warm MCP discovery median | Not available | 14.986 ms |
| Warm MCP echo with exact confirmation and execution logging (median) | Not available | 184.925 ms |
| Native cancellation | Not available | 30.988 ms |
| Local MCP cancellation, including child reaping | Not available | 156.648 ms |
| Connected local MCP process-tree RSS | Not available | 118.32 MiB |
| Disconnect and cleanup | Not available | 95.927 ms |
| Child processes remaining after disconnect / connection after cancellation | Not available | 0 / disconnected |
| Parent RSS after disconnect | Not available | 61.27 MiB |
| Two concurrent native handlers, peak of five RSS samples | Not sampled | 62.15 MiB |

The Phase 2 deterministic timing represents a native time lookup with no durable execution events. The Phase 3 timing includes schema validation, policy checks, resource admission, multiple committed execution transitions, the tool operation, verification and metadata audit writes. The MCP measurements include discovery and schema revalidation, authorization claim and dispatch binding, protocol work and cleanup. The parent retains imported SDK modules after a connection closes. RSS is a sampled process-tree sum and may count shared memory more than once. The two concurrent handlers are cooperative synthetic waits. Cancellation numbers measure client-side completion and child cleanup. Arbitrary independently spawned descendants and real external services have separate resource behavior.

Reproduce using the isolated native and real local MCP examples:

```bash
python examples/phase3_benchmark.py
```

The optional live Phase 2 model benchmark remains separately available. No external paid API, downloaded model or real remote service is needed for the Phase 3 measurements.

# Master implementation measurements (2026-12-20)

Measured on the user's 3.61 GiB Ubuntu-based Linux host with Python 3.12. The benchmark used isolated temporary storage, no microphone audio and an offscreen Qt platform for controlled GUI timing. Reproduce with `python scripts/benchmark_master.py`.

| Metric | Measured |
| --- | ---: |
| Core initial RSS | 36.99 MiB |
| Core warm RSS with native registry | 48.61 MiB |
| Core plus offscreen Qt RSS | 84.05 MiB |
| Warm deterministic time median / p95 | 43.967 / 45.638 ms |
| Synthetic speech subprocess cancellation | 14.377 ms |
| Offscreen orb show + event processing median / p95 | 0.071 / 0.153 ms |
| Offscreen animation timer ticks in one second | 31 |

These offscreen measurements exclude compositor presentation, physical microphone capture and a wake model. Timer ticks are a controlled animation estimate; real display FPS and wake-to-visible latency remain unverified. All sensor/model weights were excluded from the core/Qt RSS sample.

The previously installed, verified `qwen3:0.6b` model was available in the existing local Ollama service. `balaji benchmark --cancel` completed with 1,533,894,656 bytes available physical RAM at admission. No model was downloaded.

| Live local inference metric | Measured |
| --- | ---: |
| Time to first token | 1.623 s |
| Total generation | 1.759 s |
| Model load | 1.550 s |
| Ollama-reported evaluation throughput | 51.95 tokens/s |
| Client cancellation acknowledgment | 1.578 ms |
| Recovery generation | 1.567 s |
| Balaji initial / peak RSS | 38,989,824 / 40,435,712 bytes |
| Separate runner RSS | Unavailable from process sampler |

The provider was local and admission remained resource-aware. Client cancellation and recovery were observed; server-side computation termination was unverified. This is an actual installed-model synthetic prompt, distinct from the offscreen and protocol fixtures. The Phase 2 historical admission failure and the Phase 3 MCP measurements above remain valid for their recorded conditions.

A subsequent explicit live integration test skipped at the resource gate when available RAM fell to 1.17 GiB with a 384 MiB OS reserve. The earlier successful measurement above was taken under the recorded higher-memory conditions. Physical wake latency, idle voice-listener memory, actual display FPS and aggregate model/runner memory remain unmeasured.
