# Phase 13 defect resolution status

### 21 December local verification

Current findings are in [remaining groups](REMAINING_DEFECTS.md) and the [current matrix](LOCAL_ENGLISH_MATRIX.md). The original text below remains as earlier evidence. A12 gained visible application identity checks. A20 gained a supervised crash and intentional quit test. A21, A23 and A27 gained live Qwen cancellation, PSS and provider recovery. A28 gained revalidated page controls. A30 and A36 gained five successful manual voice scenarios with retries. A31 gained a staged local dependency set and fresh virtual environment install. These changes do not close the full grouped requirements.


The historical ledger retains 23 unresolved groups. English V1 has 22 active groups, seven P1 and fifteen P2. A06 alone is outside V1. Earlier observations below are retained for comparison. [Phase 13 evidence](phase13-evidence/) supports the updates.

Baseline b07549e, confirmed on origin/balaji before Phase 11. All corrections are local. Original 37 grouped issues retained. Issue status represents engineering correction and actual acceptance, not mere code modification.

User authorized Piper/multilingual model downloads and synthetic clipboard test, confirmed actual speaker audio, and postponed physical wake calibration. Native Wayland nonactivating popup attempts failed; XWayland within current session works with user-local extracted xcb dependency. No privileged installation, publication or Phase 11 push.

## A01 — Credential-like document content indexed through dashboard upload (P1)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed. The upload endpoint calls ingest_bytes directly. The approved-directory sync has a SECRET_RE check; ingest_bytes does not. The synthetic key was returned in search and stored in local history. No external disclosure observed.

**Correction** Central sensitive screening before embeddings, read quarantine, redacted history/memory, approved index-record remediation. Quoted API keys, refresh token assignments and HTTP Basic or Bearer credentials now rejected.

**Files:** rag.py; storage.py; memory.py; tools.py; dispatcher.py; documents.py; cli.py; agent.py

**Regression/evidence** security/test_ingestion_security.py; api-results.jsonl; resume-before.log and resume-targeted.log

**Remaining** Detection is conservative and cannot detect all secrets; user must explicitly review and quarantine old flagged records. No source files deleted.

## A02 — Direct ingestion path outside audited tool dispatcher (P1)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed by code and real endpoint invocation. Authenticated upload persists through storage directly without shared dispatcher execution, permissions or tool execution audit. Owner auth still applies.

**Correction** Bounded multipart upload uses opaque one-use selection, permission dispatcher, exact explicit selection approval, audit, verification and cancellation.

**Files:** server.py; documents.py; dispatcher.py

**Regression/evidence** security/test_ingestion_security.py; api-results.jsonl

**Remaining** All tested upload paths controlled; no OS-level sandbox claim.

## A03 — Wayland orb steals keyboard focus (P1)

**Phase 13** — 54 logical pixels, real XWayland manual invocation, synthetic ALSA capture and dismissal confirmed in orb-xcb.log. Native surface still pending.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Confirmed. In native Qt Wayland session, active scratch line edit lost focus and orb became active despite WindowDoesNotAcceptFocus and WA_ShowWithoutActivating. Exact compositor protocol cause requires investigation.

**Correction** Native Wayland notification fallback avoids focus theft. Auto XWayland backend selected when reviewed user-local xcb dependency is present; real visible orb retained focus, spoke and hid. Pantheon registry exposes no zwlr_layer_shell_v1. Native focus-safe notification retained.

**Files:** desktop.py; desktop_commands.py; config.py

**Regression/evidence** wayland-focus.log; xwayland-focus.log; orb-spoken-turn.log; gui-final.jsonl; resume-wayland.log

**Remaining** Native Wayland nonactivating visible surface unavailable; full human wake scenario and other app/multimonitor pending.

## A04 — No installed/reviewed Hey Balaji wake model or phrase dataset (P1)

**Phase 13** — Disabled and deferred. No wake calibration in this phase.

**Status:** BLOCKED.

**Original/root cause:** Confirmed dependency gap. NPZ/ONNX mechanism exists, but no trained model or positive/negative held-out phrase recordings available. The real unconfigured session returns an error.

