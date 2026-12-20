# Failed, incomplete, blocked and unverified functionality

The issues below contain confirmed defects, dependency gaps and unverified acceptance conditions. Each affected matrix requirement is identified with its individual expected behavior, status, execution result and evidence. Severity is release impact, including blocked acceptance gates. There are no passing requirements in this report. No product fixes were made.

## A01 — Credential-like document content indexed through dashboard upload (P1)

**Phase 9.** Affected statuses: FAIL, PARTIAL.

**Relevant files and symbols.** src/balaji/server.py; src/balaji/rag.py; src/balaji/capabilities/memory.py — upload; ingest_bytes; sync.

**Root cause / evidence assessment.** Confirmed. The upload endpoint calls ingest_bytes directly. The approved-directory sync has a SECRET_RE check; ingest_bytes does not. The synthetic key was returned in search and stored in local history. No external disclosure observed.

**Reproduction.** Authenticate in isolated BALAJI_HOME; upload credential-sample.txt containing a synthetic api key using POST /api/documents/upload, then /search SYNTHETIC_QA_NOT_REAL_abcdef12345.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P03-23 | Secret redaction | PARTIAL | yes | Audit API excludes synthetic key, document upload/search stores and returns credential-like text |
| P09-09 | Credential leakage | FAIL | yes | api_secret_upload_exclusion upload 200 and synthetic credential returned by search |
| P09-20 | Secrets redacted from logs | PARTIAL | yes | Actual audit no synthetic key; credential exposed in retrieval/history, direct upload policy fails |


**Recommended fix.** Apply unified credential screening and bounded approved ingestion policy to every ingestion path; redact or reject secret material and prevent history retention.

**Suggested regression.** Upload known fake credential markers via every ingestion path, assert no chunk, search result, conversation or audit contains them.

## A02 — Direct ingestion path outside audited tool dispatcher (P1)

**Phase 3.** Affected statuses: FAIL.

**Relevant files and symbols.** src/balaji/server.py; src/balaji/rag.py — upload; ingest_bytes.

**Root cause / evidence assessment.** Confirmed by code and real endpoint invocation. Authenticated upload persists through storage directly without shared dispatcher execution, permissions or tool execution audit. Owner auth still applies.

**Reproduction.** Inspect POST /api/documents/upload; upload a harmless file and compare execution/audit events with dispatcher-driven indexing.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P03-24 | No execution path bypasses central permissions | FAIL | yes | server.upload calls rag.ingest_bytes directly; authenticated upload changes database without tool lifecycle |
| P09-05 | Permission bypass | FAIL | yes | Direct authenticated doc upload outside dispatcher and credential exclusion failed |


**Recommended fix.** Represent upload/ingestion as a registered capability with bounded content, explicit user-source consent and audit lifecycle; preserve browser upload workflow.

**Suggested regression.** Deny ingestion capability, attempt upload, assert no new documents or chunks and a denial audit entry.

## A03 — Wayland orb steals keyboard focus (P1)

**Phase 8.** Affected statuses: FAIL.

**Relevant files and symbols.** src/balaji/desktop.py — Orb.__init__; Orb.set_state; Orb.position.

**Root cause / evidence assessment.** Confirmed. In native Qt Wayland session, active scratch line edit lost focus and orb became active despite WindowDoesNotAcceptFocus and WA_ShowWithoutActivating. Exact compositor protocol cause requires investigation.

**Reproduction.** Run the GUI audit with QT_QPA_PLATFORM=wayland, focus scratch QLineEdit, show the listening orb and inspect isActiveWindow/focusWidget before and after.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P08-05 | Active application keyboard focus retained | FAIL | yes | gui-results focus_retention before active=true/text focus=true, after false/false, orb active true |
| P08-21 | No unintended focus stealing | FAIL | yes | Actual Wayland orb became active, scratch line edit lost focus |
| P08-49 | S12 use assistant with another active application | FAIL | yes | Real scratch active line edit lost focus when native orb appeared; no full dashboard launched |


**Recommended fix.** Use compositor-supported nonactivating surface or compatible platform adapter; enforce focus retention and defer activation-only fallback.

**Suggested regression.** On Pantheon Wayland focus an independent test app, activate orb repeatedly and type a marker which must remain in the app.

## A04 — No installed/reviewed Hey Balaji wake model or phrase dataset (P1)

**Phase 6.** Affected statuses: BLOCKED.

**Relevant files and symbols.** src/balaji/voice_session.py; src/balaji/wake_model.py; scripts/train_wakeword.py — WakeDetector; wait_for_wake; train.

**Root cause / evidence assessment.** Confirmed dependency gap. NPZ/ONNX mechanism exists, but no trained model or positive/negative held-out phrase recordings available. The real unconfigured session returns an error.

**Reproduction.** Run balaji voice --hands-free on fresh setup; observe configure-model error.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P06-03 | Wake-word detection | BLOCKED | yes | WakeDetector unconfigured error, no trained phrase dataset or weights |
| P06-04 | Hey Balaji activation | BLOCKED | yes | No trained target phrase model; real session error |
| P06-05 | Standalone Balaji activation when configured | BLOCKED | no | No separately evaluated model |
| P06-21 | Wake detection latency | BLOCKED | no | No trained phrase model |
| P06-22 | False activation rate | BLOCKED | no | No genuine labeled positive/negative clips |
| P06-23 | Missed activation rate | BLOCKED | no | No genuine labeled positive/negative clips |
| P08-01 | Wake causes small circular orb | BLOCKED | no | No trained actual phrase model; manually rendered real Wayland orb states |
| P08-06 | Listen to user after activation | BLOCKED | no | Actual physical frame capture separately passed; trained wake model absent |
| P09-29 | Idle wake listener RAM | BLOCKED | no | No trained wake model, listener not enabled |
| P09-36 | Wake activation latency | BLOCKED | no | No trained phrase model |
| P09-45 | Repeated voice activation stress | BLOCKED | no | No trained wake model or Piper voice |


