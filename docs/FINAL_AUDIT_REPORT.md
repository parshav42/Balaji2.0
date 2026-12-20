# Balaji 2.0 final functionality audit and end-to-end verification

**Verdict — NOT READY FOR RELEASE.**

Audit date 20 December 2026 (Asia/Kolkata). Repository working branch balaji, base commit 046e640. The preexisting working tree was retained. This was a fresh independent execution audit of the current source and rebuilt distribution. No product source, existing test or dependency declarations were modified. No remote push or publication was performed.

The full default regression and core package build pass. Actual local inference, fallback, controlled MCP execution, file/document/index operations, audio capture, English Whisper recognition, browser operations, authenticated dashboards and a real two-minute background reminder worked. Release-critical actual Wayland focus retention failed. The wake model and Piper voice are missing. Natural-language time, memory, reminder, five-task spreadsheet and email-draft scenarios failed on the target configuration; a credential-like dashboard upload was accepted and surfaced through retrieval. These findings independently contradict any blanket complete-functionality claim.

## Coverage and counts

| Metric | Result |
| --- | --- |
| Total applicable requirements | 305 |
| Total tested/executed | 271 |
| Passed | 188 |
| Failed | 16 |
| Partially working | 61 |
| Not implemented | 1 |
| Blocked | 29 |
| Not verified | 10 |
| P0 grouped issues | 0 |
| P1 grouped issues | 14 |
| P2 grouped issues | 21 |
| P3 grouped issues | 2 |
| Verified functionality | 61.64% (188/305) |
| Test execution coverage | 88.85% (271/305) |


Counting convention: all named audit requirements, 12 end-to-end scenarios, performance/stress requirements, and engineering checks are represented as applicable matrix rows. Related rows may use the same execution evidence because they are independently specified requirements. Every blocked and unverified row remains in the denominator. Executed includes actual feature tests, controlled fixture tests where they exercise the actual implementation, and explicitly attempted calls that report dependency blocks. An unavailable platform, pure code inspection, or unrun manual test is excluded from the execution numerator. Severity counts unique grouped issues, including acceptance blockers; they are not counts of individual requirement rows.

## Phase-by-phase

| Phase | Required | Passed | Failed | Partial | Not implemented | Blocked | Not verified | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 16 | 15 | 0 | 1 | 0 | 0 | 0 | PARTIAL |
| 2 | 16 | 9 | 1 | 6 | 0 | 0 | 0 | FAIL |
| 3 | 25 | 18 | 1 | 6 | 0 | 0 | 0 | FAIL |
| 4 | 26 | 14 | 2 | 6 | 0 | 4 | 0 | FAIL |
| 5 | 32 | 25 | 2 | 5 | 0 | 0 | 0 | FAIL |
| 6 | 28 | 8 | 1 | 5 | 0 | 12 | 2 | FAIL |
| 7 | 31 | 19 | 2 | 5 | 1 | 4 | 0 | FAIL |
| 8 | 49 | 28 | 4 | 10 | 0 | 4 | 3 | FAIL |
| 9 | 53 | 28 | 2 | 14 | 0 | 4 | 5 | FAIL |
| 10 | 29 | 24 | 1 | 3 | 0 | 1 | 0 | FAIL |


## Prioritized defects and acceptance issues

