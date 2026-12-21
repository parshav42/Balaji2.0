# Phase 11 local checkpoint

## December 21 alpha 5 engineering resume

- GitHub authentication was restored and the close-routing commit was pushed to `origin/balaji`.
- Added deterministic close routing and Linux/Windows close capabilities for the reported Defect A.
- Added deterministic local date, timezone, uptime and network reads.
- Added personal/technical vocabulary hints and expanded voice-dismissal phrases.
- Replaced Office XML parsing with `defusedxml`.
- Current verification: 247 pytest tests pass, 2 opt-in tests skip; frontend production build passes.
- Package: `0.1.0a5` wheel and source archive built; both pass Twine validation; clean wheel reports `Balaji AI 0.1.0a5`.
- Blocked: human voice/WER/CER testing, physical close ten-cycle testing, wake recall/false-activation calibration, Windows physical session, eight-hour endurance, and TestPyPI credentials.
- Public PyPI remains blocked until the mandatory physical and endurance gates pass.

## December 21 application-close repair

Implemented the reported application-closing defect as a deterministic desktop route.

- Added `linux__close_application` and `windows__close_application` capabilities.
- Added close intent variants for named applications, "it", "that", "this window", "the current window", and the most recently opened application.
- Added AT-SPI close-action support and a Linux post-action window-state verification loop.
- Added a Windows UI Automation close adapter.
- Added a focused close-regression test that confirms model inference is bypassed.
- Verified: 242 pytest tests passed and 2 opt-in tests skipped.
- Verified: Ruff passed on all modified Python files.
- Not verified: physical Calculator open/close cycles, unsaved-document prompts, Windows session execution, wake-word activation, eight-hour endurance, and public/package release gates.

Branch balaji, HEAD b07549e. No push or publication. Recovered 91 tracked edits and existing untracked scripts, tests, reports and docs/regression-evidence. See resume-files.log in that directory for paths. Original audit retained.
All seven other requested reports already generated. Last completed checks in docs/regression-evidence include pytest.log (174 passed, one opt-in skip), packaging, UI, voice and namespace-live-retry.json.
Closed A01 A02 A05 A07 A08 A09 A13 A15 A17 A18 A22 A24 A32 A37.
Open A03 A04 A06 A10 A11 A12 A14 A16 A19 A20 A21 A23 A25 A26 A27 A28 A29 A30 A31 A33 A34 A35 A36.
Pending operator desktop, audio and sandbox provider acceptance. Wake calibration deferred, unsafe candidate disabled.
Current task is validating regression evidence. Next inspect multilingual CLI behavior and remaining automated coverage.

A06 repeated 8 real tiny decodes on espeak-ng WAV converted by ffmpeg to 16 kHz mono PCM16. Explicit, auto, no fallback and neutral prompt all inaccurate (resume-stt.log). Native registry lacks wlr layer shell (resume-wayland.log). Reproduced structured credential ingestion, XCB loader and 101st reminder failures (resume-before.log). Next correct screening and exact record verification.

Fixed credential screening in rag.py, XCB selection in desktop_commands.py and ID verification in scheduler.py and capabilities/memory.py. Added tests in test_phase11_corrections.py and test_ingestion_security.py. 19 targeted passed including real expiry and process exit during reminder notification (resume-targeted.log). Next check integration, package and offline smoke.

Real Qt initialization passed auto and explicit xcb (resume-xcb.log). Chromium persisted an HttpOnly cookie across independent processes (resume-browser.log). Sampled 122 real RAM requests over 5 s (resume-cpu.log). Next run full integration checks and reconcile all 305 rows.

Integration results in resume-checks.log. Ruff lint corrected and rechecked, format 126 files, Mypy 57 modules. React smoke/build, build --no-isolation, Twine, wheel reinstall, isolated uninstall, both pip checks and network namespace smoke passed. First pytest 179 passed, one failed browser read permission under memory pressure, one skipped. Next inspect resume-pytest-final.log for bounded retry then reconcile matrix.

## Current state at handoff