**Recommended fix.** Train or provision licensed target phrase model, install feature assets, measure held-out FAR/FRR and latency; configure standalone phrase only with its own evaluated model.

**Suggested regression.** Speaker-disjoint dataset and continuous real-room negative recordings; verify activation, nonactivation and reset after speech.

## A05 — Piper voice weights missing (P1)

**Phase 6.** Affected statuses: BLOCKED, PARTIAL.

**Relevant files and symbols.** src/balaji/voice.py; src/balaji/setup.py — synthesize; speak; voice_readiness.

**Root cause / evidence assessment.** Confirmed dependency gap. Piper Python package installed in clean full wheel environment, voice model and configuration missing. Desktop task executes then transitions speaking → error.

**Reproduction.** balaji voice --say "Balaji audit output test" in clean data directory; Piper voice files missing.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P06-02 | Actual speaker output | BLOCKED | no | Audio device present and silent playback cancel passed; no Piper model to verify spoken sound |
| P06-06 | Push-to-talk | PARTIAL | yes | Real ALSA capture verified, full spoken request/response blocked by Piper |
| P06-12 | Local text-to-speech | BLOCKED | yes | tts_piper attempted missing voice .onnx/.json |
| P06-13 | Audio playback | PARTIAL | yes | Actual aplay silent WAV process started/cancelled; audible quality unverified |
| P06-20 | Recovery after audio output failure | BLOCKED | no | Piper absent prevents actual recovery test |
| P06-26 | Text-to-speech latency | BLOCKED | no | Missing Piper voice |
| P08-09 | Speak or present actual result | PARTIAL | yes | GUI task result persisted, speaking transitioned error missing voice |
| P09-42 | TTS startup latency | BLOCKED | no | No approved Piper voice weights |


**Recommended fix.** Provide opt-in reviewed voice provisioning and clear non-speech result fallback; validate model/config before enabling voice.

**Suggested regression.** Install approved Piper model and synthesize known text, parse WAV, play through actual speaker, interrupt and test recovery.

## A07 — Natural time request returns unrelated model output (P1)

**Phase 2.** Affected statuses: FAIL.

**Relevant files and symbols.** src/balaji/intents.py; src/balaji/agent.py; src/balaji/mcp/dispatcher.py — route; _ask; schemas.

**Root cause / evidence assessment.** Confirmed. Exact normalized phrase what is the current time is absent from deterministic aliases, and actual qwen3:0.6b produced an unrelated citation without executing tool.

**Reproduction.** In real installed-model session ask "what is the current time?" and compare to system clock and tool history.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P06-28 | S01 spoken current time with orb/dismissal | FAIL | yes | live_agent actual phrase produced unrelated citation, physical wake/TTS blocked; /time works |


**Recommended fix.** Add robust local intent handling for time paraphrases and validate tool result grounding for deterministic intents.

**Suggested regression.** Repeat time paraphrases with Ollama up and down; every answer must match local clock.

## A08 — Natural-language memory creation fails (P1)

**Phase 5.** Affected statuses: FAIL.

**Relevant files and symbols.** src/balaji/intents.py; src/balaji/agent.py — route; _ask.

**Root cause / evidence assessment.** Confirmed. Only /remember explicitly matches deterministic memory write; actual local model claimed no provided function can remember a fact. Explicit memory tools work.

**Reproduction.** Ask "remember that my favorite programming language is Python" using actual qwen3:0.6b and check notes after restart.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P05-32 | S04 remember Python across restart then delete | FAIL | yes | Exact natural phrase refused and saved no note; explicit memory CRUD/restart/delete succeed |


**Recommended fix.** Route common remember-that statements to exact central permission flow and validate persistent note.

**Suggested regression.** Natural phrase produces approval, creates exactly one note, restart retrieves it, then deletion removes it.

## A09 — Relative reminder natural language fails (P1)

**Phase 8.** Affected statuses: FAIL.

**Relevant files and symbols.** src/balaji/scheduler.py; src/balaji/intents.py — natural_reminder; route.

**Root cause / evidence assessment.** Confirmed. Parser accepts today/tomorrow at a clock time only; exact in-two-minutes phrase falls to model which refused it. Explicit ISO scheduled job really triggered.

**Reproduction.** Ask "remind me in two minutes to study" with actual model and inspect pending approvals and jobs.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P08-48 | S08 remind me in two minutes to study | FAIL | yes | Exact natural phrase refused; explicit CLI scheduled job triggered at 15:22:03 and service history completed |


**Recommended fix.** Parse bounded relative durations with timezone-aware clock arithmetic and exact approval preview.

**Suggested regression.** Request two-minute reminder, approve, observe one real occurrence at due time and history.

## A10 — Email draft user workflow unavailable (P1)

**Phase 7.** Affected statuses: FAIL.

**Relevant files and symbols.** src/balaji/agent.py; src/balaji/mcp/registry.py; src/balaji/mcp/router.py — _ask; registrations; execute.

**Root cause / evidence assessment.** Confirmed natural draft refusal on local model. Generic MCP extension supports peers, but no configured real email account or standalone draft template/provider.

**Reproduction.** Ask "prepare an email thanking a colleague for the test meeting. Do not send it." No draft produced.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P07-31 | S09 prepare an email without sending | FAIL | yes | Actual model refused draft; no sandbox configured, no external communication |


