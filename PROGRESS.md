# Balaji AI implementation progress

Last updated 2026-12-19. Working branch: balaji.

| Phase | Status |
| --- | --- |
| Repository audit, baseline and plan | Complete |
| 1 — packaging, CLI, hardware-aware setup | Complete (Linux package and guided setup slice) |
| 2 — local inference and resource management | Pending (existing Ollama client and Phase 1 context/residency configuration available) |
| 3 — MCP and central permissions | Pending (legacy allowlist/approval workflow available) |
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

Next implementation milestone is Phase 2 (provider abstraction, cancellation, adaptive context management, fallback and measured model performance).
