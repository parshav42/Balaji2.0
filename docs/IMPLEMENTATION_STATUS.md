# Balaji master implementation status

Working branch `balaji`. Existing working-tree Phase 3 changes preserved. Baseline 2026-12-20: 143 tests passed, one opt-in live inference test skipped. Phase 1–3 implementation and benchmark reports are in `phase3-report.md` and `benchmark-results.md`. Host: Ubuntu-based Linux, 3.61 GiB RAM, Pantheon Wayland. System GI/AT-SPI 2.0 available, optional Qt, browser Python bindings and wake-word dependencies absent at audit. Actual device/compositor behavior requires verification.

| Phase | Status |
| --- | --- |
| 1–3 | Existing implementation verified by full regression baseline |
| 4 | Implemented scoped files and Linux adapters; hardware-specific acceptance pending |
| 5 | Implemented and regression verified |
| 6 | Implemented voice runtime/training; real wake and audio validation pending |
| 7 | Implemented and local browser/document integration verified; real external service configuration pending |
| 8 | Implemented orb/IPC/scheduler; physical compositor and tray/shortcut validation pending |
| 9 | Authentication, security checks and measured synthetic/live benchmarks implemented |
| 10 | Core wheel, authenticated dashboard, setup and documentation verified; physical and external acceptance gates remain open |

Compatibility risks: preserve SQLite migrations, tool fingerprint grants, existing chat and voice APIs, offline behavior and optional dependencies. Use temporary roots and local protocol fixtures for tests. No real desktop modification or personal file indexing during automatic tests.

## Phase 4 checkpoint

Implemented descriptor-relative scoped search, reading, exclusive creation, folder creation and atomic no-replace move, tool permissions, Linux monitoring, installed XDG application launching, opening approved folders, AT-SPI observation/focus/click/text, clipboard backends and WirePlumber volume. CLI `balaji scope add PATH` approves a specific directory. Tests: 145 passed, one skipped, 44 source files type-check. Symlink, traversal, overwrite and mutation verification tests pass. Actual Wayland window switching, physical clipboard, audio and application launch are unverified; accessibility depends on installed GI and compositor. Next: Phase 5 memory/indexing.

## Phase 5 checkpoint

Added structured memory deduplication, expiry, explicit create/update/delete/export, optional context recall and episodic summaries, approved incremental document indexing with digest-based replacement and deletion synchronization, bounded DOCX/XLSX XML extraction, CSV and source text support, streaming bounded retrieval and optional embeddings. Tests: 148 passed, one skipped; 46 Python source files type-check. Full semantic-model performance unverified. Next: cancellable local voice and custom wake-word integration.

## Phase 6 checkpoint

Implemented adaptive PCM VAD, bounded recording, local ONNX wake adapter, configurable language/voice/device/speed, cancellable whisper/Piper subprocesses, state transitions, exact deferred approvals, mute and optional headset barge-in, model evaluation utility and training instructions. Tests: 151 passed, one skipped, 47 source files type-check. Piper CLI option verified from installed optional package. Custom wake model and feature assets, actual microphone/audio, Marathi/Hindi multilingual model and wake latency/accuracy require hardware and weights. No wake-word or voice model was downloaded. Next: browser, document generation and declarative workflows.

## Phase 7 checkpoint

Dedicated Playwright profile, exact origin approval, redirect denial, bounded streaming response routing, semantic role-based inspection/click/fill, tab controls, selected file upload, bounded downloads/screenshots, local document generation/extraction and verified XLSX task export, declarative workflow registration and step-by-step dispatcher execution. Optional browser/document libraries installed in development environment. Actual local headless Chromium fixture passed navigation/read/fill and unauthorized-origin rejection; no external site or external communication was attempted. Email/calendar/productivity actions use the existing authorized MCP integration and require operator-provisioned peers. Tests: 155 passed, one skipped; full source lint/type check passed. Next: Phase 8 desktop orb/IPC and persistent schedules.

## Phase 8 checkpoint

Native PySide6 Widgets orb (54 logical pixels, transparent, frameless, nonactivation flags, state colors/motion, idle hiding), compact approvals and controls, tray menu/fallback, opt-in wake listener, configurable position/size/shortcuts, X11 grab and Wayland portal candidates, authenticated same-UID Unix socket, startup/stop/autostart commands and scheduler user service. Persistent reminder/recurrence and workflow scheduling, due/missed handling and atomic claim history. Offscreen Qt size/visibility/timer/nonactivation flag test and IPC and scheduling fixtures pass. Full suite: 159 passed, one skipped; 55 source modules type-check. Actual compositor positioning/focus, shortcut portal registration, tray and wake phrase/device acceptance remain unverified. Next: local HTTP authentication and security/performance hardening.

## Phase 9 checkpoint

Owner-only local API token, HTTP-only browser authentication, origin checks, authentication tests; directory root checks, cancellation refinements, bounded browser network requests. Added NumPy local wake classifier training because openWakeWord 0.6.0 Linux dependency tflite-runtime is unavailable on the tested Python 3.12 interpreter. The alternative classifier's synthetic training/inference test passes; real wake accuracy remains unverified. Measured core / offscreen Qt RSS 48.61 / 84.05 MiB, native median/p95 43.967/45.638 ms, synthetic process cancellation 14.377 ms. Real installed qwen3:0.6b inference completed with 1.623 s first token, recovered successfully after cancellation, no downloads. Next: final packaging, clean install and end-to-end UI verification.

## Phase 10 checkpoint (2026-12-20)

Extended optional guided desktop setup, model installation with explicit consent, CLI startup/shutdown and diagnostic commands, dependency extras, source and wheel packaging, licensing inventory and operator documentation. Final default regression: **161 passed, one skipped** (opt-in installed-model test). Whole-repository Ruff and CI-configured mypy passed (57 source modules). React production build passed. Actual Chromium production-preview smoke tests passed for authenticated React native tool run, enable/disable, exact task approval, history/audit/MCP connect/disconnect, offline chat, and packaged dashboard native tool run. A separate offscreen desktop process passed private socket mode, startup, muted activation, stop and clean shutdown. Core wheel and sdist passed Twine validation. A fresh wheel environment passed dependency checks and isolated offline file creation, approved indexing/retrieval, tasks, stdio MCP execution, scheduling, audit and authenticated API smoke checks. The repeat opt-in live test safely skipped when available RAM fell to 1.17 GiB; the earlier successful real model benchmark and cancellation/recovery are recorded in `benchmark-results.md`.

Remaining acceptance tasks: train and evaluate the actual phrase on held-out recordings, provision compatible multilingual Whisper/Piper voice weights, verify physical microphone and speaker and headset barge-in, test focus retention, placement, fullscreen/multimonitor and global shortcuts/tray in the user's X11/Wayland session, and test approved real external productivity peers. Production release stays gated on these checks; no publishing or remote push occurred. The [master implementation report](MASTER_IMPLEMENTATION_REPORT.md) and [desktop assistant guide](desktop-assistant.md) document the current implementation, setup and limitations.