Local integration and regression reconciliation complete on balaji at b07549e. The preceding entries are chronological. The 14 closed and 23 remaining IDs above are unchanged. The final file list is in docs/regression-evidence/resume-files.log. All eight requested documents are present. No commit, push, publication, new model or wake activation.
Final full retry 180 passed, 1 opt-in live skip in 45.67 s. First browser denial was transient and its cause is unconfirmed. See resume-pytest-final.log, resume-checks.log, resume-uninstall.log and resume-offline.log. Isolated Ollama process kill and rediscovery passed (resume-outage.log). Original ID, label, status and matrix comparisons passed (resume-validation.log). Current result 222/305 PASS, 2 FAIL, 55 PARTIAL, 17 BLOCKED, 9 NOT VERIFIED. NOT READY FOR RELEASE.

Next engineering action is to instrument browser availability at the point of denial on this 4 GB machine, distinguishing insufficient memory from permission failure without changing admission. Then measure A21 stalled-response cancellation and A27 mid-generation recovery on an isolated admitted runner. Use REMAINING_DEFECTS.md for each acceptance gate and USER_MANUAL_VERIFICATION.md for operator steps. Keep physical wake calibration deferred and the development model disabled.

## Phase 12 local work on balaji, b07549e
Phase 11 reports archived in docs/phase12-evidence/phase11. Source and tests retained. Inspected context, dispatcher, scheduling and resource admission. Next implement bounded context, fact recall and document follow-ups. No weights downloaded.

Phase 12 A11/A33/A29 initial tests 4 passed in tests/integration/test_phase12.py. Added caller-bound file and topic references, conditional selection and summary save approval, loop guard and keyword ranking. Next test stalled requests and isolate episode retrieval.

A21/A35. Browser routes and downloads use interruptible async HTTP with a wall deadline. Added initial resource denial diagnostic and scoped episode filter. Targeted suite 10 passed including stalled header cancellation x3 and recovery (docs/phase12-evidence/target.log). Next measure stress, browser and voice process trees and attempt isolated Ollama with normal admission.

A21/A23. Real Chromium stalled socket closed and worker released in 48.21 ms. Two subsequent navigation/read cycles passed and zero children remained (browser-retry.log). Page-only actions now require a resident page and budget 32 MiB incremental work. Browser launch remains 160 MiB with 384 MiB reserve. 60 s mixed stress passed, 96 RAM reads + 96 recalls + 12 reminders (stress.log). Speech tree sampled (piper.log, whisper.log), new English synthetic clip had a word error. 28 targeted passed (target2.log). Next run controlled evaluation dataset, isolated provider, final integration.

A11/A29/A33. dataset.log records 9/9 controlled keyword retrieval and cited response checks, 7/7 deterministic command checks, scoped label after 40 turns and restart, real stdio response isolation. A27 live.log records isolated Qwen discovery and safe RAM refusal before generation. target-final.log covers actual local HTTP process exit midstream, recovery and three concurrent sessions. A19 offscreen 1/1.5/2x drag passed (qt.log), FileManager1 has no observable open locations on this session (desktop.log). A34 separate scheduler processes completed authorized two-step reads then refused revoked access. Next run integration and reconcile evidence.

Phase 12 integration passed. 193 passed, one opt-in skipped in 43.46s, lint/format, 58-module Mypy, React test/build, sdist, wheel, Twine, isolated wheel reinstall, both pip checks, no-route smoke all passed (docs/phase12-evidence/checks.log). PDF selection survived restart and approval-gated export, no injected task (pdf.log). Extended manual instructions. Requested explicit approval for 59.7 MB ggml-base-q5_1.bin testing, no download pending response. Next reconcile 305 IDs and document evidence.

Operator selected Keep current models only. No download authorized. No change to English, wake or speech settings. Next finalize reports and validation.