| Issue ID | Feature / gap | Severity | Status | File | Recommended fix |
| --- | --- | --- | --- | --- | --- |
| A01 | Credential-like document content indexed through dashboard upload | P1 | FAIL, PARTIAL | src/balaji/server.py; src/balaji/rag.py; src/balaji/capabilities/memory.py | Apply unified credential screening and bounded approved ingestion policy to every ingestion path; redact or reject secret material and prevent history retention. |
| A02 | Direct ingestion path outside audited tool dispatcher | P1 | FAIL | src/balaji/server.py; src/balaji/rag.py | Represent upload/ingestion as a registered capability with bounded content, explicit user-source consent and audit lifecycle; preserve browser upload workflow. |
| A03 | Wayland orb steals keyboard focus | P1 | FAIL | src/balaji/desktop.py | Use compositor-supported nonactivating surface or compatible platform adapter; enforce focus retention and defer activation-only fallback. |
| A04 | No installed/reviewed Hey Balaji wake model or phrase dataset | P1 | BLOCKED | src/balaji/voice_session.py; src/balaji/wake_model.py; scripts/train_wakeword.py | Train or provision licensed target phrase model, install feature assets, measure held-out FAR/FRR and latency; configure standalone phrase only with its own evaluated model. |
| A05 | Piper voice weights missing | P1 | BLOCKED, PARTIAL | src/balaji/voice.py; src/balaji/setup.py | Provide opt-in reviewed voice provisioning and clear non-speech result fallback; validate model/config before enabling voice. |
| A07 | Natural time request returns unrelated model output | P1 | FAIL | src/balaji/intents.py; src/balaji/agent.py; src/balaji/mcp/dispatcher.py | Add robust local intent handling for time paraphrases and validate tool result grounding for deterministic intents. |
| A08 | Natural-language memory creation fails | P1 | FAIL | src/balaji/intents.py; src/balaji/agent.py | Route common remember-that statements to exact central permission flow and validate persistent note. |
| A09 | Relative reminder natural language fails | P1 | FAIL | src/balaji/scheduler.py; src/balaji/intents.py | Parse bounded relative durations with timezone-aware clock arithmetic and exact approval preview. |
| A10 | Email draft user workflow unavailable | P1 | FAIL | src/balaji/agent.py; src/balaji/mcp/registry.py; src/balaji/mcp/router.py | Add local draft workflow and optional authorized email MCP draft adapter with explicit send gate. |
| A11 | Conversation continuity failed on target model | P1 | FAIL, PARTIAL | src/balaji/agent.py; src/balaji/context_budget.py; src/balaji/storage.py | Tune prompt/schema budgets and add explicit short-term recall evaluation on supported models; report model limitations. |
| A12 | GTK/XDG launch and folder open report uncertain failure | P1 | FAIL, PARTIAL | src/balaji/capabilities/linux.py; src/balaji/mcp/lifecycle.py | Separate launch acknowledgement from child stdio lifetime, handle timeout honestly and verify observed application/window identity. |
| A13 | AT-SPI text read and enter-text verification fail | P1 | PARTIAL | src/balaji/capabilities/atspi_bridge.py; src/balaji/capabilities/linux.py | Use proper Atspi.Text interface and verify readback; keep exact target binding. |
| A14 | Window-switch action unavailable on actual Wayland | P1 | FAIL, PARTIAL | src/balaji/capabilities/atspi_bridge.py; src/balaji/capabilities/linux.py | Use supported compositor/portal activation method or explicitly return capability limitation. |
| A16 | Global shortcut unavailable on Pantheon Wayland; X11 Qt plugin blocked | P1 | BLOCKED | src/balaji/shortcuts.py; src/balaji/desktop.py | Document/install platform dependencies with consent and support compositor-specific shortcut fallback; expose working emergency stop. |
| A06 | Multilingual Whisper weights unavailable | P2 | BLOCKED | src/balaji/voice.py | Offer compatible reviewed multilingual weights with hardware admission and explicit download consent. |
| A15 | Wayland clipboard utilities unavailable | P2 | BLOCKED | src/balaji/capabilities/linux.py | Expose missing dependency in doctor, use supported portal/Qt clipboard backend and actionable errors. |
| A17 | CSV generation unimplemented | P2 | NOT IMPLEMENTED | src/balaji/capabilities/documents.py | Implement CSV writer with explicit row schema, quote escaping and spreadsheet formula safety. |
| A18 | Duplicate detection bypassed by memory update | P2 | PARTIAL | src/balaji/capabilities/memory.py; src/balaji/storage.py | Make update dedup transactional and define merge/reject behavior; migrate duplicates safely. |
| A19 | Physical placement, focus target coverage and screen behavior incomplete | P2 | NOT VERIFIED, PARTIAL | src/balaji/desktop.py | Test compositor-specific geometry, screen-change events, full-screen exclusion and nonactivating position. |
| A20 | Tray and desktop service integration partly tested | P2 | PARTIAL | src/balaji/desktop.py; src/balaji/desktop_commands.py | Add platform-visible status and fallback; end-to-end startup/login process test, verify dashboard browser opens. |
| A21 | Cancellation status and cleanup limitations | P2 | PARTIAL | src/balaji/workflows.py; src/balaji/capabilities/browser.py; src/balaji/benchmark.py | Propagate cancelled/uncertain states consistently, cooperatively interrupt network streaming, report actual effect and cleanup. |
| A22 | Verified generative inference in disconnected namespace blocked | P2 | PARTIAL | src/balaji/inference.py; src/balaji/runtime.py; src/balaji/model_registry.py | Investigate existing Ollama manifest provenance and repeat with verified local model artifact. Preserve digest checks. |
| A23 | Model runtime and extended stress measurements incomplete | P2 | NOT VERIFIED, PARTIAL | src/balaji/benchmark.py; src/balaji/resource_manager.py; src/balaji/desktop.py | Instrument accessible process-tree RSS/CPU and long-session bounded stress, account for shared memory. |
| A25 | External productivity providers not configured | P2 | BLOCKED | src/balaji/mcp/registry.py; src/balaji/mcp/client.py | Add provider-specific setup guides and test sandbox fixtures, retain confirmation for external mutations. |
| A26 | Real remote credential store and malicious peer end-to-end not verified | P2 | NOT VERIFIED, PARTIAL | src/balaji/mcp/client.py; src/balaji/mcp/registry.py; src/balaji/mcp/dispatcher.py | Verify secure credential entry, expiration, keyring isolation and hostile peer/no side-effect tests in live integration. |
| A27 | Context, provider timeouts, and recovery limited to controlled protocol tests | P2 | PARTIAL | src/balaji/context_budget.py; src/balaji/ollama_transport.py; src/balaji/inference.py | Add real isolated provider failure tests with constrained resource guard and measurable context/timeout outcomes. |
| A28 | General browser observe/verification incomplete | P2 | PARTIAL | src/balaji/capabilities/browser.py | Implement per-operation observation predicates, explicit verified target/result and safe authentication pause. |
| A29 | Memory expiry and source provenance coverage incomplete | P2 | PARTIAL | src/balaji/capabilities/memory.py; src/balaji/rag.py; src/balaji/storage.py | Expose stable source identity and expiry controls; verify history and episodes retention semantics. |
| A30 | Voice error recovery, noise and barge-in acceptance incomplete | P2 | NOT VERIFIED, PARTIAL | src/balaji/voice_session.py; src/balaji/voice.py; src/balaji/voice_api.py | Provision models and verify state machine across errors, audio-device changes and interrupted TTS. |
| A31 | Dependency installation, documentation and public release boundary | P2 | BLOCKED, PARTIAL | README.md; docs/architecture.md; docs/desktop-assistant.md; pyproject.toml | Align docs with measured target requirements and release scope; provide reviewed optional dependency diagnostics. |
| A32 | Natural Excel request exports existing tasks, does not create requested five tasks | P2 | FAIL | src/balaji/intents.py; src/balaji/capabilities/documents.py | Distinguish export existing tasks from generate five proposed daily tasks; confirm exact content and destination. |
| A33 | Actual model-driven tool planner unreliable and bounded tests limited | P2 | PARTIAL | src/balaji/agent.py; src/balaji/mcp/router.py; src/balaji/mcp/dispatcher.py | Improve deterministic intent coverage and tool selection for small models; explicit plan validation. |
| A34 | Reminder background workflow robustness beyond happy path | P2 | PARTIAL | src/balaji/scheduler.py; src/balaji/workflows.py | Test durable occurrence claims/uncertain recovery, timezone change and permission revocation at dispatch. |
| A35 | Security validation scope gaps beyond tested controls | P2 | NOT VERIFIED, PARTIAL | src/balaji/mcp/lifecycle.py; src/balaji/agent.py; src/balaji/voice_api.py; src/balaji/server.py | Extend adversarial security regression and document trust boundaries; no OS sandbox claims. |
| A36 | Scenario 12 and voice-first interaction acceptance incomplete | P2 | PARTIAL | src/balaji/desktop.py; src/balaji/voice_session.py | Resolve focus/wake/TTS prerequisites and retest end-to-end user journey. |
| A24 | Ruff formatting check fails and standalone React test command absent | P3 | FAIL, PARTIAL | pyproject.toml; frontend/package.json; .github/workflows/tests.yml | Agree formatting baseline and add automated browser/React test script and CI job. |
| A37 | Other operational diagnostics and measurement scope | P3 | PARTIAL | src/balaji/hardware.py; src/balaji/desktop.py; src/balaji/cli.py | Expose desktop state in status; improve explicit dependency/platform checks and sampling. |