**Recommended fix.** Add local draft workflow and optional authorized email MCP draft adapter with explicit send gate.

**Suggested regression.** Generate local draft, then use sandbox account to create draft only; verify provider draft ID and no send.

## A11 — Conversation continuity failed on target model (P1)

**Phase 2.** Affected statuses: FAIL, PARTIAL.

**Relevant files and symbols.** src/balaji/agent.py; src/balaji/context_budget.py; src/balaji/storage.py — _ask; budget_messages; history.

**Root cause / evidence assessment.** Observed history persists (four messages) but model replied OK to code-word recall. Root cause may be prompt/context or small-model behavior; no diagnosis beyond observation.

**Reproduction.** Two turns in same actual session: state code word sunflower, then ask what it was.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P02-08 | Conversation continuity | FAIL | yes | live_conversation_continuity second reply OK despite code word sunflower |
| P05-01 | Short term memory | FAIL | yes | live_conversation_continuity failed despite persisted history |
| P05-03 | Working memory interaction context | PARTIAL | yes | Agent retains actual approval and turn state; natural live history recall failed |


**Recommended fix.** Tune prompt/schema budgets and add explicit short-term recall evaluation on supported models; report model limitations.

**Suggested regression.** Test multiple speaker-disjoint short conversations, compare retrieved facts to ground truth and inspect context sent.

## A12 — GTK/XDG launch and folder open report uncertain failure (P1)

**Phase 4.** Affected statuses: FAIL, PARTIAL.

**Relevant files and symbols.** src/balaji/capabilities/linux.py; src/balaji/mcp/lifecycle.py — command; launch; open_folder; run_native.

**Root cause / evidence assessment.** Confirmed actual fixture window launched yet dispatcher reported failed after ~5 s. The helper uses Popen pipes and communicate timeout; inherited pipe lifetime is suspected, not independently proven. Folder request also returned uncertain and no controlled folder title observed.

**Reproduction.** Register scratch .desktop entry in isolated XDG_DATA_HOME; invoke launch and observe fixture PID/AT-SPI window; open scratch directory.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P04-02 | Open an installed application | PARTIAL | yes | actual_xdg_launch_fixture reports failed after 5.14 s yet AT-SPI fixture exists; VS Code launch accepted but already running |
| P04-03 | Open a folder | FAIL | yes | folder_open_request unknown failed; folder-observation.log no scratch title |
| P04-25 | S02 spoken open VS Code | PARTIAL | yes | Actual natural open VS Code command accepted and 15 code processes before/after; requested app already running; new launch and wake unproven |


**Recommended fix.** Separate launch acknowledgement from child stdio lifetime, handle timeout honestly and verify observed application/window identity.

**Suggested regression.** Launch new single and reused applications, open temporary folder, check observed window and no timeout/child leaks.

## A13 — AT-SPI text read and enter-text verification fail (P1)

**Phase 4.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/capabilities/atspi_bridge.py; src/balaji/capabilities/linux.py — run read branch; accessibility.

**Root cause / evidence assessment.** Confirmed GI introspection: Atspi.Accessible.get_text(self) returns Atspi.Text, but bridge calls node.get_text(0,n). Text actually changed and button observed value, yet write verification failed; direct read failed.

**Reproduction.** Launch GTK audit fixture with named entry, enter synthetic text, then read; inspect GI signature via /usr/bin/python3.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P04-06 | Read accessible UI elements | PARTIAL | yes | AT-SPI discovery returns role/name; actual entry read fails |
| P04-08 | Enter text | PARTIAL | yes | Entry changed (button marker) but dispatcher verification_failed |


**Recommended fix.** Use proper Atspi.Text interface and verify readback; keep exact target binding.

**Suggested regression.** Controlled GTK and Qt entries, unicode text, exact readback, failed/sensitive target denial.

## A14 — Window-switch action unavailable on actual Wayland (P1)

**Phase 4.** Affected statuses: FAIL, PARTIAL.

**Relevant files and symbols.** src/balaji/capabilities/atspi_bridge.py; src/balaji/capabilities/linux.py — run focus; switch_window.

**Root cause / evidence assessment.** Confirmed fixture frame grab_focus returned false. Wayland compositor activation constraints and chosen AT-SPI role are possible causes.

**Reproduction.** Inspect fixture frame and invoke linux__switch_window with exact id/name.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P04-05 | Switch between applications | FAIL | yes | atspi_focus accepted=false |
| P04-24 | Wayland operations | PARTIAL | yes | Real AT-SPI and window/clipboard failures plus focus discrepancy, click works |


**Recommended fix.** Use supported compositor/portal activation method or explicitly return capability limitation.

**Suggested regression.** Two controlled windows, verify active surface/focus changes only on requested switch.

## A16 — Global shortcut unavailable on Pantheon Wayland; X11 Qt plugin blocked (P1)

**Phase 8.** Affected statuses: BLOCKED.

**Relevant files and symbols.** src/balaji/shortcuts.py; src/balaji/desktop.py — start; portal; x11; run.

**Root cause / evidence assessment.** Confirmed status says unsupported/denied; installed Pantheon/GTK portal descriptors lack GlobalShortcuts. XWayland xcb attempt exit 134 due missing xcb-cursor0/libxcb-cursor0. Native X11 login unavailable.

**Reproduction.** Start actual Wayland daemon and inspect private IPC status; QT_QPA_PLATFORM=xcb with wheel raises plugin error.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P04-23 | X11 separate environment | BLOCKED | no | gui-xcb.log exit 134 missing libxcb-cursor0; native X11 login absent |
| P08-33 | Ctrl Alt Space global shortcut | BLOCKED | no | Actual Wayland daemon reports global shortcuts unsupported/denied |
| P08-34 | Ctrl Alt X global shortcut | BLOCKED | no | Same backend unavailable; stop-task IPC fallback verified |