## Phase 12 handoff
Current branch balaji, HEAD b07549e, all local. All nine deliverables written. See docs/phase12-evidence/files.log, validation.log and FINAL_ACCEPTANCE_REPORT.md. 305 original IDs preserved. 222 pass, 2 fail, 59 partial, 17 blocked, 5 not verified, zero missing. 23 grouped issues remain as listed in REMAINING_DEFECTS.md. No change to the Phase 11 closed IDs. No download authorized, wake calibration deferred.
Next engineering action when sufficient RAM is available is an isolated Qwen3 0.6B admission check followed by live conversation, planning and episodic evaluations and a midstream interruption on an owned provider only. Keep the 384 MiB reserve. Do not repeat completed deterministic checks in lieu of model results. Other pending physical/configuration procedures are in USER_MANUAL_VERIFICATION.md.

## Phase 13 English V1 on balaji, b07549e
Preserved all local work. Eight Phase 12 documents copied to docs/phase13-evidence/phase12. Installed usable English model tiny.en only. English already default, wake off. Keep current models only. Next measure local Q5_1 conversion and original against controlled English speech. Leave 305 historical IDs unchanged.

Phase 13 speech. Temporary tiny.en Q5_1 conversion succeeded, no network model transfers. Generated 56 synthetic references including nine seeded noise clips in /tmp/p13, commands.tsv and synthesis.log in docs/phase13-evidence. Baseline decode completed, comparison running. Prior error reproduced on the unchanged Phase 12 WAV, first lexical token probability 0.461312. Next add a confidence gate, conservative gain and routing tests.

Phase 13 compared 56 clips each with original tiny.en, local Q5_1, silence padding, and desktop capture. See metrics.log, prior.log, commands.tsv and four JSONL files. Keeping tiny.en for lower median latency and fewer noisy word errors. English speech settings unchanged. Next finalize confidence and resource checks and exercise real activation with isolated ALSA input.

Phase 13 desktop. Controller.activate on XWayland with ALSA file input, Whisper, real local clock, Piper, ALSA file output and 54 px dismissal passed (orb-xcb.log). Ten offscreen turns logged in orb-offscreen.log, including a low-confidence refusal and missing model. Initial dataset routes scored, 48/56 intent matches. Next isolate score cases, verify title and Excel, run admitted live evaluation and integration.

Phase 13 implementation. 42 targeted tests passed (target.log). Short nonresident 4 GB generations can shrink to 1024 after full budgeting, maximum four threads. Browser loopback title verified and stalled operation cancelled (browser.log). Actual isolated Qwen rediscovery succeeded but generation refused at 1.01 GiB available (live.log). Desktop now speaks provider errors and clears previous results. Next test an independent spreadsheet utterance and offline error reply, then integration.

Integration succeeded. 203 passed, one skipped in 44.86 s, all check exit codes zero (docs/phase13-evidence/checks.log). New independent Excel utterance and offline error speech passed offscreen with file loopback. Controlled TTS synthesis interruption and recovery passed with no volume change (tts.log). Next validate English matrix, reports and remaining blockers.

Desktop launcher returned completed for explicit VS Code, ambiguity requested clarification for generic editor. Approved scratch Documents folder accepted, identity unverified. V1 archives contain 56 WAVs and 56 matching rows per decoder. Final intent score 48/56, strict exact execution 23/37 including abstentions and denied proposals. Next finish evidence-linked reports.

## Phase 13 handoff

Branch balaji, HEAD b07549e, uncommitted local changes preserved, no remote writes. All nine Phase 13 documents complete. Current file list in docs/phase13-evidence/working-tree.log. English matrix validated against the preserved 305 IDs and labels. Full historical 222/305, V1 222/303. Only P06-10 and P06-11 deferred. P06-16 now partial for synthetic noise only. V1 has 7 P1 and 15 P2 open groups. See FINAL_ACCEPTANCE_REPORT.md and docs/phase13-evidence/validation.log. NOT READY FOR RELEASE.

