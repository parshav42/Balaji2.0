# Balaji 2.0 master implementation report

Date 2026-12-20 · branch `balaji`.

## 1. Executive summary

The existing Phase 1–3 assistant was extended with scoped Linux files/system tools, AT-SPI adapters, structured memory and incremental document indexing, local voice state handling and custom wake training, dedicated browser and Office/PDF generation, declarative workflows, a minimal native Qt orb, private IPC, global shortcut backends, reminders and persistent scheduled workflows, and owner-authenticated dashboard APIs. The existing local agent, inference provider, SQLite store, tool registry, approval binding and audit engine remain shared components. The primary desktop surface is the 54 logical pixel orb. The software is suitable for further controlled Linux acceptance, with physical wake, compositor behavior, audio and real external-service integrations still requiring validated prerequisites.

## 2. Architecture

```mermaid
flowchart TD
  Wake[Local trained wake-word classifier] --> Voice[Voice state machine / bounded VAD and local STT]
  Orb[Native Qt orb and compact approvals] --> Voice
  Tray[Tray / shortcuts / private UID socket] --> Orb
  Voice --> Core[Shared local agent and deterministic intents]
  CLI[Terminal / CLI] --> Core
  React[Authenticated loopback React and packaged dashboard] --> Core
  Jobs[Persistent scheduler and declarative workflow runner] --> Core
  Core --> Inference[Phase 2 resource-aware Ollama inference]
  Core --> Router[Capability router and standardized registry]
  Router --> Permission[Scoped permissions and one-use approval]
  Permission --> Execution[Bounded execution lifecycle and cancellation]
  Execution --> Native[Linux filesystem / system / AT-SPI]
  Execution --> Browser[Dedicated browser and native document tools]
  Execution --> MCP[Authorized stdio / HTTPS MCP peers]
  Execution --> Memory[Structured memory / indexed RAG]
  Native --> Verify[Observable verification]
  Browser --> Verify
  MCP --> Verify
  Memory --> DB[(SQLite)]
  Jobs --> DB
  Permission --> DB
  Verify --> Audit[Redacted execution history]
  Audit --> DB
  Core --> Output[Streaming text and local Piper speech]
  Output --> Orb
```

## 3. Phase-by-phase assessment

| Phase | Implementation | Acceptance evidence / remaining limitation |
| --- | --- | --- |
| 1 | Existing installation, setup, hardware, SQLite and diagnostics retained; extended setup and commands | Offline baseline and packaging |
| 2 | Existing local inference, cancellation, context/resource selection retained | Real installed qwen3:0.6b generation and recovery measured |
| 3 | Shared SDK, registry, MCP and permission lifecycle retained and extended | Existing Phase 3 protocol/security tests |
| 4 | Scoped filesystem, system, XDG launch, AT-SPI, clipboard and volume tools | Descriptor-based traversal tests passed; physical desktop interactions unverified |
| 5 | Memory CRUD/expiry/dedup/export, opt-in recall/episodes, bounded incremental index and multiple formats | Fixture indexing/change/deletion and memory tests passed; live embedding accuracy unverified |
| 6 | Local VAD/session, configurable speech, interruption, ONNX and NumPy wake model paths, training/evaluation | Synthetic PCM and training fixtures; real wake model and audio hardware acceptance pending |
| 7 | Dedicated Playwright session, tightly scoped network, browser operations, native document outputs, workflows, existing MCP productivity boundary | Real local Chromium controlled fixture and XLSX output; actual external accounts and job research pending configured authorization |
| 8 | Native minimal Qt orb, tray, X11 / Wayland portal shortcut candidates, private IPC, startup, scheduling | Offscreen Qt, socket, persistence, recurrence and missed-task tests; actual physical compositor focus/placement/shortcuts unverified |
| 9 | Local token authentication, path/origin protection, cooperative cancellation, bounded resource usage | Security fixtures and measured application/offscreen/model benchmark |
| 10 | Wheel/setup/CLI/documentation and clean installation verification | See test table and release readiness below |

## 4. Completed features

The new capability modules register within the existing tool SDK. User approvals remain bound to exact arguments and tool definitions. Native launch, file tasks, documents and a reminder can be requested without a local language model. Browser and optional remote productivity actions remain authorization-gated. Voice, desktop and API all call the same agent. The dashboard remains secondary and requires the local owner token by default.

## 5. Files created

New master implementation modules (relative to the verified Phase 3 working tree):

- `src/balaji/capabilities/` — `__init__.py`, `scopedfs.py`, `linux.py`, `atspi_bridge.py`, `formats.py`, `memory.py`, `browser.py`, `documents.py`.
- `src/balaji/voice_session.py`, `wake_model.py`, `workflows.py`, `scheduler.py`, `desktop.py`, `desktop_commands.py`, `desktop_ipc.py`, `shortcuts.py`, `api_auth.py`.
- `scripts/train_wakeword.py`, `scripts/evaluate_wakeword.py`, `scripts/benchmark_master.py`.
- `tests/integration/test_linux_capabilities.py`, `test_memory_index.py`, `test_voice_session.py`, `test_productivity.py`, `test_desktop_schedule.py`; `tests/security/test_api_auth.py`, `tests/unit/test_wake_model.py`.
- `docs/desktop-assistant.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/MASTER_IMPLEMENTATION_REPORT.md`.