**Correction** Reproducible eSpeak synthetic dataset generator trained NPZ candidate and evaluated distinct synthetic variants. 75% false activates, 12.5% misses. Candidate deliberately disabled.

**Files:** scripts/generate_wake_samples.py; wake_model.py (existing)

**Regression/evidence** wake-synthetic.json

**Remaining** Physical calibration postponed. Obtain real speaker-disjoint labels and continuous negatives, train and evaluate before enabling.

## A05 — Piper voice weights missing (P1)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed dependency gap. Piper Python package installed in clean full wheel environment, voice model and configuration missing. Desktop task executes then transitions speaking → error.

**Correction** Explicit Piper voice listing/install, downloaded model and JSON pinned to verified SHA256, synthesized and played audio; user confirmed clear sound, cancellation and recovery worked.

**Files:** voice.py; cli.py; voice_session.py; desktop.py

**Regression/evidence** piper-install.log; piper-digest-verification.log; voice-provisioned.log; piper-cancel.log

**Remaining** Reviewed default model installed in user data; other voices require separate review.

## A06 — Historical multilingual recognition limitation (P2, deferred from V1)

**Phase 13** — DEFERRED FROM V1. Kept for historical comparison only. No multilingual work or downloads authorized.

**Phase 12 observation** — Operator chose current models only. No additional speech weights were downloaded. Existing failed Hindi and Marathi trials retained.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Confirmed selected tiny.en model rejects hi/mr/auto. English actual inference works.

**Correction** Downloaded multilingual tiny model, verified official checksum, automatic compatible model selection and override. Hindi and Marathi actual synthetic samples transcribed incorrectly. Repeated explicit and auto decoding on 16 kHz mono PCM16. Auto chose English twice. No tested decoding variant matched either reference.

**Files:** voice.py; config.py; cli.py; setup.py

**Regression/evidence** whisper-install.log; voice-provisioned.log; resume-stt.log

**Remaining** No V1 action. See the archived Phase 12 findings for future scope.

## A07 — Natural time request returns unrelated model output (P1)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed. Exact normalized phrase what is the current time is absent from deterministic aliases, and actual qwen3:0.6b produced an unrelated citation without executing tool.

**Correction** Deterministic time intent handles reasonable time paraphrases; actual exact time matched host.

**Files:** intents.py; agent.py

**Regression/evidence** test_phase11_corrections.py; live-agent.jsonl

**Remaining** Physical wake scenario still blocked separately.

## A08 — Natural-language memory creation fails (P1)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed. Only /remember explicitly matches deterministic memory write; actual local model claimed no provided function can remember a fact. Explicit memory tools work.

**Correction** Natural remember workflow invokes exact approval-bound memory tool; actual note persisted and direct restart/delete checks pass.

**Files:** intents.py; agent.py

**Regression/evidence** test_phase11_corrections.py; live-agent.jsonl; core-results.jsonl

**Remaining** Voice activation separate.

## A09 — Relative reminder natural language fails (P1)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed. Parser accepts today/tomorrow at a clock time only; exact in-two-minutes phrase falls to model which refused it. Explicit ISO scheduled job really triggered.

**Correction** Relative reminder duration parser computes actual timezone-aware due, exact approval and real two-minute background delivery.

**Files:** scheduler.py; intents.py

**Regression/evidence** test_phase11_corrections.py; relative-reminder.log

**Remaining** Full hands-free trigger separate.

## A10 — Email draft user workflow unavailable (P1)

**Status:** PARTIALLY FIXED.

**Original/root cause:** Confirmed natural draft refusal on local model. Generic MCP extension supports peers, but no configured real email account or standalone draft template/provider.

**Correction** Local deterministic email draft for explicit drafting requests with recipient/topic placeholders; actual text draft produced and no send.

**Files:** intents.py

**Regression/evidence** test_phase11_corrections.py; live-agent.jsonl

**Remaining** External sandbox email account/peer unavailable; test draft ID and separate send approval when configured.