See [failure details](FAILED_FUNCTIONALITIES.md) for feature-specific observations, errors, root causes, reproduction and regression suggestions. The [test matrix](TEST_MATRIX.md) and [machine-readable results](AUDIT_RESULTS.json) contain all counted rows.

## Repository, source inspection and methodology

The repository was inventoried with rg --files excluding caches, generated builds and personal storage. The 57 Python source modules (9,867 lines) parsed with Python AST. The branch had tracked and untracked implementation changes at start; a byte-for-byte comparison of tracked git diff before/after product execution matched. Existing architecture/README, implementation status and the original master prompt were compared with package metadata, CLI routes, database schema, provider/dispatcher, platform bridge, scope/index tools, speech, Qt controller/IPC, scheduler, browser/automation and React/packaged web entry points. The source scan found no TODO, FIXME or NotImplementedError matches in product Python or React source. Eighteen pass-only exception handlers were identified: expected file-exists cases, device discovery fallbacks, closed-socket cleanup and other bounded failures. Specific problematic suppression includes the scheduler service swallowing OSError/RuntimeError (operational diagnostics), AT-SPI bridge redacting specific failures, and native/browser errors returning generic uncertain results. No evidence of fabricated hard-coded tool success was inferred from string literal success messages alone; actual observable effects were checked. The stale initial architecture diagram describes Linux adapters as future even while later appended section describes them as implemented.