The existing uncommitted Phase 3 additions remain included, as documented in [Phase 3 report](phase3-report.md).

## 6. Files modified

Core `agent.py`, `cli.py`, `config.py`, `intents.py`, `rag.py`, `server.py`, `setup.py`, `storage.py`, `voice.py`, MCP `dispatcher.py` and `admin.py`, both browser dashboards, `frontend/src/App.jsx`, the regression test fixture, `pyproject.toml`, `MANIFEST.in`, README, security, progress, architecture/speech/benchmark/implementation plan and related documentation. The API fixture explicitly uses the development auth setting so existing legacy API regressions remain meaningful; separate tests exercise default authenticated behavior.

## 7. Database migrations

Additive SQLite tables `indexed_files` (path, approved root, digest, document ID), `episodes` (summary/session/expiry), `workflows`, `workflow_runs`, `scheduled_jobs`, and `scheduled_runs` maintain provenance, user-defined workflow identity and persistent scheduling. Existing notes gain nullable normalized content, update time and expiry fields. Existing tasks, messages, documents, chunks, permission and audit records remain. Indexed document replacement and scheduled occurrence claims use transactions. Revoking an index removes its derived document records without deleting source files.

## 8. Dependencies

Core dependencies remain the existing Phase 3 packages. Optional groups `desktop` (PySide6-Essentials, python-xlib, dbus-next), `voice` (Piper), `wake` (NumPy and Python 3.11 compatible openWakeWord), `browser` (Playwright) and `documents` (python-docx, openpyxl, ReportLab) are imported on demand. `full` aggregates these. The OpenWakeWord Linux dependency `tflite-runtime` was unavailable on the host Python 3.12, so the NumPy backend provides independent local custom wake training/inference. The repository contained an existing Piper integration but no working Kokoro integration; Piper remains the lightweight existing default. Distro-provided GI/AT-SPI and local whisper.cpp/FFmpeg/audio tools are optional system capabilities. No system packages or model weights were automatically installed.

## 9. Tests and build

Initial working-tree baseline: 143 passed, one skipped. Phase 4: 145 passed; Phase 5: 148; Phase 6: 151; Phase 7: 155; Phase 8: 159; Phase 9 authenticated API: 160 (one opt-in live test skipped in each default run). The final default regression, including the synthetic wake training test and hardening, was **161 passed, one skipped** in 34.07 seconds.

| Verification | Result |
| --- | --- |
| Whole repository Ruff | Passed |
| CI-configured mypy (`--follow-imports=silent --ignore-missing-imports`) | Passed, 57 source modules |
| React production build | Passed |
| Actual local Chromium browser capability fixture | Passed |
| Actual Chromium authenticated dashboard smoke test | Six checks passed, covering React native tools, controls, approvals, audit/history and MCP, offline chat and packaged dashboard |
| Offscreen desktop process | Passed startup, 0600 socket, muted activation, stop and clean shutdown |
| Wheel/sdist build and Twine metadata checks | Passed |
| Isolated core wheel installation and pip check | Passed |
| Fresh wheel offline smoke test | File creation/index/retrieval, tasks, stdio MCP, scheduling, audit and authenticated local API passed |
| Live local inference | Earlier `qwen3:0.6b` CLI benchmark passed with client cancellation and recovery; later opt-in integration test skipped safely at 1.17 GiB available RAM |

## 10. Security validation

Descriptor-relative filesystem confinement rejects traversal, symlinks, hard-linked regular files, protected roots and overwrite attempts. Sensitive file names and credential-like indexed content are excluded. Browser traffic is constrained to explicitly configured origins with bounded streamed responses and no redirects. Untrusted document/browser/MCP content cannot grant permissions. Existing atomic approval/replay, cancellation, schema and audit protections remain. A private owner-only local token authenticates the dashboard/API, with separate exact caller-bound approvals and same-origin writes. Desktop IPC uses socket permissions and the Linux peer UID. Native sync cancellation remains cooperative, and completed effects are never falsely rolled back. Approved subprocesses and browser processes operate with their actual OS privileges; this is application-level policy rather than verified OS sandboxing.

## 11. Measurements

See [benchmark-results.md](benchmark-results.md) for observed native, MCP, offscreen Qt and real installed Ollama metrics. Warm native median/p95 43.967/45.638 ms, core warm RSS 48.61 MiB, core plus offscreen Qt RSS 84.05 MiB, synthetic playback process cancellation 14.377 ms. Real qwen3:0.6b first token 1.623 s, generation 1.759 s, evaluation 51.95 tokens/s and recovered after client cancellation. Runner RSS was unavailable to the process sampler. Offscreen activation and animation timing are synthetic UI metrics; actual acoustic wake-to-visible latency is unverified.

