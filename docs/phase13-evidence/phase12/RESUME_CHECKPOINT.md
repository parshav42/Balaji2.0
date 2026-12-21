# Phase 11 local checkpoint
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