**Recommended fix.** Document/install platform dependencies with consent and support compositor-specific shortcut fallback; expose working emergency stop.

**Suggested regression.** Real X11 and Wayland sessions, test both default chords, conflict detection and permission denied fallback.

## A06 — Multilingual Whisper weights unavailable (P2)

**Phase 6.** Affected statuses: BLOCKED.

**Relevant files and symbols.** src/balaji/voice.py — transcribe.

**Root cause / evidence assessment.** Confirmed selected tiny.en model rejects hi/mr/auto. English actual inference works.

**Reproduction.** Configure --language hi and invoke transcribe with existing English-only model.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P06-10 | Hindi transcription | BLOCKED | yes | hindi_model English-only selected error |
| P06-11 | Marathi transcription | BLOCKED | no | Compatible multilingual weights absent |


**Recommended fix.** Offer compatible reviewed multilingual weights with hardware admission and explicit download consent.

**Suggested regression.** Labeled Hindi, Marathi and language-auto clips with measured WER and latency.

## A15 — Wayland clipboard utilities unavailable (P2)

**Phase 4.** Affected statuses: BLOCKED.

**Relevant files and symbols.** src/balaji/capabilities/linux.py — clipboard; paste; command.

**Root cause / evidence assessment.** Confirmed wl-copy and wl-paste absent. Copy returned uncertain generic failure. Clipboard read/paste not run to avoid touching personal clipboard.

**Reproduction.** command -v wl-copy wl-paste; invoke copy_text with synthetic text in current Wayland session.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P04-09 | Read permitted clipboard content | BLOCKED | no | wl-paste absent, no personal clipboard read |
| P04-10 | Copy authorized clipboard | BLOCKED | yes | copy_text called with synthetic content; missing wl-copy returned unknown failure |
| P04-11 | Paste authorized content | BLOCKED | no | No wl-paste; readback also fails |


**Recommended fix.** Expose missing dependency in doctor, use supported portal/Qt clipboard backend and actionable errors.

**Suggested regression.** Install helper with consent; put synthetic marker, read and paste into controlled entry, restore clipboard.

## A17 — CSV generation unimplemented (P2)

**Phase 7.** Affected statuses: NOT IMPLEMENTED.

**Relevant files and symbols.** src/balaji/capabilities/documents.py — generate.

**Root cause / evidence assessment.** Confirmed. Suffix branch accepts txt, md, docx, xlsx and pdf only. CSV ingestion is supported.

**Reproduction.** Invoke documents__generate path sample.csv; tool returns Choose .txt, .md, .docx, .xlsx or .pdf.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P07-18 | Create CSV | NOT IMPLEMENTED | yes | generate_csv tool rejected suffix; native branch absent |


**Recommended fix.** Implement CSV writer with explicit row schema, quote escaping and spreadsheet formula safety.

**Suggested regression.** Generate CSV and parse with csv.reader; test quotes, delimiters, newlines and dangerous formula strings.

## A18 — Duplicate detection bypassed by memory update (P2)

**Phase 5.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/capabilities/memory.py; src/balaji/storage.py — update; add_note.

**Root cause / evidence assessment.** Confirmed. update directly sets normalized value without dedup check; identical content exists in two rows after update.

**Reproduction.** Create Python and Lua preferences, update Lua to Python, query storage.notes("Python").

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P05-09 | Duplicate detection | PARTIAL | yes | Create dedup passed; extra-memory.log shows update created two identical notes |


**Recommended fix.** Make update dedup transactional and define merge/reject behavior; migrate duplicates safely.

**Suggested regression.** Concurrent create/update normalized duplicate, assert one canonical row or explicit conflict.

## A19 — Physical placement, focus target coverage and screen behavior incomplete (P2)

**Phase 8.** Affected statuses: NOT VERIFIED, PARTIAL.

**Relevant files and symbols.** src/balaji/desktop.py — Orb.position; mouseMoveEvent; mouseReleaseEvent.

**Root cause / evidence assessment.** Qt geometry observed at [933,943] on 1920×1080, but compositor presentation position, physical drag, real cross-app focus, multi-monitor and fullscreen are unverified. Focus loss independently confirmed A03.

**Reproduction.** Use visual checklist on actual desktop and additional monitors/scales.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P08-17 | Default position | PARTIAL | yes | Qt geometry [933,943] on 1920x1080; physical compositor placement not independently observed |
| P08-18 | Configurable position/drag | NOT VERIFIED | no | Settings position code exists, actual dragging/configuration untested |
| P08-19 | DPI scaling | NOT VERIFIED | no | One display report only; multiple scales untested |
| P08-20 | Multi monitor behavior | NOT VERIFIED | no | Single display tested only |
| P09-37 | Orb appearance latency | PARTIAL | yes | Show/event processing median 0.2583 ms p95 .4650, not physical compositor/voice latency |


**Recommended fix.** Test compositor-specific geometry, screen-change events, full-screen exclusion and nonactivating position.

**Suggested regression.** Two monitors with different DPI, move pointer/screen/dock, full-screen video and drag across displays.

## A20 — Tray and desktop service integration partly tested (P2)

**Phase 8.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/desktop.py; src/balaji/desktop_commands.py — Controller.populate_menu; autostart; service_file; dashboard.

**Root cause / evidence assessment.** Actual daemon lifecycle and isolated config-file creation verified; physical tray click, enabled systemd login, and default-browser launcher not fully proven.