Next exact action for engineering is to check available physical memory before attempting live Qwen. Estimated minimum is 1,277 MiB available at admission for a 512-token request including reserve. More is needed for planning or longer context. Use a private loopback provider process, keep the existing admission checks and verify live dialogue, planning, cancellation and post-interruption recovery. Current no-route discovery succeeded but admission refused at 1.01 GiB. Do not claim live scores from deterministic tests. Next physical acceptance is the English-only procedure in PHASE13_ENGLISH_SPEECH_REPORT.md. Leave wake calibration postponed and avoid new weight downloads. Do not repeat the frozen synthetic set as a substitute for Indian English human data.

## December 21 local preflight

Output of git status --short, branch --show-current, log -5 --oneline, diff --stat, diff --cached --stat and remote -v in order

```
 M SECURITY.md
 M docs/desktop-assistant.md
 M docs/phase3-tools.md
 M docs/speech.md
 M examples/phase3_benchmark.py
 M examples/phase3_mcp_server.py
 M examples/phase3_native.py
 M frontend/package.json
 M frontend/vite.config.js
 M llm/llm.py
 M main.py
 M scripts/benchmark_master.py
 M scripts/evaluate_wakeword.py
 M scripts/train_wakeword.py
 M server.py
 M src/balaji/agent.py
 M src/balaji/api_auth.py
 M src/balaji/benchmark.py
 M src/balaji/capabilities/__init__.py
 M src/balaji/capabilities/atspi_bridge.py
 M src/balaji/capabilities/browser.py
 M src/balaji/capabilities/documents.py
 M src/balaji/capabilities/formats.py
 M src/balaji/capabilities/linux.py
 M src/balaji/capabilities/memory.py
 M src/balaji/capabilities/scopedfs.py
 M src/balaji/cli.py
 M src/balaji/config.py
 M src/balaji/context_budget.py
 M src/balaji/desktop.py
 M src/balaji/desktop_commands.py
 M src/balaji/desktop_ipc.py
 M src/balaji/hardware.py
 M src/balaji/inference.py
 M src/balaji/inference_types.py
 M src/balaji/installer.py
 M src/balaji/intents.py
 M src/balaji/legacy_chat.py
 M src/balaji/local_http.py
 M src/balaji/mcp/admin.py
 M src/balaji/mcp/builtin_server.py
 M src/balaji/mcp/catalog.py
 M src/balaji/mcp/client.py
 M src/balaji/mcp/dispatcher.py
 M src/balaji/mcp/lifecycle.py
 M src/balaji/mcp/registry.py
 M src/balaji/mcp/router.py
 M src/balaji/mcp/sdk.py
 M src/balaji/mcp/state.py
 M src/balaji/mcp/stdio.py
 M src/balaji/mcp/types.py
 M src/balaji/model_registry.py
 M src/balaji/ollama_client.py
 M src/balaji/ollama_transport.py
 M src/balaji/rag.py
 M src/balaji/resource_manager.py
 M src/balaji/runtime.py
 M src/balaji/scheduler.py
 M src/balaji/server.py
 M src/balaji/setup.py
 M src/balaji/shortcuts.py
 M src/balaji/storage.py
 M src/balaji/terminal.py
 M src/balaji/tools.py
 M src/balaji/voice.py
 M src/balaji/voice_api.py
 M src/balaji/voice_session.py
 M src/balaji/wake_model.py
 M src/balaji/workflows.py
 M tests/conftest.py
 M tests/integration/test_cli_package.py
 M tests/integration/test_desktop_schedule.py
 M tests/integration/test_inference_runtime.py
 M tests/integration/test_linux_capabilities.py
 M tests/integration/test_live_inference.py
 M tests/integration/test_mcp_permissions.py
 M tests/integration/test_mcp_remote.py
 M tests/integration/test_memory_index.py
 M tests/integration/test_phase3_sdk.py
 M tests/integration/test_productivity.py
 M tests/integration/test_voice_session.py
 M tests/security/test_api_auth.py
 M tests/security/test_local_runtime.py
 M tests/test_agent_api.py
 M tests/test_rag.py
 M tests/test_storage_tools.py
 M tests/test_voice.py
 M tests/test_voice_api.py
 M tests/unit/test_context_resources.py
 M tests/unit/test_installer.py
 M tests/unit/test_setup_hardware.py
 M tests/unit/test_wake_model.py
 M voice.py
?? docs/DEFECT_RESOLUTION_STATUS.md
?? docs/FINAL_ACCEPTANCE_REPORT.md
?? docs/PHASE11_STABILIZATION_REPORT.md
?? docs/PHASE12_INTELLIGENCE_REPORT.md
?? docs/PHASE12_RELIABILITY_REPORT.md
?? docs/PHASE13_ENGLISH_SPEECH_REPORT.md
?? docs/PHASE13_INTELLIGENCE_EVALUATION.md
?? docs/PHASE13_RESOURCE_OPTIMIZATION_REPORT.md
?? docs/REGRESSION_AUDIT_REPORT.md
?? docs/REGRESSION_AUDIT_RESULTS.json
?? docs/REGRESSION_TEST_MATRIX.md
?? docs/REMAINING_DEFECTS.md
?? docs/RESUME_CHECKPOINT.md
?? docs/USER_MANUAL_VERIFICATION.md
?? docs/V1_ENGLISH_ACCEPTANCE_MATRIX.md
?? docs/V1_ENGLISH_PRODUCT_SCOPE.md
?? docs/phase12-evidence/
?? docs/phase13-evidence/
?? docs/regression-evidence/
?? scripts/generate_wake_samples.py
?? scripts/test_frontend.py
?? src/balaji/followups.py
?? tests/integration/test_phase11_corrections.py
?? tests/integration/test_phase12.py
?? tests/integration/test_phase13.py
?? tests/security/test_ingestion_security.py
balaji
b07549e Implement Balaji 2.0 assistant and document end-to-end audit
046e640 Enhance dashboard interactions and improve inference handling
abf82eb feat: package Balaji AI and implement hardware-aware setup
12c2f96 feat: initialize frontend with React and Vite, add chat functionality
c09f577 Add initial project structure with FastAPI setup, .gitignore, and documentation
 SECURITY.md                                  |   5 +
 docs/desktop-assistant.md                    |  11 +-
 docs/phase3-tools.md                         |  22 +-
 docs/speech.md                               |   2 +
 examples/phase3_benchmark.py                 |  51 +++--
 examples/phase3_mcp_server.py                |   1 +
 examples/phase3_native.py                    |  20 +-
 frontend/package.json                        |   3 +-
 frontend/vite.config.js                      |   2 +-
 llm/llm.py                                   |   1 +
 main.py                                      |   1 +
 scripts/benchmark_master.py                  |  44 ++--
 scripts/evaluate_wakeword.py                 |  13 +-
 scripts/train_wakeword.py                    |   1 +
 server.py                                    |   1 +
 src/balaji/agent.py                          | 160 ++++++++++++---
 src/balaji/api_auth.py                       |  17 +-
 src/balaji/benchmark.py                      |  20 +-
 src/balaji/capabilities/__init__.py          |   1 +
 src/balaji/capabilities/atspi_bridge.py      |  17 +-
 src/balaji/capabilities/browser.py           | 251 ++++++++++++++++++-----
 src/balaji/capabilities/documents.py         | 224 +++++++++++++++++++--
 src/balaji/capabilities/formats.py           |  44 +++-
 src/balaji/capabilities/linux.py             | 289 +++++++++++++++++++++++----
 src/balaji/capabilities/memory.py            | 266 ++++++++++++++++++++----
 src/balaji/capabilities/scopedfs.py          | 110 ++++++++--
 src/balaji/cli.py                            | 217 ++++++++++++++++----
 src/balaji/config.py                         |  22 +-
 src/balaji/context_budget.py                 |  12 +-
 src/balaji/desktop.py                        | 140 ++++++++++---
 src/balaji/desktop_commands.py               |  74 ++++++-
 src/balaji/desktop_ipc.py                    |   1 +
 src/balaji/hardware.py                       |  51 +++--
 src/balaji/inference.py                      |  52 +++--
 src/balaji/inference_types.py                |   2 +
 src/balaji/installer.py                      |  29 ++-
 src/balaji/intents.py                        | 152 ++++++++++++--
 src/balaji/legacy_chat.py                    |  10 +-
 src/balaji/local_http.py                     |   1 +
 src/balaji/mcp/admin.py                      |  81 ++++++--
 src/balaji/mcp/builtin_server.py             |  41 +++-
 src/balaji/mcp/catalog.py                    | 111 +++++++---
 src/balaji/mcp/client.py                     | 202 ++++++++++++++-----
 src/balaji/mcp/dispatcher.py                 | 287 ++++++++++++++++++++------
 src/balaji/mcp/lifecycle.py                  | 159 +++++++++++----
 src/balaji/mcp/registry.py                   |  44 +++-
 src/balaji/mcp/router.py                     |  12 +-
 src/balaji/mcp/sdk.py                        | 166 +++++++++++----
 src/balaji/mcp/state.py                      | 141 ++++++++-----
 src/balaji/mcp/stdio.py                      |  13 +-
 src/balaji/mcp/types.py                      |  37 +++-
 src/balaji/model_registry.py                 |  10 +-
 src/balaji/ollama_client.py                  |  47 +++--
 src/balaji/ollama_transport.py               |  56 ++++--
 src/balaji/rag.py                            |  58 +++++-
 src/balaji/resource_manager.py               |  36 +++-
 src/balaji/runtime.py                        |  24 ++-
 src/balaji/scheduler.py                      | 132 ++++++++++--
 src/balaji/server.py                         | 174 +++++++++++++---
 src/balaji/setup.py                          |  88 +++++---
 src/balaji/shortcuts.py                      |  58 +++++-
 src/balaji/storage.py                        | 157 +++++++++++----
 src/balaji/terminal.py                       |  21 +-
 src/balaji/tools.py                          |  81 ++++++--
 src/balaji/voice.py                          | 272 +++++++++++++++++++++++--
 src/balaji/voice_api.py                      |  31 ++-
 src/balaji/voice_session.py                  | 180 ++++++++++++++---
 src/balaji/wake_model.py                     |  38 ++--
 src/balaji/workflows.py                      |  68 +++++--
 tests/conftest.py                            |  19 +-
 tests/integration/test_cli_package.py        |   3 +
 tests/integration/test_desktop_schedule.py   |  18 +-
 tests/integration/test_inference_runtime.py  |  84 +++++---
 tests/integration/test_linux_capabilities.py |  17 +-
 tests/integration/test_live_inference.py     |   1 +
 tests/integration/test_mcp_permissions.py    |  65 ++++--
 tests/integration/test_mcp_remote.py         |  48 ++++-
 tests/integration/test_memory_index.py       |  14 +-
 tests/integration/test_phase3_sdk.py         | 102 +++++++---
 tests/integration/test_productivity.py       |  33 ++-
 tests/integration/test_voice_session.py      |  33 +++
 tests/security/test_api_auth.py              |  23 ++-
 tests/security/test_local_runtime.py         |  28 ++-
 tests/test_agent_api.py                      | 174 ++++++++--------
 tests/test_rag.py                            |  26 +--
 tests/test_storage_tools.py                  |  36 ++--
 tests/test_voice.py                          |  15 +-
 tests/test_voice_api.py                      |  31 +--
 tests/unit/test_context_resources.py         |  10 +-
 tests/unit/test_installer.py                 |  14 +-
 tests/unit/test_setup_hardware.py            |  53 +++--
 tests/unit/test_wake_model.py                |   4 +-
 voice.py                                     |   1 +
 93 files changed, 4785 insertions(+), 1232 deletions(-)
origin	https://github.com/parshav42/Balaji2.0 (fetch)
origin	https://github.com/parshav42/Balaji2.0 (push)
```

