# Remaining defects and acceptance blocks

## Current release blockers, 21 December 2026

This section supersedes the earlier evidence below where conditions changed. The 22 English groups remain open in whole or in part. The [row matrix](LOCAL_ENGLISH_MATRIX.md) and [product audit](FINAL_PRODUCT_AUDIT.md) distinguish narrower completed requirements.

| Group | Current failure or gap | Cause or constraint and next check |
|---|---|---|
| A03, A14, A16, A19, A20 | XWayland manual orb works, desktop shortcut and native switching remain unavailable | Pantheon session denied shortcut registration and lacks the tested nonactivating native surface. Bind activate and stop-task through desktop settings and verify native switching, tray, display scaling and login on supported sessions. |
| A04, A30, A36 | Wake disabled and human launches need retries | Unacceptable wake false activations and tiny.en errors on short names. Preserve manual activation. Repeat the five trials on one frozen build, then measure independent speakers, noise and barge-in. Use consented speaker-disjoint calibration before enabling wake. |
| A12 | Named application frames verified, arbitrary folder identity unresolved | FileManager1 did not supply sufficient location evidence. Verify exact location via a supported file manager API. |
| A11, A29, A33 | Open-ended factual answers and plans vary | Qwen answered a geometry follow-up and stored fact but mixed stale RAM into a task reply. One recovery produced a fabricated city. Test held-out conversations, source-grounded answers and model plans. The named-task route now avoids that generation. |
| A21, A23, A27 | Client cancellation and real recovery passed. Server stop latency, long context and endurance remain open | The installed runner was identified and sampled. Low headroom still denies heavy work. Instrument the owned provider through cancellation and sustained mixed workloads without weakening admission. |
| A28 | Dedicated visible browser and headless controls passed, interactive authentication and dynamic sites incomplete | Default browser revision missing. Configured the installed Brave executable. Use approved fixture sites for navigation changes and manual authentication tests. No personal profile bridge. |
| A10, A25, A26, A35 | External drafts, productivity integrations and live adversarial provider tests incomplete | No approved external accounts or real test credentials used. Exercise isolated opt-in providers and keyring revocation with explicit operator authorization. |
| A31, A34 | Clean virtual environment and service crash test passed, clean account setup and login recovery incomplete | Requires a separate graphical account and login cycle. Verify scheduled execution once after restart, upgrade path and third-party notices before distribution. |

## Preserved earlier observations

The historical ledger retains 23 unresolved groups. English V1 has 22 active groups, seven P1 and fifteen P2. A06 alone is outside V1. Earlier observations below are retained for comparison. [Phase 13 evidence](phase13-evidence/) supports the updates.

Release remains gated. Each remaining issue retains the exact original audit identifier and severity.

## A03 — Wayland orb steals keyboard focus (P1)

**Phase 13** — 54 logical pixels, real XWayland manual invocation, synthetic ALSA capture and dismissal confirmed in orb-xcb.log. Native surface still pending.

**Status:** PARTIALLY FIXED.

**Verified progress** Native Wayland notification fallback avoids focus theft. Auto XWayland backend selected when reviewed user-local xcb dependency is present; real visible orb retained focus, spoke and hid. Pantheon registry exposes no zwlr_layer_shell_v1. Native focus-safe notification retained.

**Remaining / exact next action** Native Wayland nonactivating visible surface unavailable; full human wake scenario and other app/multimonitor pending.

**Evidence** wayland-focus.log; xwayland-focus.log; orb-spoken-turn.log; gui-final.jsonl; resume-wayland.log

**Suggested regression:** On Pantheon Wayland focus an independent test app, activate orb repeatedly and type a marker which must remain in the app.

**Operator participation** — Yes.

## A04 — No installed/reviewed Hey Balaji wake model or phrase dataset (P1)

**Phase 13** — Disabled and deferred. No wake calibration in this phase.

**Status:** BLOCKED.

**Verified progress** Reproducible eSpeak synthetic dataset generator trained NPZ candidate and evaluated distinct synthetic variants. 75% false activates, 12.5% misses. Candidate deliberately disabled.

**Remaining / exact next action** Physical calibration postponed. Obtain real speaker-disjoint labels and continuous negatives, train and evaluate before enabling.

**Evidence** wake-synthetic.json

**Suggested regression:** Speaker-disjoint dataset and continuous real-room negative recordings; verify activation, nonactivation and reset after speech.

**Operator participation** — Deferred by operator.

## A06 — Historical multilingual recognition limitation (P2, deferred from V1)