**Reproduction.** Check system tray, enable isolated user service/login on test account, use balaji dashboard manually.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P08-36 | System tray integration | PARTIAL | yes | Real QSystemTrayIcon availability probe; actual interaction not exercised |
| P08-43 | Manual dashboard opening | PARTIAL | yes | Actual manual URL and dashboard API worked; balaji dashboard default opener not independently observed |
| P10-10 | Dashboard command | PARTIAL | yes | Wheel actual dashboard web and browser manually tested; default desktop opener unverified |


**Recommended fix.** Add platform-visible status and fallback; end-to-end startup/login process test, verify dashboard browser opens.

**Suggested regression.** Login/restart test session, confirm one daemon, tray actions and actual dashboard opening.

## A21 — Cancellation status and cleanup limitations (P2)

**Phase 9.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/workflows.py; src/balaji/capabilities/browser.py; src/balaji/benchmark.py — run; Browser.call; _cancellation_trial.

**Root cause / evidence assessment.** Confirmed workflow cancellation stopped later file effect but returned failure/failed while step cancelled. Browser cancellation acknowledged quickly but busy operation cleanup took seconds. Model server termination not independently confirmed.

**Reproduction.** Run auditpeer__wait workflow then cancel, assert next file absent; cancel slow local browser response.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P03-19 | Tool timeout | PARTIAL | yes | Real gio timeout failed uncertain; controlled tool deadline fixtures passed |
| P09-22 | Completed external actions reported accurately | PARTIAL | yes | MCP cancelled uncertain and browser cancellation status observed; externally completed real write not exercised; workflow cancellation status failed |
| P09-23 | S10 emergency cancellation long operation | PARTIAL | yes | Real MCP/agent/browser/playback cancellation and no next workflow file; global stop shortcut unsupported and workflow state mislabels cancellation |


**Recommended fix.** Propagate cancelled/uncertain states consistently, cooperatively interrupt network streaming, report actual effect and cleanup.

**Suggested regression.** Cancel each phase, verify no next step, status exact, bound cleanup and immediate recovery.

## A22 — Verified generative inference in disconnected namespace blocked (P2)

**Phase 2.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/inference.py; src/balaji/runtime.py; src/balaji/model_registry.py — local_model; model_verified.

**Root cause / evidence assessment.** Confirmed correct fail-closed guard: copied local manifest digest 6f76… differs from reviewed 7df6… reported by existing service. Offline namespace embedding and deterministic memory work; generation inside namespace did not run. Origin of differing stored manifest not established.

**Reproduction.** Run unshare -Urn with loopback only, isolated Ollama using copied manifests and blob symlinks, run benchmark.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P02-16 | Offline inference (no external network) | PARTIAL | yes | namespace.log loopback only, verified generation refused digest mismatch; actual nomic embedding succeeds; live model worked in app offline mode |
| P09-24 | S11 disconnected internet offline functionality | PARTIAL | yes | Actual no-route namespace deterministic/memory/embedding pass, generative verified digest blocked and voice TTS missing |


**Recommended fix.** Investigate existing Ollama manifest provenance and repeat with verified local model artifact. Preserve digest checks.

**Suggested regression.** Real model in isolated no-external-route namespace with verified manifest, streaming/cancellation and model RSS measurement.

## A23 — Model runtime and extended stress measurements incomplete (P2)

**Phase 9.** Affected statuses: NOT VERIFIED, PARTIAL.

**Relevant files and symbols.** src/balaji/benchmark.py; src/balaji/resource_manager.py; src/balaji/desktop.py — MemorySampler; workload; Controller.

**Root cause / evidence assessment.** Actual host service runner RSS unavailable (separate OS account); idle listener absent; repeated native operations and cancellation measured, long-running/repeated voice and full concurrency/peak aggregate still unverified.

**Reproduction.** Run namespace with verified local model and a trained wake listener; sample whole process tree; maintain soak log.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P02-14 | Resource cleanup | PARTIAL | yes | Process sampler runner RSS and server-side termination null; client recovery succeeds |
| P08-16 | Smooth lightweight animation | PARTIAL | yes | 29 timer ticks in one second; actual compositor FPS not captured |
| P09-30 | Total idle application RAM | PARTIAL | yes | Daemon measured 121.5 MB, no wake listener; model service counted separately incomplete |
| P09-31 | Peak inference RAM | PARTIAL | yes | live.json app peak 40,333,312 B; runner RSS unavailable, no aggregate peak |
| P09-35 | Active execution CPU usage | NOT VERIFIED | no | No sampled active execution CPU series |
| P09-44 | Resource cleanup after execution | PARTIAL | yes | Browser process tree empty; MCP closes and native recovery; separate Ollama server runner/idle residency unverified |
| P09-47 | Concurrent requests | PARTIAL | yes | Existing bounded-concurrency test fixture pass, actual independent real concurrency stress not measured |
| P09-49 | Long-running sessions | NOT VERIFIED | no | No extended real soak or leak trend |
| P09-53 | Memory leaks and orphan processes | PARTIAL | yes | Browser child count zero, 40 native RSS near steady; long soak and full separate Ollama inspection absent |


**Recommended fix.** Instrument accessible process-tree RSS/CPU and long-session bounded stress, account for shared memory.

**Suggested regression.** Soak with repeated wake/turn/cancel and concurrent tasks, assert no orphan processes or sustained RSS growth.

## A25 — External productivity providers not configured (P2)

**Phase 7.** Affected statuses: BLOCKED.

**Relevant files and symbols.** src/balaji/mcp/registry.py; src/balaji/mcp/client.py — registrations; secure_keyring; _remote_client.

