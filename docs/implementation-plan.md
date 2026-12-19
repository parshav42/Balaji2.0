# Implementation plan

Work in vertical slices with regression tests, actual integration checks where possible, updated architecture decisions and PROGRESS.md at each boundary.

| Phase | Deliverable | Completion gate |
| --- | --- | --- |
| 1 | Package, console entry point, persisted guided setup, model registry, hardware report, local runtime provisioning and diagnostics | Wheel installs in a clean environment, first-run/restart tests, offline startup, original API and voice regression suite. |
| 2 | Provider interface, adaptive inference, bounded context, streaming/cancellation, lifecycle, intent router and synthetic benchmark | Implemented and verified with isolated loopback tests and packaged CLI. Live first-token, runner RSS and cancellation measurements are pending suitable available RAM and an installed model. |
| 3 | SDK-based MCP client/server registration, discovery and schemas, central scoped permission engine, audit and network policy | Real stdio MCP exchange and permission/prompt-injection regression tests. |
| 4 | Scoped filesystem, system and platform desktop operations | Search/open approved files; blocked traversal and unauthorized mutations. |
| 5 | Memory layers, approved indexing and incremental RAG, local embeddings and vector store, privacy/export/deletion | Restart and provenance tests, changed/deleted documents leave no stale retrievable chunks. |
| 6 | Speech provisioning, VAD, continuous wake word, local STT/TTS, interruption, multilingual support, reproducible wake-word training | Physical microphone/speaker and wake-word evaluation, simulated audio pipeline tests. |
| 7 | Browser, email, messaging and productivity MCP servers | Real authorized integrations, secure credential storage, confirmation-bound external actions. |
| 8 | Background scheduling/service, OS adapters | Service lifecycle and Linux integration tests; platform capability reports for other OSes. |
| 9 | Security and performance hardening | Adversarial tests, meaningful resource measurements and failure recovery checks. |
| 10 | Documentation, reproducible artifacts and release readiness | License inventory, CI build and clean wheel install, end-to-end acceptance scenarios. |

Later phases depend on the permission and networking boundary established in Phase 3 before adding external or high-impact actions. Each phase retains working existing entry points or explicitly documents migration.