## A11 — Conversation continuity failed on target model (P1)

**Phase 13** — No live model score. Qwen discovery passed but available RAM was insufficient.

**Phase 12 observation** — Scoped document selection, explicit session labels and prior-message recall survived controlled tests. Open-ended Qwen continuity awaits sufficient memory. See pdf.log, dataset.log and budget.log.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Observed history persists (four messages) but model replied OK to code-word recall. Root cause may be prompt/context or small-model behavior; no diagnosis beyond observation.

**Correction** Explicit scoped session facts retrieved deterministically, revised model prompt for source grounding and episode excerpts; same-session code word now recalled.

**Files:** agent.py

**Regression/evidence** continuity.log; test_phase11_corrections.py

**Remaining** General open-ended target-model continuity and long context still require broader evaluation.

## A12 — GTK/XDG launch and folder open report uncertain failure (P1)

**Phase 13** — desktop.log confirms folder launcher acceptance only. File manager identity remains open.

**Phase 12 observation** — desktop.log exposes ShowFolders without observable location state. Window identity still needs an independent observation.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Confirmed actual fixture window launched yet dispatcher reported failed after ~5 s. The helper uses Popen pipes and communicate timeout; inherited pipe lifetime is suspected, not independently proven. Folder request also returned uncertain and no controlled folder title observed.

**Correction** Launch using DEVNULL rather than inherited output pipes. Real GTK launch returned 312ms and fixture visible; folder launcher accepted 584ms.

**Files:** linux.py

**Regression/evidence** linux-final.jsonl

**Remaining** Actual file-manager window identity not proven; stronger platform observation needed.

## A13 — AT-SPI text read and enter-text verification fail (P1)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed GI introspection: Atspi.Accessible.get_text(self) returns Atspi.Text, but bridge calls node.get_text(0,n). Text actually changed and button observed value, yet write verification failed; direct read failed.

**Correction** Invoke static Atspi.Text.get_text to avoid GI Accessible getter collision. Actual GTK text entry verified/read correct string and click observed.

**Files:** atspi_bridge.py

**Regression/evidence** linux-final.jsonl

**Remaining** Other complex controls and application switching distinct.

## A14 — Window-switch action unavailable on actual Wayland (P1)

**Status:** BLOCKED.

**Original/root cause:** Confirmed fixture frame grab_focus returned false. Wayland compositor activation constraints and chosen AT-SPI role are possible causes.

**Correction** Actual fixture frame activation still refused; no supported native Wayland window activation portal on target.

**Files:** linux.py; atspi_bridge.py

**Regression/evidence** linux-final.jsonl

**Remaining** Compositor-supported window switching integration or explicit manual switch.

## A15 — Wayland clipboard utilities unavailable (P2)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed wl-copy and wl-paste absent. Copy returned uncertain generic failure. Clipboard read/paste not run to avoid touching personal clipboard.

**Correction** User-local authenticated apt-extracted wl-copy/wl-paste, private helper path, bounded copy and readback. User approved replacing clipboard; real read and paste verified.

**Files:** linux.py; desktop_commands.py

**Regression/evidence** clipboard.log; doctor.json

**Remaining** X11 xclip remains optional; real Wayland path works.

## A16 — Global shortcut unavailable on Pantheon Wayland; X11 Qt plugin blocked (P1)

**Phase 13** — Manual activation and in-process emergency command work. No compositor shortcut change.

**Phase 12 observation** — desktop.log shows a notification portal and no GlobalShortcuts interface. Keep the working XWayland backend and manual controls.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Confirmed status says unsupported/denied; installed Pantheon/GTK portal descriptors lack GlobalShortcuts. XWayland xcb attempt exit 134 due missing xcb-cursor0/libxcb-cursor0. Native X11 login unavailable.

**Correction** Nonprivileged extracted xcb-cursor dependency enables XWayland rendering. Doctor reports backend. GlobalShortcuts portal unavailable. Explicit xcb and X11 auto selection now include the local cursor library. Both auto and explicit Qt initialized under XWayland.

**Files:** desktop_commands.py; config.py; desktop.py