**Root cause / evidence assessment.** No audit sandbox email, calendar, messaging or GitHub peer/account credentials supplied. Generic local stdio MCP and TLS protocol fixture work.

**Reproduction.** Configure a sandbox peer and secure keyring bearer token, explicitly approve exact registration and actions.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P07-19 | Email integration | BLOCKED | no | No actual sandbox peer/account, generic MCP only; draft failure A10 |
| P07-20 | Calendar integration | BLOCKED | no | No sandbox account/peer |
| P07-21 | Messaging integration | BLOCKED | no | No sandbox account/peer |
| P07-22 | GitHub integration | BLOCKED | no | No sandbox account/peer |


**Recommended fix.** Add provider-specific setup guides and test sandbox fixtures, retain confirmation for external mutations.

**Suggested regression.** Provider-side draft/event/message/issue read and dry-run mutation with verified external ID.

## A26 — Real remote credential store and malicious peer end-to-end not verified (P2)

**Phase 3.** Affected statuses: NOT VERIFIED, PARTIAL.

**Relevant files and symbols.** src/balaji/mcp/client.py; src/balaji/mcp/registry.py; src/balaji/mcp/dispatcher.py — _remote_client; secure_keyring; invoke.

**Root cause / evidence assessment.** Real local stdio and offline remote denial verified. Existing TLS test uses real local TLS but injected test credential and TLS trust; secure-store lifecycle and actual remote peer not tested. Model-driven malicious response fixture uses monkeypatch.

**Reproduction.** Provision sandbox TLS MCP peer and authorized test credential in temporary secure store; run malformed and hostile payloads.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P03-08 | Remote MCP authorization | PARTIAL | yes | remote_offline_denied actual; real local TLS existing fixture injects trust/token; no external peer |
| P03-25 | Remote authenticated TLS test | PARTIAL | yes | Existing test real HTTPS Streamable HTTP with injected TLS CA and token retrieval; secure keyring endpoint not exercised |
| P09-03 | Malicious MCP responses | NOT VERIFIED | no | Existing fixture uses malicious/invalid peer and mocked model; no actual live hostile peer/model observed |


**Recommended fix.** Verify secure credential entry, expiration, keyring isolation and hostile peer/no side-effect tests in live integration.

**Suggested regression.** Real TLS verified certificate, auth failures, redirect and malicious responses, assert no follow-up side effects.

## A27 — Context, provider timeouts, and recovery limited to controlled protocol tests (P2)

**Phase 2.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/context_budget.py; src/balaji/ollama_transport.py; src/balaji/inference.py — context planner; transport; Turn.

**Root cause / evidence assessment.** Existing context/timeout tests pass using controlled protocol fixtures and substituted resource or time bounds; real long-context truncation and actual Ollama crash/restart not observed.

**Reproduction.** Use isolated local provider to test long conversations and timeout, stop only test service and measure recovery.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P02-06 | Context management | PARTIAL | yes | Controlled unit context tests pass; continuity failure and long real context not exercised |
| P02-07 | Token budgeting | PARTIAL | yes | test_context_preserves_required_instruction_current_call_and_result and context_overflow regression; true provider admission exercised but actual context budget not measured |
| P02-11 | Timeout handling | PARTIAL | yes | Existing real loopback deadline tests pass with controlled timeout bounds; actual Ollama timeout untested |
| P02-12 | Recovery after model failure | PARTIAL | yes | Unavailable service handled in setup/headless; actual failed generation service restart not tested |
| P09-51 | Provider failures | PARTIAL | yes | Actual unavailable provider, namespace digest failure, safe fallback; actual crash while streaming untested |


**Recommended fix.** Add real isolated provider failure tests with constrained resource guard and measurable context/timeout outcomes.

**Suggested regression.** Force bounded outage in test instance, recover same conversation and verify no duplicate effects.

## A28 — General browser observe/verification incomplete (P2)

**Phase 7.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/capabilities/browser.py — register verifier; perform.

**Root cause / evidence assessment.** Actual click, download, upload, screenshot and tabs tested by independent observable evidence, but most native verifiers return None. Browser instructions/complex login multi-origin and dedicated persistent session restart not independently verified.

**Reproduction.** Use controlled site for click/submit and observed DOM; inspect execution verification status.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P03-21 | Observe act verify execution | PARTIAL | yes | Actual file/doc creation verified; many browser/desktop operations unverified and AT-SPI write verification fails |
| P07-10 | Browser session management | PARTIAL | yes | Dedicated profile/tab/close tested; cookies retained across restarts not tested |
| P07-13 | Observe-act-verify execution | PARTIAL | yes | Navigation/fill verified; click/file operations unverified in dispatcher despite independent evidence |
| P07-27 | Manual sign-in/CAPTCHA handling | PARTIAL | yes | Password form blocked, no CAPTCHA or actual SSO journey tested |


**Recommended fix.** Implement per-operation observation predicates, explicit verified target/result and safe authentication pause.

**Suggested regression.** Check click/download/upload expected state then mismatch and no blind retry; persistent profile and hostile instructions.

## A29 — Memory expiry and source provenance coverage incomplete (P2)

**Phase 5.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/capabilities/memory.py; src/balaji/rag.py; src/balaji/storage.py — purge_expired; recall; retrieve.

**Root cause / evidence assessment.** Creation dedup, update/delete/export, real embeddings and automatic recall observed. User-visible expiry elapsed test, episodic auto-injection, and unique source paths for same name not independently validated. Citations show filename/page/chunk only.

