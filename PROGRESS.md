# Balaji AI implementation progress

Last updated 2026-12-20. Working branch: balaji.

| Phase | Status |
| --- | --- |
| Repository audit, baseline and plan | Complete |
| 1 — packaging, CLI, hardware-aware setup | Complete (Linux package and guided setup slice) |
| 2 — local inference and resource management | Implemented; deterministic verification passed; live model metrics pending |
| 3 — MCP and central permissions | Implemented with native SDK, protocol, permission, execution and dashboard verification |
| 4 — filesystem, desktop and system tools | Pending |
| 5 — persistent memory, local embeddings and RAG | Pending (legacy SQLite and document retrieval available) |
| 6 — local voice and custom wake word | Pending (legacy push-to-talk and browser voice available) |
| 7 — web, email, messaging and productivity integrations | Pending |
| 8 — background service and platform adapters | Pending |
| 9 — security, optimization and comprehensive testing | Pending |
| 10 — documentation and release | Pending |

## Phase 1

Completed repository audit, architecture decision, installable package, CLI, private settings, model catalog, hardware-aware diagnostics, approval-gated nonprivileged Ollama installation, resumable downloads, loopback transport, local model verification and foreground runtime lifecycle. Retained the main branch's functional assistant modules and existing tests while preserving the selected branch's React source and chat contract.

First-run setup can finish with explicitly deferred inference. Setup does not provision speech models, approve indexing directories or configure MCP servers yet. Their implementation phases are listed above. Existing externally managed Ollama service configuration and model performance are user/environment dependent.

See the [audit](docs/repository-audit.md), [implementation plan](docs/implementation-plan.md) and [ADR](docs/decisions/0001-package-and-runtime.md).


## Phase 1 verification

- Original main-branch baseline: 45 passing tests.
- Combined implementation: 74 passing tests, including offline setup/restart, approved and interrupted provisioning paths, hardware recommendation, local network restrictions, checksum recovery, archive traversal rejection, managed-runtime cleanup and original chat/voice/RAG regressions.
- Targeted Ruff and mypy checks pass for new Phase 1 modules. React/Vite production build passes.
- Wheel and source distribution build successfully, both pass Twine metadata validation. The wheel installed into a new virtual environment outside the checkout, and pip check passed.
- Clean installed CLI completed a first-run wizard with network requests declined and inference unavailable, then restarted offline with persisted settings and exercised local commands. A second installed-wheel smoke test verified approved synthetic memory persisted across restart, the dashboard and static assets loaded, and an uploaded synthetic document was retrieved through local keyword RAG. Actual existing Ollama model discovery also succeeded.
- Measured on the 3.61 GiB Linux host: version command 0.14 s elapsed, peak RSS 35,308 KiB; offline status command 0.16 s elapsed, peak RSS 37,276 KiB. Installed offline terminal chat reached its prompt in 0.14 s with 36.89 MiB idle RSS. No model inference, speech or wake-word performance measurements were made. The host had approximately 0.90 GiB available RAM at setup smoke test time.

Official Linux runtime/model downloads were exercised with controlled test inputs. A full multi-gigabyte upstream runtime installation and live inference/speech health tests were not run because there was no approval to download weights or install runtimes and the machine was low on memory. No database contents were read from the user's existing data during verification. No package was published.

## Phase 2 — Local intelligence engine

The requested baseline was located at commit abf82eb on branch balaji. The editable interpreter imported src/balaji from this worktree. The 74-test baseline and React build were reproduced before edits. Existing settings and SQLite schemas are preserved.