**Regression/evidence** xwayland-focus.log; cli-results.jsonl; doctor.json; resume-xcb.log and resume-targeted.log

**Remaining** Configure Pantheon Keyboard custom commands manually; test both chords; actual X11 login absent.

## A17 — CSV generation unimplemented (P2)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed. Suffix branch accepts txt, md, docx, xlsx and pdf only. CSV ingestion is supported.

**Correction** CSV native generation via csv.writer; quotes/newlines parsed and formula prefixes neutralized.

**Files:** documents.py

**Regression/evidence** test_phase11_corrections.py; core-results.jsonl

**Remaining** No remaining CSV issue observed.

## A18 — Duplicate detection bypassed by memory update (P2)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed. update directly sets normalized value without dedup check; identical content exists in two rows after update.

**Correction** Transactional update conflict guard on normalized active memory. Duplicate create behavior preserved.

**Files:** memory.py

**Regression/evidence** test_phase11_corrections.py; core-results.jsonl

**Remaining** Existing duplicate records are not silently deleted.

## A19 — Physical placement, focus target coverage and screen behavior incomplete (P2)

**Phase 13** — XWayland orb size confirmed. Retain earlier offscreen drag tests, physical mixed-DPI coverage open.

**Phase 12 observation** — qt.log confirms drag persistence and 54 logical pixels at three offscreen scales. One physical monitor was detected.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Qt geometry observed at [933,943] on 1920×1080, but compositor presentation position, physical drag, real cross-app focus, multi-monitor and fullscreen are unverified. Focus loss independently confirmed A03.

**Correction** Actual XWayland nonactivating orb rendered 54px and reported placement geometry; native fallback safe.

**Files:** desktop.py; desktop_commands.py

**Regression/evidence** gui-final.jsonl; orb-spoken-turn.log

**Remaining** Physical placement, real separate-app focus, multimonitor and DPI/fullscreen drag still require operator tests.

## A20 — Tray and desktop service integration partly tested (P2)

**Phase 12 observation** — desktop.log found no enabled balaji.service or StatusNotifierWatcher. No login settings were modified.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Actual daemon lifecycle and isolated config-file creation verified; physical tray click, enabled systemd login, and default-browser launcher not fully proven.

**Correction** Daemon startup/restart with xcb and isolated autostart/service file lifecycle; authenticated browser actual frontend.

**Files:** desktop_commands.py; cli.py; desktop.py; scripts/test_frontend.py

**Regression/evidence** cli-results.jsonl; react-test-final.log

**Remaining** Systemd at login, physical tray clicks and default browser launcher still unverified.

## A21 — Cancellation status and cleanup limitations (P2)

**Phase 13** — stop.log interrupted actual recognition without task creation and recovered. browser.log shows worker release. Actual generation interruption unavailable.

**Phase 12 observation** — Interruptible HTTP and a total deadline released stalled requests. browser-retry.log confirms socket closure, worker release and recovery. Generation termination remains open.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Confirmed workflow cancellation stopped later file effect but returned failure/failed while step cancelled. Browser cancellation acknowledged quickly but busy operation cleanup took seconds. Model server termination not independently confirmed.

**Correction** Workflow cancellation now returns cancelled and no next action; browser stream checks token; actual Piper interruption/recovery.

**Files:** workflows.py; browser.py; voice_session.py

**Regression/evidence** workflow-cancel.log; peer-final.jsonl; piper-cancel.log

**Remaining** Slow server without response can hold browser worker until bounded timeout; model server termination unconfirmed.

## A22 — Verified generative inference in disconnected namespace blocked (P2)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed correct fail-closed guard: copied local manifest digest 6f76… differs from reviewed 7df6… reported by existing service. Offline namespace embedding and deterministic memory work; generation inside namespace did not run. Origin of differing stored manifest not established.

**Correction** Fetched only reviewed manifest metadata, SHA256 matches catalog, independently verified every existing blob, isolated copies and real Ollama in namespace no external route. Actual retry completed and recovered after cancel.

**Files:** installer.py (existing); inference.py (existing)