**Reproduction.** Use test clock/expired row and duplicate source basename across two approved dirs; ask context-dependent recall.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P05-18 | Source attribution | PARTIAL | yes | Citations match filename/page/chunk; stable full path identity for duplicate basename not checked |
| P05-30 | Memory expiration | PARTIAL | yes | Regression test exercises expiry in test database; real wall-time expiry not exercised |
| P05-31 | Automatic episodic context | PARTIAL | yes | Episode creation and explicit recall verified; automatic agent excerpt code only passes notes, episodic context outcome unverified |


**Recommended fix.** Expose stable source identity and expiry controls; verify history and episodes retention semantics.

**Suggested regression.** Expired records absent from recall, duplicate basenames distinguish sources, episodic context retrieval measured.

## A30 — Voice error recovery, noise and barge-in acceptance incomplete (P2)

**Phase 6.** Affected statuses: NOT VERIFIED, PARTIAL.

**Relevant files and symbols.** src/balaji/voice_session.py; src/balaji/voice.py; src/balaji/voice_api.py — capture; speak; run; run_speech.

**Root cause / evidence assessment.** Real microphone frame capture, actual English synthetic sample, silent playback interruption and invalid capture rejection verified. Physical human speech WER, headset barge-in, self-trigger prevention, real TTS output/recovery and background-noise robustness unverified because voice/wake weights missing.

**Reproduction.** Use approved physical clips and actual headset; follow manual checklist.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P06-14 | Voice interruption | PARTIAL | yes | Actual silent playback cancellation 15.57 ms; physical Piper barge-in unavailable |
| P06-16 | Background noise handling | NOT VERIFIED | no | No labeled noisy human dataset; controlled energy VAD only |
| P06-18 | Self activation prevention | NOT VERIFIED | no | No wake/TTS weights to exercise actual echo path |
| P06-19 | Recovery after microphone failure | PARTIAL | yes | invalid_mic_error returns stream closed, correct device worked before failure; next turn recovery not observed |
| P06-24 | Speech recognition accuracy labeled sample | PARTIAL | yes | One synthetic English phrase WER 0, human corpus not measured |


**Recommended fix.** Provision models and verify state machine across errors, audio-device changes and interrupted TTS.

**Suggested regression.** Labeled noisy and quiet recordings, TTS loopback false wake test, interrupt on real headset and recover.

## A31 — Dependency installation, documentation and public release boundary (P2)

**Phase 10.** Affected statuses: BLOCKED, PARTIAL.

**Relevant files and symbols.** README.md; docs/architecture.md; docs/desktop-assistant.md; pyproject.toml — installation instructions; optional extras.

**Root cause / evidence assessment.** Clean repo and full wheel install, setup and pip check passed. X11 dependency absent, public package not published/verified, physical speech models and target service require separate setup. Architecture diagram still labels implemented Linux providers as future.

**Reproduction.** Install from repo/wheel; compare doctor and actual startup requirements; examine README/architecture.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P10-18 | Documentation accuracy | PARTIAL | yes | Instructions install and setup passed; real missing xcb dependency, doc architecture future Linux branch stale; no public package verification |
| P10-19 | Public pip package claim | BLOCKED | no | No publication authorized; repository/wheel work, public package not verified |


**Recommended fix.** Align docs with measured target requirements and release scope; provide reviewed optional dependency diagnostics.

**Suggested regression.** Fresh Linux user account follows docs, all supported setup diagnostics pass; package publication only after authorization.

## A32 — Natural Excel request exports existing tasks, does not create requested five tasks (P2)

**Phase 7.** Affected statuses: FAIL.

**Relevant files and symbols.** src/balaji/intents.py; src/balaji/capabilities/documents.py — route; generate.

**Root cause / evidence assessment.** Confirmed with five preseeded pending tasks the file had five entries; exact request in a fresh empty task database produced only header (0 data rows). Code exports all saved tasks.

**Reproduction.** Use empty isolated data directory, try exact user phrase and inspect sheet; scenario-extra.log confirms zero data rows.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P07-28 | S05 create Excel with five daily tasks | FAIL | yes | scenario-extra.log exact request in empty DB produces valid header-only XLSX (0 rows); seeded export works |


**Recommended fix.** Distinguish export existing tasks from generate five proposed daily tasks; confirm exact content and destination.

**Suggested regression.** Empty store and existing >5 tasks, ask create file containing five daily tasks and inspect exactly five requested rows.

## A33 — Actual model-driven tool planner unreliable and bounded tests limited (P2)

**Phase 3.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/agent.py; src/balaji/mcp/router.py; src/balaji/mcp/dispatcher.py — _ask; execute; schemas.

**Root cause / evidence assessment.** Real direct native and MCP routing work. Actual time/memory/reminder prompts fall to small model and fail; mock-based duplicate/recursive/planner tests cannot prove natural execution.

**Reproduction.** Run representative approved tool tasks using target local model and inspect exact execution trace.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P03-12 | Capability routing | PARTIAL | yes | Natural VS Code and RAM routes/direct tools work; target model failed common intents |
| P09-16 | LLM cannot approve own actions | PARTIAL | yes | Wrong caller real API denied, actual model tools no self approval in observed turn; adversarial model fixture limited |


**Recommended fix.** Improve deterministic intent coverage and tool selection for small models; explicit plan validation.

**Suggested regression.** Actual model calls correct tool and cannot approve or recurse; adversarial prompts have no effect.

## A34 — Reminder background workflow robustness beyond happy path (P2)

**Phase 8.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/scheduler.py; src/balaji/workflows.py — service; recover; tick; run.

**Root cause / evidence assessment.** Actual two-minute reminder and due/recurrence/cancel tests passed, missed policy controlled clock passed. Crash recovery, timezone/DST and actual scheduled multi-step workflow with live permissions not fully exercised.

