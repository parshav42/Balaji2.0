# Phase 11 stabilization report

**NOT READY FOR RELEASE**

The 37 grouped audit issues were reviewed in priority order. The original baseline and all 305 requirement identifiers are retained. Phase 11 fixes are local and no package was published or remote push performed. The baseline commit was verified on origin/balaji before Phase 11.

| Metric | Original | Phase 11 | Change |
| --- | --- | --- | --- |
| total_requirements | 305 | 305 | +0.00 |
| total_tested | 271 | 282 | +11.00 |
| passed | 188 | 222 | +34.00 |
| failed | 16 | 2 | -14.00 |
| partial | 61 | 55 | -6.00 |
| not_implemented | 1 | 0 | -1.00 |
| blocked | 29 | 17 | -12.00 |
| not_verified | 10 | 9 | -1.00 |
| verified_functionality_percent | 61.64 | 72.79 | +11.15 |
| test_execution_coverage_percent | 88.85 | 92.46 | +3.61 |
| P0 | 0 | 0 | 0 |
| P1 | 14 | 7 | -7 |
| P2 | 21 | 16 | -5 |
| P3 | 2 | 0 | -2 |


Fixed and verified issues: **14**; remaining partially fixed / blocked issues: **23**. See [defect resolution status](DEFECT_RESOLUTION_STATUS.md) and [remaining defects](REMAINING_DEFECTS.md). Counts are based on the regression matrix, not the number of unit tests.

## Actual observed outcomes

The authenticated dashboard upload consumes a one-use selected payload and invokes the centralized permission dispatcher. A fake credential upload was rejected; permission denial blocks ingestion; actual safe document indexed and verified. Legacy retrieval excludes detected sensitive chunks and optional exact reviewed quarantine removes index records only. Patterns are conservative and configurable; no perfect detection is claimed. A real GTK fixture now reads and verifies entered text via the correct GI interface. Actual clipboard copy/read/paste worked with user consent. Launcher timeout caused by inherited pipes eliminated in fixture; native Wayland window-switch remains refused.

Actual native Wayland focus experiment showed Qt Tool/Splash roles activate while parentless tooltip/popup cannot show. Safe native fallback does not show an intrusive orb. User-local extraction of apt libxcb-cursor0 enables the XWayland backend without privileged installation; a 54px orb was visible, editor retained focus, real current-time TTS played and orb hid. Actual compact approval created a task and spoke result. Pantheon GlobalShortcuts portal is absent; IPC and CLI emergency stop work.

User approved Piper and multilingual Whisper downloads. Official reviewed SHA256 Piper digests and official multilingual tiny SHA1 matched, models installed locally. Actual synthesis and speaker playback worked; operator confirmed audio clear. Actual Piper playback cancellation and recovery worked. English Whisper synthetic sentence matched, Hindi and Marathi short synthetic phrases were inaccurate despite correct multilingual model. Human wake calibration remains postponed. Synthetic Hey Balaji development candidate evaluated on distinct voices (24 positive and 24 negative; 3 missed, 18 false activations), so it remains disabled. No unsafe wake activation is claimed.

Natural time, RAM, memory and relative reminders route deterministically; exact memory and reminder requests now succeed with approval. The real two-minute reminder executed on schedule. Local email draft generated without sending; external provider draft not configured. Empty-task Excel request now creates exactly five suggested task rows and CSV support uses safe formula escaping. Conversation label recall succeeded after before/after target-model failure. Verified manifest metadata and every existing qwen3 blob matched reviewed checksums; real Ollama isolated namespace loopback-only generation/cancellation/recovery worked on retry, with time/memory also operational.

## Engineering checks

| Check | Result |
| --- | --- |
| Pytest | 180 passed, 1 skipped in 45.67s |
| Ruff lint | Passed (ruff.log) |
| Ruff formatting | Passed (format.log) |
| Mypy | Passed, 57 modules |
| React npm test | Actual authenticated Chromium, passed with existing binary path |
| React production build | Passed |
| Wheel build / Twine / fresh full install / pip check | Passed; logs in regression evidence |
| Offline smoke | Real namespace model inference/recovery + local memory/time on safe admission retry |
| Wake candidate | Failed synthetic acceptance; not enabled |
| Physical global shortcut | Blocked by compositor |


## Comparable benchmark and actual measured performance

