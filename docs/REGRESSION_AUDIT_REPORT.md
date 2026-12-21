# Phase 11 regression audit

**NOT READY FOR RELEASE**

Original baseline remains the 305 rows in AUDIT_RESULTS.json. The regression reran actual isolated native/DB, stdio MCP, Chromium, authentication, voice device and models, GTK accessibility, XWayland orb and CLI, real scheduling, verified no-route namespace generation and engineering checks. No failed or blocked requirement removed. For previously passed rows, prior execution logs are in regression-evidence; changed observations and blocked/unverified rows explicitly identified. The user confirmed playback and postponed physical wake calibration. The public release remains unpublished.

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


## Phase counts

| Phase | Required | Passed | Failed | Partial | Missing | Blocked | Not verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 16 | 16 | 0 | 0 | 0 | 0 | 0 |
| 2 | 16 | 10 | 0 | 6 | 0 | 0 | 0 |
| 3 | 25 | 20 | 0 | 5 | 0 | 0 | 0 |
| 4 | 26 | 20 | 0 | 5 | 0 | 1 | 0 |
| 5 | 32 | 30 | 0 | 2 | 0 | 0 | 0 |
| 6 | 28 | 13 | 2 | 7 | 0 | 4 | 2 |
| 7 | 31 | 22 | 0 | 5 | 0 | 4 | 0 |
| 8 | 49 | 32 | 0 | 10 | 0 | 4 | 3 |
| 9 | 53 | 33 | 0 | 13 | 0 | 3 | 4 |
| 10 | 29 | 26 | 0 | 2 | 0 | 1 | 0 |


## Scenario results

| ID | Scenario | Baseline | Regression | Evidence |
| --- | --- | --- | --- | --- |
| P06-28 | S01 spoken current time with orb/dismissal | FAIL | PARTIAL | Actual natural current time, visible XWayland orb and spoken result/dismissal passed using text; physical Hey Balaji trigger absent |
| P04-25 | S02 spoken open VS Code | PARTIAL | PARTIAL | Actual scratch GTK application launches; baseline VS Code already open; no wake activation |
| P04-26 | S03 spoken available RAM | PARTIAL | PARTIAL | Natural available RAM paraphrases actual command/OS bytes pass; no physical wake |
| P05-32 | S04 remember Python across restart then delete | FAIL | PARTIAL | Exact natural remember Python saves after approval, real database restart retrieval/delete via core driver; no physical wake |
| P07-28 | S05 create Excel with five daily tasks | FAIL | PARTIAL | Exact empty-store Excel request generates valid 5 task rows in regression; spoken trigger absent |
| P07-29 | S06 summarize controlled PDF | PARTIAL | PARTIAL | Actual controlled PDF extractive summary contains known three blue kites; physical wake and selected-document utterance not exercised |
| P07-30 | S07 open website and read title | PARTIAL | PARTIAL | Actual local site title verified, no physical wake |
| P08-48 | S08 remind me in two minutes to study | FAIL | PARTIAL | relative-reminder.log exact natural request approved and occurred at due time; spoken trigger absent |
| P07-31 | S09 prepare an email without sending | FAIL | PARTIAL | live-agent.jsonl actual local subject/body draft generated, no send; real sandbox draft provider unavailable |
| P09-23 | S10 emergency cancellation long operation | PARTIAL | PARTIAL | Actual MCP/inference/browser/playback/workflow cancellation, correct cancelled state/no next effect; emergency chord unsupported |
| P09-24 | S11 disconnected internet offline functionality | PARTIAL | PARTIAL | Verified no-route namespace generation, memory and local time work; local speech separately works without network, physical wake unavailable |
| P08-49 | S12 use assistant with another active application | FAIL | PARTIAL | Real XWayland scratch editor retained focus through spoken time, orb hides; independent other-process wake trigger not verified |


## Test execution

Full default regression: 180 passed, 1 skipped in 45.67s. Separate actual namespace model benchmark succeeded. The GUI acceptance of the orb is from text-triggered interaction and actual TTS, not a real wake-word trigger.

See [matrix](REGRESSION_TEST_MATRIX.md), [machine readable audit](REGRESSION_AUDIT_RESULTS.json), [remaining defects](REMAINING_DEFECTS.md), [stabilization report](PHASE11_STABILIZATION_REPORT.md), and [manual verification](USER_MANUAL_VERIFICATION.md).

## Resumed verification

The interrupted matrix had 217 passes. Five additional requirements now have direct observations. P05-30 covered real wall-clock expiry and purge, P07-10 verified cookie persistence across processes, P08-40 verified interrupted notification recovery without replay, P09-35 measured active local command CPU and P10-16 verified isolated wheel removal. P09-31 counts as attempted because the earlier run measured client peak RSS. Runner RSS remains unavailable. See [the matrix](REGRESSION_TEST_MATRIX.md) for the scope of each result.

Four failures were reproduced before correction in [resume-before.log](regression-evidence/resume-before.log). Quoted credential fields and HTTP authorization headers escaped screening. Explicit XCB selection omitted the local library path. Reminder and memory verification searched only limited lists, so successful writes outside those pages reported failure. Exact row checks and the screening and loader corrections passed [19 targeted tests](regression-evidence/resume-targeted.log). Qt started on XWayland under both selections. The [native registry](regression-evidence/resume-wayland.log) lacks the wlr layer shell interface. The native notification fallback stays in place.

[Whisper trials](regression-evidence/resume-stt.log) used espeak-ng with the two original reference sentences and ffmpeg mono PCM16 at 16 kHz. Multilingual tiny used transcription mode, five beams and explicit hi or mr. Auto selected English with probabilities 0.308 and 0.520. Disabling temperature fallback and adding a neutral Devanagari prompt also failed. No invocation defect was evident. Short synthetic speech and model limitations remain plausible. Human accuracy is unknown.

[Final checks](regression-evidence/resume-checks.log) include corrected Ruff findings. The first full run had 179 passes, one skip and one browser read denial during memory pressure. The dispatcher maps resource unavailability and denied permissions to the same message, so the precise cause is unconfirmed. The [unchanged retry](regression-evidence/resume-pytest-final.log) passed all 180 executed tests in 45.67 s with the opt-in live model test skipped. No admission threshold was changed. The rebuilt wheel was installed without fetching dependencies in the previous full wheel environment. A separate disposable installation was removed. Both dependency checks passed. The wheel ran time, memory and screening in a no-route namespace. A separate isolated [provider outage](regression-evidence/resume-outage.log) verified rediscovery after a forced server exit. Previous offline generation and physical observations were reused. No new inference benchmark or physical wake test was performed.