**Phase 13** — DEFERRED FROM V1. Kept for historical comparison only. No multilingual work or downloads authorized.

**Phase 12 observation** — Operator chose current models only. No additional speech weights were downloaded. Existing failed Hindi and Marathi trials retained.

**Status** — Deferred. Retain the installed assets. There is no V1 action or recording request. See the [previous findings](phase13-evidence/phase12/REMAINING_DEFECTS.md).

## A10 — Email draft user workflow unavailable (P1)

**Status:** PARTIALLY FIXED.

**Verified progress** Local deterministic email draft for explicit drafting requests with recipient/topic placeholders; actual text draft produced and no send.

**Remaining / exact next action** External sandbox email account/peer unavailable; test draft ID and separate send approval when configured.

**Evidence** test_phase11_corrections.py; live-agent.jsonl

**Suggested regression:** Generate local draft, then use sandbox account to create draft only; verify provider draft ID and no send.

**Operator participation** — Yes.

## A11 — Conversation continuity failed on target model (P1)

**Phase 13** — No live model score. Qwen discovery passed but available RAM was insufficient.

**Phase 12 observation** — Scoped document selection, explicit session labels and prior-message recall survived controlled tests. Open-ended Qwen continuity awaits sufficient memory. See pdf.log, dataset.log and budget.log.

**Status:** PARTIALLY FIXED.

**Verified progress** Explicit scoped session facts retrieved deterministically, revised model prompt for source grounding and episode excerpts; same-session code word now recalled.

**Remaining / exact next action** General open-ended target-model continuity and long context still require broader evaluation.

**Evidence** continuity.log; test_phase11_corrections.py

**Suggested regression:** Test multiple speaker-disjoint short conversations, compare retrieved facts to ground truth and inspect context sent.

**Operator participation** — No.

## A12 — GTK/XDG launch and folder open report uncertain failure (P1)

**Phase 13** — desktop.log confirms folder launcher acceptance only. File manager identity remains open.

**Phase 12 observation** — desktop.log exposes ShowFolders without observable location state. Window identity still needs an independent observation.

**Status:** PARTIALLY FIXED.

**Verified progress** Launch using DEVNULL rather than inherited output pipes. Real GTK launch returned 312ms and fixture visible; folder launcher accepted 584ms.

**Remaining / exact next action** Actual file-manager window identity not proven; stronger platform observation needed.

**Evidence** linux-final.jsonl

**Suggested regression:** Launch new single and reused applications, open temporary folder, check observed window and no timeout/child leaks.

**Operator participation** — Yes.

## A14 — Window-switch action unavailable on actual Wayland (P1)

**Status:** BLOCKED.

**Verified progress** Actual fixture frame activation still refused; no supported native Wayland window activation portal on target.

**Remaining / exact next action** Compositor-supported window switching integration or explicit manual switch.

**Evidence** linux-final.jsonl

**Suggested regression:** Two controlled windows, verify active surface/focus changes only on requested switch.

**Operator participation** — Yes.

## A16 — Global shortcut unavailable on Pantheon Wayland; X11 Qt plugin blocked (P1)

**Phase 13** — Manual activation and in-process emergency command work. No compositor shortcut change.

**Phase 12 observation** — desktop.log shows a notification portal and no GlobalShortcuts interface. Keep the working XWayland backend and manual controls.

**Status:** PARTIALLY FIXED.

**Verified progress** Nonprivileged extracted xcb-cursor dependency enables XWayland rendering. Doctor reports backend. GlobalShortcuts portal unavailable. Explicit xcb and X11 auto selection now include the local cursor library. Both auto and explicit Qt initialized under XWayland.

**Remaining / exact next action** Configure Pantheon Keyboard custom commands manually; test both chords; actual X11 login absent.

**Evidence** xwayland-focus.log; cli-results.jsonl; doctor.json; resume-xcb.log and resume-targeted.log

**Suggested regression:** Real X11 and Wayland sessions, test both default chords, conflict detection and permission denied fallback.

**Operator participation** — Yes.

## A19 — Physical placement, focus target coverage and screen behavior incomplete (P2)

**Phase 13** — XWayland orb size confirmed. Retain earlier offscreen drag tests, physical mixed-DPI coverage open.

**Phase 12 observation** — qt.log confirms drag persistence and 54 logical pixels at three offscreen scales. One physical monitor was detected.

**Status:** PARTIALLY FIXED.

**Verified progress** Actual XWayland nonactivating orb rendered 54px and reported placement geometry; native fallback safe.