**Regression/evidence** offline-manifest.log; namespace-live-retry.json; namespace-retry.log

**Remaining** No change to existing service manifests; separate runner RSS not observed.

## A23 — Model runtime and extended stress measurements incomplete (P2)

**Phase 13** — Measured speech, Qt and Chromium trees. Isolated server measured without a loaded model. See PHASE13_RESOURCE_OPTIMIZATION_REPORT.md.

**Phase 12 observation** — stress.log, browser-retry.log, piper.log and whisper.log measure bounded operations. live.log shows safe admission refusal. Long soak and runner sampling remain open.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Actual host service runner RSS unavailable (separate OS account); idle listener absent; repeated native operations and cancellation measured, long-running/repeated voice and full concurrency/peak aggregate still unverified.

**Correction** Comparable core benchmark, actual browser/Qt memory and cancellation, real namespace LLM measurement. Measured active local command CPU over 25 samples.

**Files:** scripts/benchmark_master.py; browser.py; desktop.py

**Regression/evidence** benchmark-master.json; peer-final.jsonl; cli-results.jsonl; namespace-live-retry.json; resume-cpu.log

**Remaining** Aggregate model runner RSS, provider CPU and extended soak remain open. Physical wake stress deferred.

## A24 — Ruff formatting check fails and standalone React test command absent (P3)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed ruff format --check . exit 1 with 87 files needing formatting; React scripts only dev/build/preview, actual UI verified by external harness.

**Correction** Repository Ruff formatted, lint and mypy green; added actual npm browser smoke test and explicit existing executable override.

**Files:** frontend/package.json; frontend/vite.config.js; scripts/test_frontend.py; formatted Python

**Regression/evidence** format.log; ruff.log; mypy.log; react-test-final.log

**Remaining** CI browser install must be provisioned on future hosts.

## A25 — External productivity providers not configured (P2)

**Status:** BLOCKED.

**Original/root cause:** No audit sandbox email, calendar, messaging or GitHub peer/account credentials supplied. Generic local stdio MCP and TLS protocol fixture work.

**Correction** Local email draft implemented; generic real stdio MCP and controlled TLS fixtures retained.

**Files:** intents.py; existing MCP modules

**Regression/evidence** live-agent.jsonl; peer-final.jsonl

**Remaining** No sandbox external credentials/accounts; configure exact authorized peers and inspect provider IDs.

## A26 — Real remote credential store and malicious peer end-to-end not verified (P2)

**Phase 12 observation** — dataset.log verifies containment of an instruction returned by a local stdio peer. Remote authentication and keyring remain outstanding.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Real local stdio and offline remote denial verified. Existing TLS test uses real local TLS but injected test credential and TLS trust; secure-store lifecycle and actual remote peer not tested. Model-driven malicious response fixture uses monkeypatch.

**Correction** Real local peer auth/denial, protocol, cancellation and lifecycle verified. Existing TLS fixture uses injected trust/token.

**Files:** mcp modules (existing)

**Regression/evidence** peer-final.jsonl; pytest.log

**Remaining** Real external secure keyring and hostile peer end-to-end unavailable without sandbox configuration.

## A27 — Context, provider timeouts, and recovery limited to controlled protocol tests (P2)

**Phase 13** — live.log shows isolated restart and safe refusal. orb-recovery.log shows spoken unavailable-provider response. Mid-generation recovery still open.

**Phase 12 observation** — live.log shows an actual isolated provider restart. A separate TCP fixture exited midstream, then recovered on the same port. Qwen could not be admitted.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Existing context/timeout tests pass using controlled protocol fixtures and substituted resource or time bounds; real long-context truncation and actual Ollama crash/restart not observed.

**Correction** Actual namespace generation, real model cancellation/recovery, controlled context/timeout tests remain green.

**Files:** agent.py; existing context/transport

**Regression/evidence** namespace-live-retry.json; pytest.log

**Remaining** resume-outage.log confirms isolated Ollama kill, ServiceUnavailable, offline time, restart and rediscovery with one saved memory. Mid-generation crash and extended context still untested.