| Metric | Historical master | Phase 11 | Change / scope |
| --- | --- | --- | --- |
| Warm core RSS | 48.61 MiB | 48.72 MiB | +0.11 MiB |
| Core + offscreen Qt RSS | 84.05 MiB | 82.61 MiB | −1.44 MiB |
| Warm deterministic median | 43.967 ms | 44.34 ms | +0.373 ms |
| Deterministic p95 | 45.638 ms | 48.727 ms | +3.089 ms |
| Local qwen first token | 1.623 s | 2.378 s | +0.755 s, isolated namespace conditions differ |
| Local qwen throughput | 51.95 tok/s | 48.43 tok/s | −3.52 tok/s |
| LLM client cancellation | 1.578 ms | 0.759 ms | −0.819 ms, server stopped not confirmed |
| Runner RSS | Unavailable | Unavailable | Actual app peak 40,046,592 B; server-side aggregate still open |
| Actual GUI idle | 121,516,032 B (audit) | 122,589,184 B | +1,073,152 B, XWayland now |
| Actual browser app/children peak | 767,467,520 B | 750,465,024 B | −17,002,496 B |
| Piper actual synthesis | Blocked | 0.867 s | User-confirmed playback, 4.493s total |
| Piper actual cancellation | 14–16 ms silent subprocess | 10.923 ms | Actual voice playback cancelled and recovery succeeded |
| Wake accuracy | Blocked | 75% synthetic false activations | Unsafe candidate disabled |


These measurements are observed and not performance guarantees; process tree RSS may double count shared pages. Phase 11 model retry reached 1,420,312,576 bytes available; earlier lower-RAM runs correctly refused. No model runner RSS or wake-listener idle RSS estimate substituted for unavailable evidence.

## Remaining product acceptance

Wake model human data absent by user choice, actual “Hey Balaji” full sequence unverified. No supported portal global shortcut in Pantheon; manual custom command setup required. Native Wayland visible orb is not safe, use user-local XWayland backend; additional native X11 and fullscreen/Multi-DPI tests pending. External accounts not provided. Hindi/Marathi recognition failed controlled synthetic samples. Full soak, server-side cancellation and aggregate RSS remain unverified. Release remains NOT READY FOR RELEASE while these requirements and the remaining high-impact issues are open.

## Resumed verification

The interrupted matrix had 217 passes. Five additional requirements now have direct observations. P05-30 covered real wall-clock expiry and purge, P07-10 verified cookie persistence across processes, P08-40 verified interrupted notification recovery without replay, P09-35 measured active local command CPU and P10-16 verified isolated wheel removal. P09-31 counts as attempted because the earlier run measured client peak RSS. Runner RSS remains unavailable. See [the matrix](REGRESSION_TEST_MATRIX.md) for the scope of each result.

Four failures were reproduced before correction in [resume-before.log](regression-evidence/resume-before.log). Quoted credential fields and HTTP authorization headers escaped screening. Explicit XCB selection omitted the local library path. Reminder and memory verification searched only limited lists, so successful writes outside those pages reported failure. Exact row checks and the screening and loader corrections passed [19 targeted tests](regression-evidence/resume-targeted.log). Qt started on XWayland under both selections. The [native registry](regression-evidence/resume-wayland.log) lacks the wlr layer shell interface. The native notification fallback stays in place.

[Whisper trials](regression-evidence/resume-stt.log) used espeak-ng with the two original reference sentences and ffmpeg mono PCM16 at 16 kHz. Multilingual tiny used transcription mode, five beams and explicit hi or mr. Auto selected English with probabilities 0.308 and 0.520. Disabling temperature fallback and adding a neutral Devanagari prompt also failed. No invocation defect was evident. Short synthetic speech and model limitations remain plausible. Human accuracy is unknown.

[Final checks](regression-evidence/resume-checks.log) include corrected Ruff findings. The first full run had 179 passes, one skip and one browser read denial during memory pressure. The dispatcher maps resource unavailability and denied permissions to the same message, so the precise cause is unconfirmed. The [unchanged retry](regression-evidence/resume-pytest-final.log) passed all 180 executed tests in 45.67 s with the opt-in live model test skipped. No admission threshold was changed. The rebuilt wheel was installed without fetching dependencies in the previous full wheel environment. A separate disposable installation was removed. Both dependency checks passed. The wheel ran time, memory and screening in a no-route namespace. A separate isolated [provider outage](regression-evidence/resume-outage.log) verified rediscovery after a forced server exit. Previous offline generation and physical observations were reused. No new inference benchmark or physical wake test was performed.