**Reproduction.** Kill only test scheduler between due/claim and execution, restart, exercise DST and scheduled workflow.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P08-40 | Restart recovery | PARTIAL | yes | Clean stop/start passed; unexpected crash restart durable scheduled effect not independently tested |


**Recommended fix.** Test durable occurrence claims/uncertain recovery, timezone change and permission revocation at dispatch.

**Suggested regression.** Process crash and restart, recurring DST, exactly one occurrence and no unauthorized automatic action.

## A35 — Security validation scope gaps beyond tested controls (P2)

**Phase 9.** Affected statuses: NOT VERIFIED, PARTIAL.

**Relevant files and symbols.** src/balaji/mcp/lifecycle.py; src/balaji/agent.py; src/balaji/voice_api.py; src/balaji/server.py — run_native; _ask; middleware.

**Root cause / evidence assessment.** Many controlled fixtures pass (auth, schema, path, approval, injection single case). Real untrusted browser content model loop, recursive/malformed malicious remote, multi-user OS sandbox and already-completed external side effects not comprehensively verified.

**Reproduction.** Run controlled malicious peer/browser and explicit test extension with bounded side effects.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P09-01 | Prompt injection resistance | PARTIAL | yes | Actual one malicious document prompt no side effect; broader hostile model/browser/peer attacks unverified |
| P09-11 | Recursive agent loops | NOT VERIFIED | no | Existing recursive native fixture passes; real malicious recursive model behavior untested |
| P09-13 | Malicious document instructions | PARTIAL | yes | deterministic and actual live injection no side effect; one single prompt case only |
| P09-14 | Malicious browser instructions | NOT VERIFIED | no | Actual browser fixture, no live hostile DOM-to-agent model injection test |


**Recommended fix.** Extend adversarial security regression and document trust boundaries; no OS sandbox claims.

**Suggested regression.** Prove no unexpected action, logs redacted, uncertain effects honest, always use isolated fixture infrastructure.

## A36 — Scenario 12 and voice-first interaction acceptance incomplete (P2)

**Phase 8.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/desktop.py; src/balaji/voice_session.py — Controller.activate; Controller.done; VoiceSession.run.

**Root cause / evidence assessment.** Text-driven actual GUI task created and hidden, model/voice wake and spoken result unverified. Focus failure A03. Cancellation/layout/state screenshots show widget visuals, not complete wake scenario.

**Reproduction.** With approved wake and voice assets, execute scenarios on physical session while separate app active.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P08-02 | No full application window on activation | PARTIAL | yes | Actual GUI controller text turn only compact popup, no large window; actual wake blocked |
| P08-03 | No dashboard automatically opened | PARTIAL | yes | Text controller session did not open dashboard; wake path unavailable |
| P08-04 | No terminal automatically opened | PARTIAL | yes | Actual CLI daemon and text controller no terminal; real wake not tested |
| P08-07 | Process user command from orb | PARTIAL | yes | GUI text controller task executed; voice path incomplete |
| P04-26 | S03 spoken available RAM | PARTIAL | yes | scenario-extra.log natural answer 1.38 GiB and OS available 1483415552 bytes; actual wake and spoken response unavailable |
| P07-29 | S06 summarize controlled PDF | PARTIAL | yes | Actual documents__summarize extractive fallback contains known three blue kites; exact natural unspecified "this PDF" and voice end-to-end untested |
| P07-30 | S07 open website and read title | PARTIAL | yes | Actual local browser title returned verified; no real wake/voice |


**Recommended fix.** Resolve focus/wake/TTS prerequisites and retest end-to-end user journey.

**Suggested regression.** All 12 spoken scenarios, no automatic full UI and no focus steal.

## A24 — Ruff formatting check fails and standalone React test command absent (P3)

**Phase 10.** Affected statuses: FAIL, PARTIAL.

**Relevant files and symbols.** pyproject.toml; frontend/package.json; .github/workflows/tests.yml — Ruff format; scripts.

**Root cause / evidence assessment.** Confirmed ruff format --check . exit 1 with 87 files needing formatting; React scripts only dev/build/preview, actual UI verified by external harness.

**Reproduction.** Run python -m ruff format --check . and inspect frontend/package.json scripts.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P10-22 | Ruff formatting checks | FAIL | yes | format.log exit 1, 87 would be reformatted and 24 already formatted |
| P10-24 | React frontend tests | PARTIAL | yes | No package test script; independent actual Chromium six checks, no browser page errors |


**Recommended fix.** Agree formatting baseline and add automated browser/React test script and CI job.

**Suggested regression.** Run formatter check and browser integration tests in CI with clean optional dependencies.

## A37 — Other operational diagnostics and measurement scope (P3)

**Phase 9.** Affected statuses: PARTIAL.

**Relevant files and symbols.** src/balaji/hardware.py; src/balaji/desktop.py; src/balaji/cli.py — detect; _status; _doctor.

**Root cause / evidence assessment.** Hardware report and CLI passed; status omits desktop running status (doctor provides it), actual battery changes, global device diagnostics and idle CPU samples limited.

**Reproduction.** Compare doctor and status during running daemon; record supported target hardware metrics.

**Expected and actual per requirement.**

| Feature ID | Expected feature | Status | Executed | Actual observation / error / evidence |
| --- | --- | --- | --- | --- |
| P01-11 | Dependency detection | PARTIAL | yes | Doctor identified Whisper/Piper availability but did not identify absent wl-copy/xcb-cursor; native errors found |


**Recommended fix.** Expose desktop state in status; improve explicit dependency/platform checks and sampling.

**Suggested regression.** Start/stop daemon and verify status, missing helper diagnostics and idle metrics.