## A28 — General browser observe/verification incomplete (P2)

**Phase 12 observation** — browser-retry.log verified controlled navigation recovery. Page-only operations require an existing browser. Interactive authentication remains open.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Actual click, download, upload, screenshot and tabs tested by independent observable evidence, but most native verifiers return None. Browser instructions/complex login multi-origin and dedicated persistent session restart not independently verified.

**Correction** Added verified download/screenshot digest, tab state, close, upload selection and before/after observed DOM change. Real fixture passed. Verified cookie persistence across independent Chromium processes.

**Files:** browser.py

**Regression/evidence** peer-final.jsonl; test_productivity.py; resume-browser.log

**Remaining** SSO and CAPTCHA require sandbox interaction. Clicks without an observable result remain unverified.

## A29 — Memory expiry and source provenance coverage incomplete (P2)

**Phase 13** — Synthetic approved memory write and recall worked in orb-offscreen.log. Model-grounded answers pending.

**Phase 12 observation** — dataset.log controlled retrieval and answer checks passed 9/9 each. Recall is lexical with selected aliases. Automatic model grounding remains unmeasured.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Creation dedup, update/delete/export, real embeddings and automatic recall observed. User-visible expiry elapsed test, episodic auto-injection, and unique source paths for same name not independently validated. Citations show filename/page/chunk only.

**Correction** Unique path citations, expiry and duplicate handling, episode refs included, sensitive existing index filtering. Verified real expiry and purge. Replaced capped list scans with exact ID verification after memory mutations.

**Files:** rag.py; memory.py; storage.py; agent.py

**Regression/evidence** test_phase11_corrections.py; core-results.jsonl; embedding.log; resume-targeted.log

**Remaining** Measure automatic episodic answers with the actual admitted model and labeled prior episodes.

## A30 — Voice error recovery, noise and barge-in acceptance incomplete (P2)

**Phase 13** — 56 Piper commands, nine noisy. Human and Indian English accents unmeasured. See PHASE13_ENGLISH_SPEECH_REPORT.md.

**Phase 12 observation** — whisper.log adds a synthetic English substitution to the earlier successful sample. Check representative human English and noise recovery.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Real microphone frame capture, actual English synthetic sample, silent playback interruption and invalid capture rejection verified. Physical human speech WER, headset barge-in, self-trigger prevention, real TTS output/recovery and background-noise robustness unverified because voice/wake weights missing.

**Correction** Actual Piper synthesis/play/cancel/recovery, physical microphone capture, English Whisper and missing-voice result fallback.

**Files:** voice.py; voice_session.py; setup.py; desktop.py

**Regression/evidence** voice-provisioned.log; piper-cancel.log; voice-results.jsonl

**Remaining** Human labeled noise, self-trigger and physical wake barge-in blocked by dataset.

## A31 — Dependency installation, documentation and public release boundary (P2)

**Status:** PARTIALLY FIXED.

**Original/root cause:** Clean repo and full wheel install, setup and pip check passed. X11 dependency absent, public package not published/verified, physical speech models and target service require separate setup. Architecture diagram still labels implemented Linux providers as future.

**Correction** Actual clean wheel install, setup, documentation of assets/dependencies, user-local provisioning; actual package release prohibited.

**Files:** README.md; docs/desktop-assistant.md; docs/speech.md; pyproject.toml; cli.py

**Regression/evidence** install-wheel.log; twine.log; setup-session.log

**Remaining** No public publication; external peer and physical acceptance prerequisite.

## A32 — Natural Excel request exports existing tasks, does not create requested five tasks (P2)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Confirmed with five preseeded pending tasks the file had five entries; exact request in a fresh empty task database produced only header (0 data rows). Code exports all saved tasks.

**Correction** Explicit numbered daily-task request now produces that number of generic suggested task rows, even empty task DB, preserving /tasks-xlsx export.

**Files:** intents.py; documents.py

**Regression/evidence** test_phase11_corrections.py

**Remaining** Physical spoken scenario still blocked.