**Remaining / exact next action** Physical placement, real separate-app focus, multimonitor and DPI/fullscreen drag still require operator tests.

**Evidence** gui-final.jsonl; orb-spoken-turn.log

**Suggested regression:** Two monitors with different DPI, move pointer/screen/dock, full-screen video and drag across displays.

**Operator participation** — Yes.

## A20 — Tray and desktop service integration partly tested (P2)

**Phase 12 observation** — desktop.log found no enabled balaji.service or StatusNotifierWatcher. No login settings were modified.

**Status:** PARTIALLY FIXED.

**Verified progress** Daemon startup/restart with xcb and isolated autostart/service file lifecycle; authenticated browser actual frontend.

**Remaining / exact next action** Systemd at login, physical tray clicks and default browser launcher still unverified.

**Evidence** cli-results.jsonl; react-test-final.log

**Suggested regression:** Login/restart test session, confirm one daemon, tray actions and actual dashboard opening.

**Operator participation** — Yes.

## A21 — Cancellation status and cleanup limitations (P2)

**Phase 13** — stop.log interrupted actual recognition without task creation and recovered. browser.log shows worker release. Actual generation interruption unavailable.

**Phase 12 observation** — Interruptible HTTP and a total deadline released stalled requests. browser-retry.log confirms socket closure, worker release and recovery. Generation termination remains open.

**Status:** PARTIALLY FIXED.

**Verified progress** Workflow cancellation now returns cancelled and no next action; browser stream checks token; actual Piper interruption/recovery.

**Remaining / exact next action** Slow server without response can hold browser worker until bounded timeout; model server termination unconfirmed.

**Evidence** workflow-cancel.log; peer-final.jsonl; piper-cancel.log

**Suggested regression:** Cancel each phase, verify no next step, status exact, bound cleanup and immediate recovery.

**Operator participation** — No.

## A23 — Model runtime and extended stress measurements incomplete (P2)

**Phase 13** — Measured speech, Qt and Chromium trees. Isolated server measured without a loaded model. See PHASE13_RESOURCE_OPTIMIZATION_REPORT.md.

**Phase 12 observation** — stress.log, browser-retry.log, piper.log and whisper.log measure bounded operations. live.log shows safe admission refusal. Long soak and runner sampling remain open.

**Status:** PARTIALLY FIXED.

**Verified progress** Comparable core benchmark, actual browser/Qt memory and cancellation, real namespace LLM measurement. Measured active local command CPU over 25 samples.

**Remaining / exact next action** Aggregate model runner RSS, provider CPU and extended soak remain open. Physical wake stress deferred.

**Evidence** benchmark-master.json; peer-final.jsonl; cli-results.jsonl; namespace-live-retry.json; resume-cpu.log

**Suggested regression:** Soak with repeated wake/turn/cancel and concurrent tasks, assert no orphan processes or sustained RSS growth.

**Operator participation** — No.

## A25 — External productivity providers not configured (P2)

**Status:** BLOCKED.

**Verified progress** Local email draft implemented; generic real stdio MCP and controlled TLS fixtures retained.

**Remaining / exact next action** No sandbox external credentials/accounts; configure exact authorized peers and inspect provider IDs.

**Evidence** live-agent.jsonl; peer-final.jsonl

**Suggested regression:** Provider-side draft/event/message/issue read and dry-run mutation with verified external ID.

**Operator participation** — Yes.

## A26 — Real remote credential store and malicious peer end-to-end not verified (P2)

**Phase 12 observation** — dataset.log verifies containment of an instruction returned by a local stdio peer. Remote authentication and keyring remain outstanding.

**Status:** PARTIALLY FIXED.

**Verified progress** Real local peer auth/denial, protocol, cancellation and lifecycle verified. Existing TLS fixture uses injected trust/token.

**Remaining / exact next action** Real external secure keyring and hostile peer end-to-end unavailable without sandbox configuration.

**Evidence** peer-final.jsonl; pytest.log

**Suggested regression:** Real TLS verified certificate, auth failures, redirect and malicious responses, assert no follow-up side effects.

**Operator participation** — Yes.

## A27 — Context, provider timeouts, and recovery limited to controlled protocol tests (P2)

**Phase 13** — live.log shows isolated restart and safe refusal. orb-recovery.log shows spoken unavailable-provider response. Mid-generation recovery still open.

**Phase 12 observation** — live.log shows an actual isolated provider restart. A separate TCP fixture exited midstream, then recovered on the same port. Qwen could not be admitted.

**Status:** PARTIALLY FIXED.