## 21 December local handoff

The preflight above preceded source changes. Baseline balaji b07549e was retained. Code, tests and reports remain uncommitted. No remote writes. Initial Phase 13 status reports were copied into docs/local-acceptance before updates. The temporary capture helper and raw logs under /tmp did not persist across the session interruption. Live measurements and operator confirmations are summarized in FINAL_VOICE_ACCEPTANCE_REPORT.md. No wake model was enabled or downloaded. Default microphone restored to muted. Dedicated browser executable set to installed Brave with offline mode retained.

Local launcher is dist/local-english/balaji. Offline installer and dependencies are in the same folder. See FINAL_INSTALLATION_REPORT.md. The full suite passed 216 tests and the separate live check passed. See LOCAL_ENGLISH_MATRIX.md, FINAL_ACCEPTANCE_REPORT.md and REMAINING_DEFECTS.md. Next acceptance step is a consented repeat of the five physical commands on the installed wheel with a second speaker and a focused independent app. Keep the reserve and the wake model controls intact.

## Windows/Linux expansion checkpoint

Branch `balaji`; changes from the cross-platform expansion are local and uncommitted. No push, upload, or publication was performed. The prior README/logo/banner/screenshots and historical acceptance reports remain in place.

Implemented in the current working tree: platform protocols and OS selection; Linux adapter routing; Windows paths, sounddevice capture/stream/playback, UIA tools, Start Menu discovery/launch, RegisterHotKey, user-scoped Qt IPC, user-level Task Scheduler task construction, Ollama path discovery, and cross-platform file locking. Added Windows dependency markers, a Windows CI job, and cross-platform reports.