## A33 — Actual model-driven tool planner unreliable and bounded tests limited (P2)

**Phase 13** — 48/56 expected routes on synthetic transcripts. No real-model planning claim. New cases include ambiguous editor, title, PDF and workbook.

**Phase 12 observation** — Seven deterministic commands passed. Conditional selection, one broader filename retry, verified export and bounded model proposals are tested. Real model planning unavailable.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Real direct native and MCP routing work. Actual time/memory/reminder prompts fall to small model and fail; mock-based duplicate/recursive/planner tests cannot prove natural execution.

**Correction** Paraphrased time/RAM/memory/reminder and email draft route without relying on model; verified direct tool execution and session label recall.

**Files:** intents.py; agent.py; dispatcher.py

**Regression/evidence** live-agent.jsonl; continuity.log; test_phase11_corrections.py

**Remaining** Broader model-driven planning and hostile tool responses remain bounded but not universally verified.

## A34 — Reminder background workflow robustness beyond happy path (P2)

**Phase 12 observation** — Two-step scheduled reads completed in a separate process. Revocation blocked the next run. Physical login remains outstanding.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Actual two-minute reminder and due/recurrence/cancel tests passed, missed policy controlled clock passed. Crash recovery, timezone/DST and actual scheduled multi-step workflow with live permissions not fully exercised.

**Correction** Actual relative reminder notification, controlled automatic scheduled write denied, recovery uncertain and DST wall time checked. Verified a real process exit during notification and uncertain recovery without replay. Replaced capped reminder verification with an ID and title lookup.

**Files:** scheduler.py; workflows.py

**Regression/evidence** relative-reminder.log; test_phase11_corrections.py; resume-targeted.log

**Remaining** Test a scheduled multi-step workflow across user login and permission revocation with an isolated desktop session.

## A35 — Security validation scope gaps beyond tested controls (P2)

**Phase 13** — Uncertain audio stops before dispatch. Trusted confirmation remains necessary. Broader model assurance pending.

**Phase 12 observation** — pdf.log, dataset.log and browser-retry.log show controlled untrusted content stayed data. Live adversarial model behavior remains untested.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Many controlled fixtures pass (auth, schema, path, approval, injection single case). Real untrusted browser content model loop, recursive/malformed malicious remote, multi-user OS sandbox and already-completed external side effects not comprehensively verified.

**Correction** Actual authenticated upload security, scope path checks, model/document injection sample, permissions and redaction reverified.

**Files:** server.py; rag.py; dispatcher.py; browser.py

**Regression/evidence** api-results.jsonl; peer-final.jsonl; pytest.log

**Remaining** Malicious remote browser/model/peer coverage limited; no OS sandbox or external write assurance.

## A36 — Scenario 12 and voice-first interaction acceptance incomplete (P2)

**Phase 13** — Controlled ALSA input and file playback covered actual manual activation on XWayland and additional offscreen turns. Human verification incomplete.

**Status:** PARTIALLY FIXED.

**Original/root cause:** Text-driven actual GUI task created and hidden, model/voice wake and spoken result unverified. Focus failure A03. Cancellation/layout/state screenshots show widget visuals, not complete wake scenario.

**Correction** Actual XWayland text input to spoken time, orb appears retains focus and hides; actual GUI approval creates task and speaks.

**Files:** desktop.py; voice_session.py; intents.py

**Regression/evidence** orb-spoken-turn.log; gui-final.jsonl

**Remaining** Wake calibration postponed; full 20-step spoken product acceptance pending.

## A37 — Other operational diagnostics and measurement scope (P3)

**Status:** FIXED AND VERIFIED.

**Original/root cause:** Hardware report and CLI passed; status omits desktop running status (doctor provides it), actual battery changes, global device diagnostics and idle CPU samples limited.

**Correction** Desktop state in status, diagnostics expose xcb/clipboard helpers and selected backend; scheduler retry logs actionable generic error.

**Files:** cli.py; desktop_commands.py; scheduler.py

**Regression/evidence** doctor.json; cli-results.jsonl

**Remaining** Extended measurement gaps tracked under A23.