**Verified progress** Actual namespace generation, real model cancellation/recovery, controlled context/timeout tests remain green.

**Remaining / exact next action** resume-outage.log confirms isolated Ollama kill, ServiceUnavailable, offline time, restart and rediscovery with one saved memory. Mid-generation crash and extended context still untested.

**Evidence** namespace-live-retry.json; pytest.log

**Suggested regression:** Force bounded outage in test instance, recover same conversation and verify no duplicate effects.

**Operator participation** — No.

## A28 — General browser observe/verification incomplete (P2)

**Phase 12 observation** — browser-retry.log verified controlled navigation recovery. Page-only operations require an existing browser. Interactive authentication remains open.

**Status:** PARTIALLY FIXED.

**Verified progress** Added verified download/screenshot digest, tab state, close, upload selection and before/after observed DOM change. Real fixture passed. Verified cookie persistence across independent Chromium processes.

**Remaining / exact next action** SSO and CAPTCHA require sandbox interaction. Clicks without an observable result remain unverified.

**Evidence** peer-final.jsonl; test_productivity.py; resume-browser.log

**Suggested regression:** Check click/download/upload expected state then mismatch and no blind retry; persistent profile and hostile instructions.

**Operator participation** — Yes.

## A29 — Memory expiry and source provenance coverage incomplete (P2)

**Phase 13** — Synthetic approved memory write and recall worked in orb-offscreen.log. Model-grounded answers pending.

**Phase 12 observation** — dataset.log controlled retrieval and answer checks passed 9/9 each. Recall is lexical with selected aliases. Automatic model grounding remains unmeasured.

**Status:** PARTIALLY FIXED.

**Verified progress** Unique path citations, expiry and duplicate handling, episode refs included, sensitive existing index filtering. Verified real expiry and purge. Replaced capped list scans with exact ID verification after memory mutations.

**Remaining / exact next action** Measure automatic episodic answers with the actual admitted model and labeled prior episodes.

**Evidence** test_phase11_corrections.py; core-results.jsonl; embedding.log; resume-targeted.log

**Suggested regression:** Expired records absent from recall, duplicate basenames distinguish sources, episodic context retrieval measured.

**Operator participation** — No.

## A30 — Voice error recovery, noise and barge-in acceptance incomplete (P2)

**Phase 13** — 56 Piper commands, nine noisy. Human and Indian English accents unmeasured. See PHASE13_ENGLISH_SPEECH_REPORT.md.

**Phase 12 observation** — whisper.log adds a synthetic English substitution to the earlier successful sample. Check representative human English and noise recovery.

**Status:** PARTIALLY FIXED.

**Verified progress** Actual Piper synthesis/play/cancel/recovery, physical microphone capture, English Whisper and missing-voice result fallback.

**Remaining / exact next action** Human labeled noise, self-trigger and physical wake barge-in blocked by dataset.

**Evidence** voice-provisioned.log; piper-cancel.log; voice-results.jsonl

**Suggested regression:** Labeled noisy and quiet recordings, TTS loopback false wake test, interrupt on real headset and recover.

**Operator participation** — Yes.

## A31 — Dependency installation, documentation and public release boundary (P2)

**Status:** PARTIALLY FIXED.

**Verified progress** Actual clean wheel install, setup, documentation of assets/dependencies, user-local provisioning; actual package release prohibited.

**Remaining / exact next action** No public publication; external peer and physical acceptance prerequisite.

**Evidence** install-wheel.log; twine.log; setup-session.log

**Suggested regression:** Fresh Linux user account follows docs, all supported setup diagnostics pass; package publication only after authorization.

**Operator participation** — Yes.

## A33 — Actual model-driven tool planner unreliable and bounded tests limited (P2)

**Phase 13** — 48/56 expected routes on synthetic transcripts. No real-model planning claim. New cases include ambiguous editor, title, PDF and workbook.

**Phase 12 observation** — Seven deterministic commands passed. Conditional selection, one broader filename retry, verified export and bounded model proposals are tested. Real model planning unavailable.

**Status:** PARTIALLY FIXED.

**Verified progress** Paraphrased time/RAM/memory/reminder and email draft route without relying on model; verified direct tool execution and session label recall.

**Remaining / exact next action** Broader model-driven planning and hostile tool responses remain bounded but not universally verified.

**Evidence** live-agent.jsonl; continuity.log; test_phase11_corrections.py

**Suggested regression:** Actual model calls correct tool and cannot approve or recurse; adversarial prompts have no effect.

**Operator participation** — No.