New temporary audit data roots, a clean editable install, a distinct clean wheel install with full extra, a controlled local HTTP test site, the repository stdio MCP example, actual Wayland scratch widgets and a scratch GTK app were used. No personal document content was read or modified and test microphone frames were discarded immediately without transcription of ambient sound. Only synthetic marker files and synthetic credential strings were used. Physical GUI interaction may have shown a short-lived scratch window, local VS Code/file-manager launch request, and one explicitly requested audit reminder. No external message, account mutation, package publication, system dependency install or model download occurred. A separate Linux network namespace with only loopback isolated offline tests without disconnecting the user session. All test servers/processes were terminated; the existing Ollama service was preserved.

Evidence is retained under [audit-evidence](audit-evidence/), including observed JSONL, automation logs, screenshots and the reproducible audit-driver sources saved with .txt extensions so they do not enter the product test suite. Some original exploratory harness outputs contain harness mistakes (e.g. direct pending approval ID expected as token, grant revocation incorrectly assumed default allow, discovery structure string ID). These were retested through the real agent/API and corrected in the matrix. The product was not changed. Original attempts remain visible for transparency.

## Automated engineering checks

| Check | Exact command | Exit | Observed | Evidence |
| --- | --- | --- | --- | --- |
| Default full pytest | .venv/bin/python -m pytest -q -ra | 0 | 161 passed, 1 skipped (34.00 s), 0 failed/xfail | pytest.log |
| Opt-in live pytest | BALAJI_LIVE_TEST=1 BALAJI_LIVE_MODEL=qwen3:0.6b .venv/bin/python -m pytest -q -ra -s tests/integration/test_live_inference.py | 0 | 1 passed, independent actual model smoke; separate from default suite | pytest-live.log |
| Ruff lint | .venv/bin/python -m ruff check . | 0 | All checks passed | ruff.log |
| Ruff format | .venv/bin/python -m ruff format --check . | 1 | 87 files would be reformatted; 24 already formatted | format.log |
| CI mypy | .venv/bin/python -m mypy src/balaji --follow-imports=silent --ignore-missing-imports | 0 | 57 source files, no issues | mypy.log |
| React production build | npm --prefix frontend run build | 0 | Vite 6.4.6, 1578 modules, build 1.54 s | react-build.log |
| Package build | .venv/bin/python -m build --no-isolation --outdir "$AUDIT_ROOT/dist" | 0 | wheel and sdist produced | build.log |
| Twine | .venv/bin/python -m twine check "$AUDIT_ROOT"/dist/* | 0 | Both distributions PASSED | build.log (build); command output recorded in audit |
| Repository install | python3 -m venv "$AUDIT_ROOT/repo-env"; "$AUDIT_ROOT/repo-env/bin/python" -m pip install -e . | 0 | installed 0.1.0 from repository | install-repo.log |
| Wheel full install | python3 -m venv "$AUDIT_ROOT/wheel-env"; "$AUDIT_ROOT/wheel-env/bin/python" -m pip install "$AUDIT_ROOT/dist/balaji_ai-0.1.0-py3-none-any.whl[full]" | 0 | full extras installed in clean environment | install-wheel.log |
| Dependency check | "$AUDIT_ROOT/wheel-env/bin/python" -m pip check; "$AUDIT_ROOT/repo-env/bin/python" -m pip check | 0 | No broken requirements found | installation output recorded in audit |
| Frontend tests | No npm test script; run actual Chromium audit api_ui.py | 0 | Six browser UI checks and no JS page errors; one API secret-policy check failed separately | api-results.jsonl |
| Offline smoke | BALAJI_OLLAMA_URL=http://127.0.0.1:1 balaji chat; unshare -Urn bash offline.sh | 0 | Deterministic time/memory; real namespace embedding, verified generative model rejected digest | cli-results.jsonl; namespace.log |
| Isolated uninstallation | "$AUDIT_ROOT/repo-env/bin/python" -m pip uninstall -y balaji-ai | 0 | Console script removed | uninstall-wheel.log |


Default automated pass rate is 161/161 executed = 100%; 161/162 collected = 99.38% (one opt-in skipped, zero failures and expected failures). The separately opted-in live test is reported independently. Actual model benchmark succeeded outside pytest. Frontend browser audit is a real controlled Chromium execution rather than an existing npm unit-test suite. Ruff formatting failure is retained; no formatter was run. Package build output was written in a temporary artifact directory; previous repository dist artifacts were not replaced.

## Real-world scenario outcomes

| Scenario | Status | Actual outcome | Issue |
| --- | --- | --- | --- |
| S01 spoken current time with orb/dismissal | FAIL | live_agent actual phrase produced unrelated citation, physical wake/TTS blocked; /time works | A07 |
| S02 spoken open VS Code | PARTIAL | Actual natural open VS Code command accepted and 15 code processes before/after; requested app already running; new launch and wake unproven | A12 |
| S03 spoken available RAM | PARTIAL | scenario-extra.log natural answer 1.38 GiB and OS available 1483415552 bytes; actual wake and spoken response unavailable | A36 |
| S04 remember Python across restart then delete | FAIL | Exact natural phrase refused and saved no note; explicit memory CRUD/restart/delete succeed | A08 |
| S05 create Excel with five daily tasks | FAIL | scenario-extra.log exact request in empty DB produces valid header-only XLSX (0 rows); seeded export works | A32 |
| S06 summarize controlled PDF | PARTIAL | Actual documents__summarize extractive fallback contains known three blue kites; exact natural unspecified "this PDF" and voice end-to-end untested | A36 |
| S07 open website and read title | PARTIAL | Actual local browser title returned verified; no real wake/voice | A36 |
| S08 remind me in two minutes to study | FAIL | Exact natural phrase refused; explicit CLI scheduled job triggered at 15:22:03 and service history completed | A09 |
| S09 prepare an email without sending | FAIL | Actual model refused draft; no sandbox configured, no external communication | A10 |
| S10 emergency cancellation long operation | PARTIAL | Real MCP/agent/browser/playback cancellation and no next workflow file; global stop shortcut unsupported and workflow state mislabels cancellation | A21 |
| S11 disconnected internet offline functionality | PARTIAL | Actual no-route namespace deterministic/memory/embedding pass, generative verified digest blocked and voice TTS missing | A22 |
| S12 use assistant with another active application | FAIL | Real scratch active line edit lost focus when native orb appeared; no full dashboard launched | A03 |


The voice-first acceptance is incomplete because neither the specific trained wake model nor the Piper voice model is present. The natural phrase tests used actual text routed through the production agent with the wake phrase omitted as an STT output would be. The real microphone device was sampled and the real Whisper model tested on synthetic labeled audio. A text-path or offscreen/visual state result never establishes a complete hands-free scenario.

## Hardware and test conditions

elementary OS 8.1 (Ubuntu 24.04.5 base), Linux kernel 7.0.0-43-generic, Pantheon Wayland, x86_64, 4 physical / 8 logical CPU cores, 3,873,783,808 bytes physical RAM (3.61 GiB), Intel integrated GPU (acceleration and VRAM unverified), approximately 149 GB free disk at start, one 1920×1080 logical display. ALSA/FFmpeg/WirePlumber present, live capture and output device detected. Python 3.12.3, Node 24.24.0, Ollama 0.40.13, PySide6-Essentials 6.12.1, Playwright 1.66.1, actual Chromium headless shell installed. Available RAM changed across tests due to normal host workload. Measurements are scoped to the actual process(es) identified, with shared pages potentially double counted.

## Measured performance

| Metric | Observed | Conditions / limitation |
| --- | --- | --- |
| Cold daemon startup | 894.03 ms | Real Wayland daemon with configured isolated settings, first process start |
| Warm daemon restart | 687.94 ms | One restart pair, no percentile |
| FastAPI startup | See api-results.jsonl api_startup | Real wheel HTTP health readiness |
| Core initial RSS | 38,965,248 B (37.16 MiB) | Actual benchmark process, no model runtime included |
| Core warm repeat harness | 60,719,104 B to 60,743,680 B | 40 consecutive native calls; +24,576 B |
| Actual GUI daemon idle RSS | 121,516,032 B (115.89 MiB) | Real Wayland, wake listener disabled |
| GUI daemon idle CPU | 1.0% | One 1-second sample; no active CPU time series |
| Idle wake listener / total with voice | Unavailable | Wake weights absent |
| Warm native tool median / p95 | 40.455 / 45.263 ms | 40 calls via actual dispatcher |
| MCP median / p95 | 182.083 / 191.707 ms | 10 real stdio echo calls |
| GUI show/event median / p95 | 0.2583 / 0.4650 ms | 20 native Wayland widget updates, no physical compositor timestamp |
| Animation | 29 timer ticks/s | Real Wayland timer; hidden stops ticks; not measured display FPS |
| Actual local model first token | 2.5813 s | qwen3:0.6b, 1,535,549,440 B available RAM at benchmark admission |
| Actual local model generation | 2.7459 s; 36.234 tok/s | 7 generated tokens, provider eval time 0.220785 s |
| Model load | 2.3634 s | Provider reported |
| Inference app peak RSS | 40,333,312 B (38.46 MiB) | Model runner separate OS account unobservable; total RSS unavailable |
| Authorized fallback first token | 1.7664 s | 4b refused at 1.33 GiB, authorized 0.6b selected and succeeded |
| Live local client cancellation | 2.233 ms | Server-side termination not confirmed; recovery generation 1.8881 s |
| MCP cancellation + recovery | 120.17 ms | Actual async stdio wait, recovered echo |
| Browser cancellation acknowledgement | 26.40 ms | Slow local site, worker cleanup/recovery took seconds, no child remained |
| Workflow cancellation | 135.90 ms | Second file absent; workflow returned failed rather than cancelled |
| Speech-to-text | 0.5184 s; 0% WER (one synthetic phrase) | 2.1323 s English espeak WAV; genuine whisper.cpp tiny.en, no human corpus |
| Speech recognition app tree peak | 221,011,968 B (210.77 MiB) | Actual Whisper child included |
| Microphone frame capture | 15 frames / 1.426 s; 88,200 samples in 2s fixed capture | Actual device data discarded immediately |
| Playback subprocess interrupt | 15.57 ms | Actual silent WAV aplay cancellation; no Piper audio synthesized |
| Browser peak process-tree RSS | 767,467,520 B (731.91 MiB) | Actual local Chromium automation; sum includes shared pages, zero child processes after cleanup |
| Wake latency, false/missed rates, Piper startup, active CPU, full model and wake RSS | Unavailable | Required models/dataset/runner access or additional measurement missing |


The 4 GB model admission guard rejected qwen3:4b at 1.33 GiB available memory without authorized fallback; it actually succeeded with authorized qwen3:0.6b, preserving saved preference. In a real unshare -Urn network namespace with only lo and no external route, deterministic time, memory and 768-dimensional nomic-embed-text ran. Generative qwen3:0.6b was refused because the source manifest on disk differed from the reviewed digest returned by the existing service. This is a successful safety check and a blocked offline generation acceptance, not proof of offline generation. No model weights downloaded or modified. Repeated native and MCP calls, actual cancellations and DB recovery were tested. Extended real concurrent stress, extended soak, complete model process-tree RSS and repeated physical wake stress remain unverified.

## Desktop captures and focus evidence

Real native Wayland Qt widget snapshots (54×54, transparent corners, opaque center) were captured without recording the surrounding desktop or personal content. [Listening](audit-evidence/orb-wayland/listening.png), [thinking](audit-evidence/orb-wayland/thinking.png), [executing](audit-evidence/orb-wayland/executing.png), [awaiting approval](audit-evidence/orb-wayland/awaiting_approval.png), [speaking](audit-evidence/orb-wayland/speaking.png), [completed](audit-evidence/orb-wayland/completed.png), [error](audit-evidence/orb-wayland/error.png), [cancelled](audit-evidence/orb-wayland/cancelled.png), [wake rendered state](audit-evidence/orb-wayland/wake_detected.png), [transcribing](audit-evidence/orb-wayland/transcribing.png). These are widget-rendered images from a real Wayland session, no assertion of actual wake detection or continuous screen recording. Hidden and muted states correctly produced no visible widget. The scratch window held active keyboard focus before orb display and lost it while the orb became active, despite the requested nonactivation flags. The XWayland Qt run failed with exit 134 (missing libxcb-cursor0), native X11 login was unavailable.

## Security and release decision

The actual authenticated API denied unauthenticated reads/writes, foreign origin, wrong Host and wrong approval authority. Exact approvals were replay-safe, scoped filesystem blocked traversal, symbolic and hard links, and unknown commands were denied. Actual local document injection failed to cause an unsolicited task in the single tested model prompt; this is limited evidence. A synthetic credential was accepted by the authenticated document upload and retrieved in the chat response. The direct upload path bypasses the common tool execution lifecycle. There was no demonstrated unauthorized external exfiltration or data loss, so no P0 issue is assigned, while the credential-policy failure is high severity. Existing remote TLS fixtures use test trust and credentials. Generic subprocesses have OS user privileges; no OS sandbox claim is made.

**NOT READY FOR RELEASE**. Mandatory hands-free wake and spoken response, focus retention, platform shortcuts, natural task execution and credential screening have high-impact deficiencies. A controlled developer build can be installed and many direct operations work, but this audit does not authorize release or self-directed repairs. Follow [manual test checklist](MANUAL_TEST_CHECKLIST.md) after prerequisites and approved defect fixes. The user must authorize implementation changes separately.