## 12. Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev,desktop,voice,wake,browser,documents]'
python -m build
python -m twine check dist/*
balaji setup --desktop
```

For browser binaries follow [Playwright installation](https://playwright.dev/python/docs/library), or configure a compatible installed Chromium binary. Core-only installation is `pip install .`. The current distribution name remains `balaji-ai` at version 0.1.0; public package publication is not verified and no release has been published.

## 13. Startup

`balaji`, `balaji start`, `balaji activate`, `balaji chat`, `balaji dashboard`, `balaji stop-task`, `balaji stop`. See [desktop instructions](desktop-assistant.md). Autostart is an explicit operator choice. Headless CLI remains available without optional GUI dependencies.

## 14. Voice activation

Configure local Whisper/Piper paths and a trained `.npz` or `.onnx` wake classifier; see [speech setup and training](speech.md). `balaji voice-config --wake-model /path/hey_balaji.npz --wake on` enables the configured listener and `balaji voice --hands-free` uses it. `balaji voice` is the push-to-talk fallback. Physical wake/recognition and output accuracy require real recordings, weights and operator device validation.

## 15. Desktop orb

`pip install '.[desktop]'`, `balaji start`, `balaji activate`. The orb hides when idle, uses state-specific accessible colors/motion and nonactivation window flags, exposes temporary exact approvals and compact result controls, and respects compositor constraints. Default intended bottom-center position is configurable and uses logical geometry. Wayland global shortcuts are portal-dependent, and physical focus retention has not been measured. Explicitly enabled tray/wake/IPC fallback remains.

## 16. Working commands

```bash
balaji scope add /path/to/approved-workspace
balaji tools run linux__system_info
balaji tools run files__find_files --args '{"query":"resume"}'
balaji index add /path/to/approved-workspace
balaji index sync
balaji memory-config --recall on
balaji tools run documents__generate --args '{"path":"/path/to/approved-workspace/tasks.xlsx","tasks":true}'
balaji schedule list
balaji tools list
balaji audit list
```

Use exact existing local paths and approved sources. CLI mutations and external actions request confirmation. The [desktop guide](desktop-assistant.md) includes workflow, browser, reminder and startup examples.

## 17. Known limitations

- The Linux host and user compositor decide window positioning, activation, shortcut and clipboard behavior. Qt's offscreen tests prove geometry/flags and state, not physical focus retention, screenshots or fullscreen/multi-monitor integration.
- External services have no preconfigured accounts. The browser deliberately restricts redirects, WebSockets, service workers and origin use; complex websites with SSO or multiple origins may require further reviewed compatibility work. Search needs an explicitly configured search endpoint. Email/calendar/messaging require an operator-approved MCP/API peer and actual provider credentials.
- Real wake accuracy has not been evaluated without a phrase dataset/model and physical recordings. An English Whisper model was found; Hindi and Marathi require compatible multilingual weights. A Piper voice model needs operator installation.
- SQLite is owner-only plaintext. Tool scopes enforce application-level behavior; processes have OS user privileges. Sync extension handlers that ignore cancellation remain cooperative. OS-level isolation and stronger multi-user separation are remaining security work.
- PDF summaries may use extractive fallback when local generation is unavailable. Complex PDF layouts/table semantics and scanned document OCR are limited. Index synchronization is explicit and bounded by source and chunk limits.
- Scheduled actions needing new confirmation stop at the permission boundary; external effects interrupted after dispatch remain uncertain. Actual notifications, optional systemd enablement and autostart behavior require target-session verification.

## 18. Unverified hardware-specific functionality

Real microphone/speaker, custom wake-word false accepts/misses and far-field robustness, barge-in on actual headset, focus retention on active VS Code under actual Wayland/X11, display dragging/positioning/fullscreen/multimonitor/DPI, global shortcuts, tray integration and desktop control of real applications. Offscreen/synthetic and local protocol tests are separately labeled in the reports. Actual local Ollama inference was verified.

## 19. Remaining blockers

Physical acceptance requires the intended user's microphone/speaker, selected installed local Piper and multilingual Whisper weights, trained wake model plus held-out recordings, and user-approved compositor testing. Real productivity acceptance requires an explicitly configured authorized peer, credentials and destination/recipient; no real email, application, purchase or external communication was authorized in the test session. Avoid labeling this implementation production-ready until these acceptance checks pass.

## 20. Release readiness

The installation and controlled functional foundation is implemented. The outstanding physical and external-service acceptance gates above remain before claiming complete production readiness. The working branch is local. The [persistent checkpoint](IMPLEMENTATION_STATUS.md) records test and implementation state for further verification.