## A34 — Reminder background workflow robustness beyond happy path (P2)

**Phase 12 observation** — Two-step scheduled reads completed in a separate process. Revocation blocked the next run. Physical login remains outstanding.

**Status:** PARTIALLY FIXED.

**Verified progress** Actual relative reminder notification, controlled automatic scheduled write denied, recovery uncertain and DST wall time checked. Verified a real process exit during notification and uncertain recovery without replay. Replaced capped reminder verification with an ID and title lookup.

**Remaining / exact next action** Test a scheduled multi-step workflow across user login and permission revocation with an isolated desktop session.

**Evidence** relative-reminder.log; test_phase11_corrections.py; resume-targeted.log

**Suggested regression:** Process crash and restart, recurring DST, exactly one occurrence and no unauthorized automatic action.

**Operator participation** — Yes.

## A35 — Security validation scope gaps beyond tested controls (P2)

**Phase 13** — Uncertain audio stops before dispatch. Trusted confirmation remains necessary. Broader model assurance pending.

**Phase 12 observation** — pdf.log, dataset.log and browser-retry.log show controlled untrusted content stayed data. Live adversarial model behavior remains untested.

**Status:** PARTIALLY FIXED.

**Verified progress** Actual authenticated upload security, scope path checks, model/document injection sample, permissions and redaction reverified.

**Remaining / exact next action** Malicious remote browser/model/peer coverage limited; no OS sandbox or external write assurance.

**Evidence** api-results.jsonl; peer-final.jsonl; pytest.log

**Suggested regression:** Prove no unexpected action, logs redacted, uncertain effects honest, always use isolated fixture infrastructure.

**Operator participation** — No.

## A36 — Scenario 12 and voice-first interaction acceptance incomplete (P2)

**Phase 13** — Controlled ALSA input and file playback covered actual manual activation on XWayland and additional offscreen turns. Human verification incomplete.

**Status:** PARTIALLY FIXED.

**Verified progress** Actual XWayland text input to spoken time, orb appears retains focus and hides; actual GUI approval creates task and speaks.

**Remaining / exact next action** Wake calibration postponed; full 20-step spoken product acceptance pending.

**Evidence** orb-spoken-turn.log; gui-final.jsonl

**Suggested regression:** All 12 spoken scenarios, no automatic full UI and no focus steal.

**Operator participation** — Yes.

## Cross-platform expansion addendum

This addendum records the current Windows/Linux expansion state and does not replace the historical 303-requirement English matrix above.

### Windows support is not verified

Windows adapters and Windows-only dependency markers are present, but no Windows host or Windows CI run was available. Audio behavior was exercised only through a fake PortAudio module on Linux; Qt IPC was exercised between Linux subprocesses. No Windows 10/11, physical microphone/speaker, local Ollama inference, UI Automation, Task Scheduler, DPI, multi-monitor, upgrade, or uninstall acceptance has been performed.

Outstanding implementation and acceptance gaps:

- Windows clipboard tools and native desktop notification toasts are not implemented. Scheduled reminder delivery without a live tray is incomplete.
- Task Scheduler registration uses limited user privileges. A hidden supervisor now restarts the Windows desktop child after nonzero exit with exponential delay; the supervisor itself and its behavior remain unverified on an actual Windows session.
- Windows Ollama discovery exists; a checksum/license-verified Windows runtime provisioning flow does not. Setup requests manual installation instead.
- UIA, application launch, global shortcut registration, local IPC access control, and orb focus/lifecycle need real Windows-session tests.
- Browser automation and document workflows need fresh Windows package/runtime validation.
- The added Windows CI job has not run and does not cover physical devices.

### Historical Linux resource-blocked suite and current result

An earlier full pytest run was 220 passed, 8 failed, and 2 skipped with 352 MiB available against the existing 384 MiB reserve; optional work was denied and the threshold was not weakened. After the always-on changes and an update to the installed-application approval expectation, the full Linux suite passed 238 tests with 2 skipped in 64.52 seconds. Ruff and mypy also passed. This does not resolve the physical Windows, wake accuracy, eight-hour stability, or compositor acceptance gaps described above. See [Linux acceptance](./LINUX_ACCEPTANCE_REPORT.md) and [cross-platform matrix](./CROSS_PLATFORM_TEST_MATRIX.md).

Do not advertise Windows support or mark the cross-platform release ready until these items have evidence. See [cross-platform architecture](./CROSS_PLATFORM_ARCHITECTURE.md) and [Windows acceptance](./WINDOWS_ACCEPTANCE_REPORT.md).
