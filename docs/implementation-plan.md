# Implementation plan

Work in vertical slices with regression tests, actual integration checks where possible, updated architecture decisions and PROGRESS.md at each boundary.

| Phase | Deliverable | Completion gate |
| --- | --- | --- |
| 1 | Package, console entry point, persisted guided setup, model registry, hardware report, local runtime provisioning and diagnostics | Wheel installs in a clean environment, first-run/restart tests, offline startup, original API and voice regression suite. |
| 2 | Provider interface, adaptive inference, bounded context, streaming/cancellation, lifecycle, intent router and synthetic benchmark | Implemented and verified with isolated loopback tests, packaged CLI and the installed `qwen3:0.6b`. Live first-token and client cancellation/recovery measured; runner RSS and server-side cancellation confirmation remain unavailable. |
| 3 | Native SDK and shared MCP registry, capability routing, centralized scoped authorization, execution lifecycle, verification, cancellation, persistent audits and network policy, CLI and both dashboards | Implemented with real local stdio and controlled TLS HTTP tests, native and MCP authorization, lifecycle/verification and regression coverage. See the [Phase 3 guide](phase3-tools.md) and [report](phase3-report.md). |
| 4 | Scoped filesystem, system and platform desktop operations | Implemented, fixture verification passed; physical compositor/accessibility and clipboard actions unverified. |
| 5 | Memory layers, approved indexing and incremental RAG, privacy/export/deletion | Implemented with incremental replacement/deletion and lightweight keyword or optional vector retrieval. |
| 6 | VAD, wake integration/training, local STT/TTS and interruption | Implemented and fixtures passed; real wake weights and physical-device validation pending. |
| 7 | Dedicated browser, document generation, declarative workflows and authorized MCP productivity | Local browser and document integration verified; authorized real external peers pending. |
| 8 | Native Qt orb, IPC, global shortcut adapters, tray, service and scheduling | Offscreen UI and local IPC/schedule tests passed; physical compositor/wake acceptance pending. |
| 9 | Security and performance hardening | Local API authentication and security fixtures passed; measured core, offscreen Qt and live model results. |
| 10 | Documentation, reproducible artifacts and release readiness | Core wheel/sdist, clean wheel installation, authenticated dashboard smoke tests and documentation verified. Physical device/compositor and external service acceptance remain outstanding. |

Later phases depend on the permission and networking boundary established in Phase 3 before adding external or high-impact actions. Each phase retains working existing entry points or explicitly documents migration.