- The provider protocol, Ollama transport and inference turn service share local model discovery, streaming/non-streaming execution, structured tools, typed errors and cancellation. Business logic uses provider-neutral entry points.
- Resource admission refreshes available physical RAM and resident models, estimates memory/context/response budgets, chooses conservative profiles, rejects competing heavy work and shares an advisory lock between Balaji processes using the same data directory.
- An authorized smaller catalog model may be selected once before output or tool action. Model digests, explicit authorization and the original preference are preserved.
- Terminal generation streams with its existing approval callback. Ctrl+C closes the connection and returns to the prompt. Both browser paths propagate disconnects. The agent persists completed turns and pending approvals atomically.
- The deterministic read router covers time, tasks, memories, system resources and keyword document search. Local operations remain available in limited mode.
- The benchmark reports synthetic generation, loading, token rates, Balaji RSS, observable runner RSS and optional client cancellation/recovery. It refuses unsafe loads.

See [inference engine](docs/inference-engine.md), [resource management](docs/resource-management.md) and [benchmark results](docs/benchmark-results.md).

### Phase 2 verification

- Phase 1 baseline: 74 passing tests. Final suite: **114 passed, 1 skipped** (the intentionally opt-in live model test). Existing regression assertions were retained, with provider-specific mocks moved to the new inference entry point or a loopback server. No default test downloads weights.
- Real loopback HTTP tests cover partial frames, malformed/truncated replies, first-event/idle/total deadlines, cancellation before and during a stream, cancellation during incomplete tool calls, one authorized fallback, pre-output failures, no replay after output/action, resource contention, stream limits and local-only guards. A separate terminal process received SIGINT during a blocked loopback stream, returned to its prompt and successfully answered the next question.
- Configured Ruff and mypy checks pass, as do whole-source undefined-name/syntax checks and the React production build. Package wheel/sdist build and Twine metadata validation pass.
- An isolated wheel installation outside the source tree passed pip check and guided setup with public downloads declined. Restart recovered synthetic approved tasks and memories through deterministic commands, reported unavailable Ollama for a general question and remained interactive. Reinstalled the final wheel into that clean environment and verified site-packages imports, dashboard assets, synthetic document upload, cited offline SSE, unchanged React JSON reply and typed offline error. The installed offline chat prompt arrived in 0.15 seconds with 37.04 MiB Balaji idle RSS.
- Actual local benchmark preflight on the 3.61 GiB Linux host refused qwen3:1.7b with 0.73 GiB available RAM, 35,704,832-byte initial Balaji RSS and 36,966,400-byte sampled peak RSS. No runner loaded. The explicit live integration test also skipped safely at 0.74 GiB available RAM. Live first-token latency, runner RSS, throughput and live runner cancellation remain unverified.

Main changes: inference_types.py, inference.py, ollama_client.py, ollama_transport.py, context_budget.py, resource_manager.py, hardware.py, model_registry.py, intents.py and benchmark.py. Existing agent, CLI, storage, retrieval, terminal, voice and browser modules were integrated with the new service; the original React JSON reply contract and local data schema remain intact. New resource/context and loopback/SIGINT tests are in tests/unit and tests/integration.

Phase 3 is implemented. Full live model validation requires sufficient available physical RAM and a compatible installed model. See the opt-in commands and measured results in [benchmark results](docs/benchmark-results.md).


## Phase 3 — Tools, MCP, authorization and execution

- Shared native/MCP registry and SDK, deterministic routing, scoped grants, approval identity binding, atomic claims, persistent execution events, audit retention and observable verification.
- Real local stdio and controlled Streamable HTTPS integration, safe public stdio exports, resource/prompt discovery and authorization, network policy and bounded cancellation.
- CLI management and both React and packaged browser dashboards. Existing chat, voice, task, memory and document features remain available.
- See the [Phase 3 implementation report](docs/phase3-report.md), [tool guide](docs/phase3-tools.md) and [benchmarks](docs/benchmark-results.md) for verification and remaining limitations.


## Master implementation

The sequential Phase 4–10 work is recorded in [IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md). See [native desktop guide](docs/desktop-assistant.md), [speech and wake training](docs/speech.md), [master report](docs/MASTER_IMPLEMENTATION_REPORT.md) and measured [benchmark results](docs/benchmark-results.md). Actual compositor/wake/physical-device and external account integrations remain acceptance blockers.