Validation: focused adapter/voice/scheduler tests passed 39; Ruff and targeted mypy passed for the changed code. Alpha 0.1.0a3 wheel and source archive built; strict Twine checks passed; the wheel ran outside the checkout using the existing project environment. The full Linux suite reported 220 passed, 8 failed, 2 skipped. The eight failures were memory-admission denials with 352 MiB available versus the existing 384 MiB reserve; no admission threshold was weakened. Windows CI and all physical Windows tests remain unrun. The Windows adapter tests on Linux are not Windows acceptance.

## Always-on assistant upgrade handoff

The always-on work remains local and uncommitted; no commit, push, or publication was performed. Centralized permission handling now exposes once/session/always/deny choices while limiting remembered grants to local low-risk read capabilities; ordinary installed-app launches use the low-risk path. The desktop supports consent-gated continuous follow-up listening (30-second default inactivity timeout), voice dismissal/pause commands, separate optional wake-model paths for Hey Balaji/Balaji/Suno, and a Windows desktop-child restart supervisor. Wake and persistent follow-up listening remain disabled by default.

Final validation on this checkout: the focused permission, voice, app-policy, wake and platform selection passed 25 tests; the full Linux suite passed 238 tests with 2 skipped in 64.52 seconds. Ruff passed for application, test and wake-evaluator sources; mypy passed for 70 application source files. One preceding full-suite attempt found a stale app-approval assertion and transient browser resource denial; after updating the app-policy regression test, the isolated browser test and complete rerun passed. The 384 MiB OS reserve was preserved.

No representative human wake dataset/model exists, so per-phrase false/missed activation rates are unavailable and wake remains opt-in. Eight-hour resource stability, real microphone/speaker echo behavior, full compositor/tray/shortcut acceptance, and physical Windows 10/11 behavior are unverified. Continue from [remaining defects](./REMAINING_DEFECTS.md), [always-on architecture](./ALWAYS_ON_ARCHITECTURE.md), [wake evaluation](./WAKE_WORD_EVALUATION.md), and [resource benchmarks](./RESOURCE_BENCHMARKS.md). No alpha release is prepared or published.

Next actions: run Ruff, targeted mypy, and focused tests after the last edits; rerun the full Linux suite when available memory clears the reserve; execute the new Windows CI job; complete genuine Windows 10/11, audio, Ollama, UIA, orb, shortcut, scheduler, and packaging acceptance. Verify strict Twine/build and fresh wheel installation for the prepared alpha. Keep README platform claims Linux-only until Windows acceptance passes. Do not commit, push, upload, or publish without explicit approval.
