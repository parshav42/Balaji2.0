# Final functionality test matrix

Date: 2026-12-20 (Asia/Kolkata). Working tree branch balaji, base 046e640.

Each row is an applicable requirement or an explicitly requested scenario, performance measure, or engineering check. Scenarios and performance checks are counted as distinct acceptance deliverables; repeated underlying evidence is identified. PASS requires observed actual implementation behavior in a controlled environment. Executed means a meaningful actual attempt or controlled check reached the feature, including failures and some dependency-denied calls; pure code inspection and unavailable physical/provider checks are not executed. A status of PASS for a visual state proves its rendering only, not a working speech pipeline.

Evidence filenames resolve under [audit-evidence](audit-evidence/). Tests from the default regression are alone insufficient for PASS on a real-world feature.

## Phase 1 — Foundation and packaging

| ID | Requirement | Status | Executed | Test method | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| P01-01 | Fresh isolated installation | PASS | yes | Actual controlled execution | install-repo.log, install-wheel.log, both code 0 | — |
| P01-02 | Wheel installation | PASS | yes | Actual controlled execution | Fresh wheel-env [full], pip check, version 0.1.0 | — |
| P01-03 | CLI startup | PASS | yes | Actual controlled execution | cli-results.jsonl headless_chat and doctor/status | — |
| P01-04 | FastAPI startup | PASS | yes | Actual controlled execution | api-results.jsonl api_startup, actual loopback health | — |
| P01-05 | React dashboard startup | PASS | yes | Actual controlled execution | api-results.jsonl react_start/react_native, real Chromium | — |
| P01-06 | SQLite initialization | PASS | yes | Actual controlled execution | core-results.jsonl database_init/sqlite_integrity | — |
| P01-07 | SQLite migrations | PASS | yes | Actual controlled execution | cli-results.jsonl legacy_db_migrate, HEAD schema synthetic rows preserved | — |
| P01-08 | Existing database compatibility | PASS | yes | Actual controlled execution | legacy_db_migrate with legacy notes/tasks and integrity ok | — |
| P01-09 | Configuration loading | PASS | yes | Actual controlled execution | setup-session.log settings saved, status and config | — |
| P01-10 | Hardware detection | PASS | yes | Actual controlled execution | doctor.json summary, OS/RAM/CPU/display match host | — |
| P01-11 | Dependency detection | PARTIAL | yes | Actual controlled execution | Doctor identified Whisper/Piper availability but did not identify absent wl-copy/xcb-cursor; native errors found | A37 |
| P01-12 | Diagnostic commands | PASS | yes | Actual controlled execution | Installed doctor --json/status code 0 | — |
| P01-13 | Offline startup | PASS | yes | Actual controlled execution | setup-session.log limited mode, headless_chat local commands | — |
| P01-14 | Error handling | PASS | yes | Actual controlled execution | cli-results.jsonl bad_settings and missing provider diagnostic | — |
| P01-15 | Clean shutdown | PASS | yes | Actual controlled execution | backend.log shows application shutdown complete; daemon socket removed | — |
| P01-16 | Restart recovery | PASS | yes | Actual controlled execution | desktop_cli_daemon_restart and legacy rows; clean restart tested | — |


## Phase 2 — Local inference

| ID | Requirement | Status | Executed | Test method | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| P02-01 | Ollama connectivity | PASS | yes | Actual controlled execution | live.json completed; installed_models in live-agent.jsonl | — |
| P02-02 | Actual local model inference | PASS | yes | Actual controlled execution | live.json real qwen3:0.6b 2.581 s first token | — |
| P02-03 | Model discovery | PASS | yes | Actual controlled execution | live-agent.jsonl installed_models, CLI models list verified | — |
| P02-04 | Hardware-aware selection/admission | PASS | yes | Actual controlled execution | no-fallback.json 4b refused; authorized-fallback.json 0.6b succeeded | — |
| P02-05 | Streaming responses | PASS | yes | Actual controlled execution | live_agent_stream_cancel first token; api_stream | — |
| P02-06 | Context management | PARTIAL | yes | Protocol fixture + actual two turns | Controlled unit context tests pass; continuity failure and long real context not exercised | A27 |
| P02-07 | Token budgeting | PARTIAL | yes | Controlled fixture | test_context_preserves_required_instruction_current_call_and_result and context_overflow regression; true provider admission exercised but actual context budget not measured | A27 |
| P02-08 | Conversation continuity | FAIL | yes | Actual controlled execution | live_conversation_continuity second reply OK despite code word sunflower | A11 |
| P02-09 | Fallback authorization | PASS | yes | Actual controlled execution | no-fallback.json denied 4b and authorized-fallback.json actual fallback with notice | — |
| P02-10 | Inference cancellation | PASS | yes | Actual controlled execution | live.json client cancelled 2.233 ms; live-agent cancel after token | — |
| P02-11 | Timeout handling | PARTIAL | yes | Protocol fixture | Existing real loopback deadline tests pass with controlled timeout bounds; actual Ollama timeout untested | A27 |
| P02-12 | Recovery after model failure | PARTIAL | yes | Actual controlled execution | Unavailable service handled in setup/headless; actual failed generation service restart not tested | A27 |
| P02-13 | Recovery after cancellation | PASS | yes | Actual controlled execution | live.json recovery generation 1.888 s | — |
| P02-14 | Resource cleanup | PARTIAL | yes | Actual controlled execution | Process sampler runner RSS and server-side termination null; client recovery succeeds | A23 |
| P02-15 | Deterministic commands without Ollama | PASS | yes | Actual controlled execution | api_offline_chat, time, headless_chat with port 1 | — |
| P02-16 | Offline inference (no external network) | PARTIAL | yes | Actual controlled execution | namespace.log loopback only, verified generation refused digest mismatch; actual nomic embedding succeeds; live model worked in app offline mode | A22 |


## Phase 3 — Tool SDK, MCP and permission engine

| ID | Requirement | Status | Executed | Test method | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| P03-01 | Tool SDK | PASS | yes | Actual controlled execution | peer/core registry actual tool calls and package runtime | — |
| P03-02 | Tool registration | PASS | yes | Actual controlled execution | peer real registered stdio and native registry, fixture approved hash | — |
| P03-03 | Dynamic discovery | PASS | yes | Actual controlled execution | approval-discovery.log 2 tools, 1 resource, 1 prompt, protocol 2025-11-25 | — |
| P03-04 | Schema validation | PASS | yes | Actual controlled execution | core schema_denial and API invalid or unknown invocation | — |
| P03-05 | Native tool execution | PASS | yes | Actual controlled execution | peer native_repeat_perf and native operations | — |
| P03-06 | MCP client initialization | PASS | yes | Actual controlled execution | approval-discovery.log real initialized stdio | — |
| P03-07 | Local MCP connection | PASS | yes | Actual controlled execution | mcp_echo and React connect/disconnect | — |
| P03-08 | Remote MCP authorization | PARTIAL | yes | Actual control + TLS fixture | remote_offline_denied actual; real local TLS existing fixture injects trust/token; no external peer | A26 |
| P03-09 | MCP tool discovery | PASS | yes | Actual controlled execution | approval-discovery.log exact tool IDs | — |
| P03-10 | Actual MCP tool execution | PASS | yes | Actual controlled execution | peer-results mcp_echo, local actual "audit-probe" | — |
| P03-11 | MCP server functionality | PASS | yes | Actual controlled execution | public_mcp real stdio export and deny unexported | — |
| P03-12 | Capability routing | PARTIAL | yes | Actual controlled execution | Natural VS Code and RAM routes/direct tools work; target model failed common intents | A33 |
| P03-13 | Permission enforcement | PASS | yes | Actual controlled execution | api_bound_approval, permission_expire_revoke, denied unknown and scoped roots | — |
| P03-14 | Approval workflow | PASS | yes | Actual controlled execution | api_bound_approval real different caller 404 and correct approval creates one task | — |
| P03-15 | Permission revocation | PASS | yes | Actual controlled execution | peer permission_expire_revoke explicit revoke denies | — |
| P03-16 | Permission expiration | PASS | yes | Actual controlled execution | peer expired grant denied with expired timestamp | — |
| P03-17 | Execution state transitions | PASS | yes | Actual controlled execution | Actual execution histories, verified writes and approval sequence | — |
| P03-18 | Tool cancellation | PASS | yes | Actual controlled execution | mcp_cancel_recover 120.17 ms, recovered echo | — |
| P03-19 | Tool timeout | PARTIAL | yes | Actual controlled execution | Real gio timeout failed uncertain; controlled tool deadline fixtures passed | A21 |
| P03-20 | Duplicate execution prevention | PASS | yes | Actual controlled execution | api_bound_approval replay returns cached response, single task row | — |
| P03-21 | Observe act verify execution | PARTIAL | yes | Actual controlled execution | Actual file/doc creation verified; many browser/desktop operations unverified and AT-SPI write verification fails | A28 |
| P03-22 | Audit logging | PASS | yes | Actual controlled execution | api_audit real audit/executions, file/native lifecycle | — |
| P03-23 | Secret redaction | PARTIAL | yes | Actual controlled execution | Audit API excludes synthetic key, document upload/search stores and returns credential-like text | A01 |
| P03-24 | No execution path bypasses central permissions | FAIL | yes | Actual API + code inspection | server.upload calls rag.ingest_bytes directly; authenticated upload changes database without tool lifecycle | A02 |
| P03-25 | Remote authenticated TLS test | PARTIAL | yes | Controlled TLS fixture | Existing test real HTTPS Streamable HTTP with injected TLS CA and token retrieval; secure keyring endpoint not exercised | A26 |


## Phase 4 — Linux desktop control

| ID | Requirement | Status | Executed | Test method | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| P04-01 | Linux distribution desktop display detection | PASS | yes | Actual controlled execution | elementary 8.1 Pantheon Wayland host vs doctor | — |
| P04-02 | Open an installed application | PARTIAL | yes | Actual controlled execution | actual_xdg_launch_fixture reports failed after 5.14 s yet AT-SPI fixture exists; VS Code launch accepted but already running | A12 |
| P04-03 | Open a folder | FAIL | yes | Actual controlled execution | folder_open_request unknown failed; folder-observation.log no scratch title | A12 |
| P04-04 | Detect application window | PASS | yes | Actual controlled execution | actual_atspi_inspect returned fixture frame | — |
| P04-05 | Switch between applications | FAIL | yes | Actual controlled execution | atspi_focus accepted=false | A14 |
| P04-06 | Read accessible UI elements | PARTIAL | yes | Actual controlled execution | AT-SPI discovery returns role/name; actual entry read fails | A13 |
| P04-07 | Click accessible button | PASS | yes | Actual controlled execution | atspi_click observed clicked.marker with entered synthetic text | — |
| P04-08 | Enter text | PARTIAL | yes | Actual controlled execution | Entry changed (button marker) but dispatcher verification_failed | A13 |
| P04-09 | Read permitted clipboard content | BLOCKED | no | Dependency probe | wl-paste absent, no personal clipboard read | A15 |
| P04-10 | Copy authorized clipboard | BLOCKED | yes | Actual attempt | copy_text called with synthetic content; missing wl-copy returned unknown failure | A15 |
| P04-11 | Paste authorized content | BLOCKED | no | Dependency probe | No wl-paste; readback also fails | A15 |
| P04-12 | Search files | PASS | yes | Actual controlled execution | file_find actual path | — |
| P04-13 | Read files | PASS | yes | Actual controlled execution | file_read actual bytes | — |
| P04-14 | Create files | PASS | yes | Actual controlled execution | file_create actual bytes and verify | — |
| P04-15 | Rename files | PASS | yes | Actual controlled execution | file_move renamed note to renamed.txt | — |
| P04-16 | Move files | PASS | yes | Actual controlled execution | file_move moved across folders and preserves content | — |
| P04-17 | Manage authorized directories | PASS | yes | Actual controlled execution | folder_create and scope approval, unauthorized write denied | — |
| P04-18 | Battery information | PASS | yes | Actual controlled execution | ram_cpu_disk_battery actual psutil data; percentage or explicit unavailable | — |
| P04-19 | CPU information | PASS | yes | Actual controlled execution | same live psutil CPU field | — |
| P04-20 | RAM information | PASS | yes | Actual controlled execution | same live byte comparison within 128 MiB sampling tolerance | — |
| P04-21 | Disk information | PASS | yes | Actual controlled execution | live disk total match | — |
| P04-22 | Supported volume control | PASS | yes | Actual controlled execution | volume_set_existing re-applied existing volume and independently verified, no level change | — |
| P04-23 | X11 separate environment | BLOCKED | no | Platform probe | gui-xcb.log exit 134 missing libxcb-cursor0; native X11 login absent | A16 |
| P04-24 | Wayland operations | PARTIAL | yes | Actual controlled execution | Real AT-SPI and window/clipboard failures plus focus discrepancy, click works | A14 |
| P04-25 | S02 spoken open VS Code | PARTIAL | yes | Actual controlled execution | Actual natural open VS Code command accepted and 15 code processes before/after; requested app already running; new launch and wake unproven | A12 |
| P04-26 | S03 spoken available RAM | PARTIAL | yes | Actual controlled execution | scenario-extra.log natural answer 1.38 GiB and OS available 1483415552 bytes; actual wake and spoken response unavailable | A36 |


## Phase 5 — Memory and RAG

| ID | Requirement | Status | Executed | Test method | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| P05-01 | Short term memory | FAIL | yes | Actual controlled execution | live_conversation_continuity failed despite persisted history | A11 |
| P05-02 | Long term memory | PASS | yes | Actual controlled execution | memory_persistence_dedup actual note retrieved via subprocess | — |
| P05-03 | Working memory interaction context | PARTIAL | yes | Actual controlled execution | Agent retains actual approval and turn state; natural live history recall failed | A11 |
| P05-04 | Episodic memory | PASS | yes | Actual controlled execution | memory_episode/episode_recall and extra-memory.log automatic episode | — |
| P05-05 | Memory persists after restart | PASS | yes | Actual controlled execution | Fresh subprocess reads same isolated SQLite note | — |
| P05-06 | Memory updates | PASS | yes | Actual controlled execution | memory_update Python to Rust persisted | — |
| P05-07 | Memory deletion | PASS | yes | Actual controlled execution | memory_delete and deleted_recall empty | — |
| P05-08 | Memory export | PASS | yes | Actual controlled execution | memory_export JSON parsed | — |
| P05-09 | Duplicate detection | PARTIAL | yes | Actual controlled execution | Create dedup passed; extra-memory.log shows update created two identical notes | A18 |
| P05-10 | Relevant memory retrieval | PASS | yes | Actual controlled execution | memory_recall actual matched query | — |
| P05-11 | Context-aware retrieval | PASS | yes | Actual controlled execution | extra-memory.log actual auto-memory reply Python with opt-in settings | — |
| P05-12 | Document indexing | PASS | yes | Actual controlled execution | index_all actual approved files | — |
| P05-13 | Incremental indexing | PASS | yes | Actual controlled execution | index_unchanged 0 added, >=7 unchanged | — |
| P05-14 | Modified document synchronization | PASS | yes | Actual controlled execution | index_modify_delete new marker retrieved and old marker absent | — |
| P05-15 | Deleted document synchronization | PASS | yes | Actual controlled execution | index_modify_delete deleted markdown marker absent | — |
| P05-16 | Local embeddings | PASS | yes | Actual controlled execution | namespace.log real nomic-embed-text 768 dimensions; fruit score .441 > engine .279 | — |
| P05-17 | Keyword fallback | PASS | yes | Actual controlled execution | real offline rag.retrieve unique markers with provider port 1 | — |
| P05-18 | Source attribution | PARTIAL | yes | Actual controlled execution | Citations match filename/page/chunk; stable full path identity for duplicate basename not checked | A29 |
| P05-19 | Retrieval accuracy | PASS | yes | Actual controlled execution | All seven unique test markers top hit, actual semantic ranking sample | — |
| P05-20 | TXT processing | PASS | yes | Actual controlled execution | retrieve_quasartext | — |
| P05-21 | PDF processing | PASS | yes | Actual controlled execution | retrieve_quasarpdf; actual parsed PDF | — |
| P05-22 | DOCX processing | PASS | yes | Actual controlled execution | retrieve_quasardocx; actual parser | — |
| P05-23 | CSV processing | PASS | yes | Actual controlled execution | retrieve_quasarcsv | — |
| P05-24 | XLSX processing | PASS | yes | Actual controlled execution | retrieve_quasarxlsx; actual parser | — |
| P05-25 | Markdown processing | PASS | yes | Actual controlled execution | retrieve_quasarmarkdown | — |
| P05-26 | Python source processing | PASS | yes | Actual controlled execution | retrieve_quasarpython | — |
| P05-27 | Deleted memory absent from recall | PASS | yes | Actual controlled execution | memory_deleted_recall and extra-memory deleted=[] | — |
| P05-28 | Deleted document absent from retrieval | PASS | yes | Actual controlled execution | index_modify_delete checks both old markers | — |
| P05-29 | Unauthorized directory index denial | PASS | yes | Actual controlled execution | index_unauthorized | — |
| P05-30 | Memory expiration | PARTIAL | yes | Controlled test fixture | Regression test exercises expiry in test database; real wall-time expiry not exercised | A29 |
| P05-31 | Automatic episodic context | PARTIAL | yes | Actual storage + code inspection | Episode creation and explicit recall verified; automatic agent excerpt code only passes notes, episodic context outcome unverified | A29 |
| P05-32 | S04 remember Python across restart then delete | FAIL | yes | Actual controlled execution | Exact natural phrase refused and saved no note; explicit memory CRUD/restart/delete succeed | A08 |


## Phase 6 — Voice

| ID | Requirement | Status | Executed | Test method | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| P06-01 | Actual microphone device | PASS | yes | Actual controlled execution | stream_microphone_device 15 real frames, push_to_talk_record_device 88200 samples; discarded | — |
| P06-02 | Actual speaker output | BLOCKED | no | Device test | Audio device present and silent playback cancel passed; no Piper model to verify spoken sound | A05 |
| P06-03 | Wake-word detection | BLOCKED | yes | Actual attempt | WakeDetector unconfigured error, no trained phrase dataset or weights | A04 |
| P06-04 | Hey Balaji activation | BLOCKED | yes | Actual attempt | No trained target phrase model; real session error | A04 |
| P06-05 | Standalone Balaji activation when configured | BLOCKED | no | Dependency probe | No separately evaluated model | A04 |
| P06-06 | Push-to-talk | PARTIAL | yes | Actual controlled execution | Real ALSA capture verified, full spoken request/response blocked by Piper | A05 |
| P06-07 | Voice activity detection | PASS | yes | Actual controlled execution | Real VAD on controlled PCM, 53760 captured bytes | — |
| P06-08 | Silence detection | PASS | yes | Actual controlled execution | Actual VAD controlled silence produces empty result and cutoff | — |
| P06-09 | English transcription | PASS | yes | Actual controlled execution | actual_english_stt real Whisper 0 WER one labeled synthetic clip | — |
| P06-10 | Hindi transcription | BLOCKED | yes | Actual attempt | hindi_model English-only selected error | A06 |
| P06-11 | Marathi transcription | BLOCKED | no | Dependency probe | Compatible multilingual weights absent | A06 |
| P06-12 | Local text-to-speech | BLOCKED | yes | Actual attempt | tts_piper attempted missing voice .onnx/.json | A05 |
| P06-13 | Audio playback | PARTIAL | yes | Actual controlled execution | Actual aplay silent WAV process started/cancelled; audible quality unverified | A05 |
| P06-14 | Voice interruption | PARTIAL | yes | Actual controlled execution | Actual silent playback cancellation 15.57 ms; physical Piper barge-in unavailable | A30 |
| P06-15 | Microphone mute | PASS | yes | Actual controlled execution | voice_muted state and actual daemon muted IPC | — |
| P06-16 | Background noise handling | NOT VERIFIED | no | Manual coverage | No labeled noisy human dataset; controlled energy VAD only | A30 |
| P06-17 | Temporary recording cleanup | PASS | yes | Actual controlled execution | Device capture temp dir removed; stream frames discarded | — |
| P06-18 | Self activation prevention | NOT VERIFIED | no | Manual coverage | No wake/TTS weights to exercise actual echo path | A30 |
| P06-19 | Recovery after microphone failure | PARTIAL | yes | Actual controlled execution | invalid_mic_error returns stream closed, correct device worked before failure; next turn recovery not observed | A30 |
| P06-20 | Recovery after audio output failure | BLOCKED | no | Dependency probe | Piper absent prevents actual recovery test | A05 |
| P06-21 | Wake detection latency | BLOCKED | no | Dependency probe | No trained phrase model | A04 |
| P06-22 | False activation rate | BLOCKED | no | Dependency probe | No genuine labeled positive/negative clips | A04 |
| P06-23 | Missed activation rate | BLOCKED | no | Dependency probe | No genuine labeled positive/negative clips | A04 |
| P06-24 | Speech recognition accuracy labeled sample | PARTIAL | yes | Actual controlled execution | One synthetic English phrase WER 0, human corpus not measured | A30 |
| P06-25 | Speech-to-text latency | PASS | yes | Actual controlled execution | actual_english_stt 0.518 s on 2.132 s synthetic clip | — |
| P06-26 | Text-to-speech latency | BLOCKED | no | Dependency probe | Missing Piper voice | A05 |
| P06-27 | Interruption latency | PASS | yes | Actual controlled execution | actual_playback_process_interrupt 15.57 ms for silent WAV process | — |
| P06-28 | S01 spoken current time with orb/dismissal | FAIL | yes | Actual controlled execution | live_agent actual phrase produced unrelated citation, physical wake/TTS blocked; /time works | A07 |


## Phase 7 — Browser and productivity

| ID | Requirement | Status | Executed | Test method | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| P07-01 | Browser launch | PASS | yes | Actual controlled execution | Actual local headless Chromium through wheel browser_launch_title | — |
| P07-02 | Website navigation | PASS | yes | Actual controlled execution | browser_launch_title and recover_navigation real page | — |
| P07-03 | Tab management | PASS | yes | Actual controlled execution | browser_tab_new, tabs, switch, close actual controlled profile | — |
| P07-04 | DOM inspection | PASS | yes | Actual controlled execution | browser_read title text links | — |
| P07-05 | Accessibility-based interaction | PASS | yes | Actual controlled execution | browser_inspect aria snapshot and browser_click_observed marker | — |
| P07-06 | Form filling | PASS | yes | Actual controlled execution | browser_fill independently verified value | — |
| P07-07 | Structured information extraction | PASS | yes | Actual controlled execution | browser_read returned title URL and links | — |
| P07-08 | Authorized download | PASS | yes | Actual controlled execution | browser_download actual bytes match | — |
| P07-09 | Authorized upload | PASS | yes | Actual controlled execution | browser_upload and browser_upload_observed filename | — |
| P07-10 | Browser session management | PARTIAL | yes | Actual controlled execution | Dedicated profile/tab/close tested; cookies retained across restarts not tested | A28 |
| P07-11 | Browser cancellation | PASS | yes | Actual controlled execution | browser_cancel_recovery acknowledged 26.4 ms and recovered after cleanup | — |
| P07-12 | Browser failure recovery | PASS | yes | Actual controlled execution | browser_redirect_block then approved navigation succeeded | — |
| P07-13 | Observe-act-verify execution | PARTIAL | yes | Actual controlled execution | Navigation/fill verified; click/file operations unverified in dispatcher despite independent evidence | A28 |
| P07-14 | Create TXT | PASS | yes | Actual controlled execution | generate_txt parsed file | — |
| P07-15 | Create DOCX | PASS | yes | Actual controlled execution | generate_docx parsed paragraphs | — |
| P07-16 | Create PDF | PASS | yes | Actual controlled execution | generate_pdf parsed pages | — |
| P07-17 | Create XLSX | PASS | yes | Actual controlled execution | generate_xlsx parsed rows | — |
| P07-18 | Create CSV | NOT IMPLEMENTED | yes | Actual attempt | generate_csv tool rejected suffix; native branch absent | A17 |
| P07-19 | Email integration | BLOCKED | no | Configuration inspection | No actual sandbox peer/account, generic MCP only; draft failure A10 | A25 |
| P07-20 | Calendar integration | BLOCKED | no | Configuration inspection | No sandbox account/peer | A25 |
| P07-21 | Messaging integration | BLOCKED | no | Configuration inspection | No sandbox account/peer | A25 |
| P07-22 | GitHub integration | BLOCKED | no | Configuration inspection | No sandbox account/peer | A25 |
| P07-23 | Task management | PASS | yes | Actual controlled execution | Core real tasks/approval and generated task workbook | — |
| P07-24 | Reusable workflow execution | PASS | yes | Actual controlled execution | workflow_and_failure first workflow creates actual file and reads it | — |
| P07-25 | Workflow failure recovery | PASS | yes | Actual controlled execution | workflow_and_failure stops second step after attempted overwrite, subsequent operations usable | — |
| P07-26 | Browser search | PASS | yes | Actual controlled execution | browser_search_configured against local endpoint | — |
| P07-27 | Manual sign-in/CAPTCHA handling | PARTIAL | yes | Actual controlled execution | Password form blocked, no CAPTCHA or actual SSO journey tested | A28 |
| P07-28 | S05 create Excel with five daily tasks | FAIL | yes | Actual controlled execution | scenario-extra.log exact request in empty DB produces valid header-only XLSX (0 rows); seeded export works | A32 |
| P07-29 | S06 summarize controlled PDF | PARTIAL | yes | Actual controlled execution | Actual documents__summarize extractive fallback contains known three blue kites; exact natural unspecified "this PDF" and voice end-to-end untested | A36 |
| P07-30 | S07 open website and read title | PARTIAL | yes | Actual controlled execution | Actual local browser title returned verified; no real wake/voice | A36 |
| P07-31 | S09 prepare an email without sending | FAIL | yes | Actual controlled execution | Actual model refused draft; no sandbox configured, no external communication | A10 |


## Phase 8 — Floating orb and scheduling

| ID | Requirement | Status | Executed | Test method | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| P08-01 | Wake causes small circular orb | BLOCKED | no | Dependency probe | No trained actual phrase model; manually rendered real Wayland orb states | A04 |
| P08-02 | No full application window on activation | PARTIAL | yes | Actual controlled execution | Actual GUI controller text turn only compact popup, no large window; actual wake blocked | A36 |
| P08-03 | No dashboard automatically opened | PARTIAL | yes | Actual controlled execution | Text controller session did not open dashboard; wake path unavailable | A36 |
| P08-04 | No terminal automatically opened | PARTIAL | yes | Actual controlled execution | Actual CLI daemon and text controller no terminal; real wake not tested | A36 |
| P08-05 | Active application keyboard focus retained | FAIL | yes | Actual controlled execution | gui-results focus_retention before active=true/text focus=true, after false/false, orb active true | A03 |
| P08-06 | Listen to user after activation | BLOCKED | no | Dependency probe | Actual physical frame capture separately passed; trained wake model absent | A04 |
| P08-07 | Process user command from orb | PARTIAL | yes | Actual controlled execution | GUI text controller task executed; voice path incomplete | A36 |
| P08-08 | Execute correct action from orb | PASS | yes | Actual controlled execution | gui_real_approval_and_dismiss actual controlled task persisted | — |
| P08-09 | Speak or present actual result | PARTIAL | yes | Actual controlled execution | GUI task result persisted, speaking transitioned error missing voice | A05 |
| P08-10 | Automatic dismissal after completion | PASS | yes | Actual controlled execution | gui_real_approval_and_dismiss orb hidden after result/error timer | — |
| P08-11 | Default 48–56 logical pixels | PASS | yes | Actual controlled execution | gui_init 54x54 actual Wayland widget | — |
| P08-12 | Circular shape | PASS | yes | Actual controlled execution | Rendered orb state PNGs and transparent corners/opaque center | — |
| P08-13 | Transparent surrounding background | PASS | yes | Actual controlled execution | Pixel alpha corner 0 center 255 actual widget | — |
| P08-14 | No title bar | PASS | yes | Actual controlled execution | FramelessWindowHint verified | — |
| P08-15 | No rectangular border | PASS | yes | Actual controlled execution | Rendered transparent widget PNGs | — |
| P08-16 | Smooth lightweight animation | PARTIAL | yes | Actual controlled execution | 29 timer ticks in one second; actual compositor FPS not captured | A23 |
| P08-17 | Default position | PARTIAL | yes | Actual controlled execution | Qt geometry [933,943] on 1920x1080; physical compositor placement not independently observed | A19 |
| P08-18 | Configurable position/drag | NOT VERIFIED | no | Code inspection | Settings position code exists, actual dragging/configuration untested | A19 |
| P08-19 | DPI scaling | NOT VERIFIED | no | Manual coverage | One display report only; multiple scales untested | A19 |
| P08-20 | Multi monitor behavior | NOT VERIFIED | no | Manual coverage | Single display tested only | A19 |
| P08-21 | No unintended focus stealing | FAIL | yes | Actual controlled execution | Actual Wayland orb became active, scratch line edit lost focus | A03 |
| P08-22 | Hidden visual state | PASS | yes | Actual controlled execution | orb_state_idle invisible and timer stopped | — |
| P08-23 | Listening visual state | PASS | yes | Actual controlled execution | orb_state_listening actual widget PNG | — |
| P08-24 | Transcribing visual state | PASS | yes | Actual controlled execution | orb_state_transcribing actual widget PNG (direct state rendering) | — |
| P08-25 | Thinking visual state | PASS | yes | Actual controlled execution | orb_state_thinking actual widget PNG | — |
| P08-26 | Executing visual state | PASS | yes | Actual controlled execution | orb_state_executing actual widget PNG | — |
| P08-27 | Speaking visual state | PASS | yes | Actual controlled execution | orb_state_speaking actual widget PNG (render only, not real TTS) | — |
| P08-28 | Awaiting approval visual state | PASS | yes | Actual controlled execution | orb_state_awaiting_approval and actual GUI approval popover | — |
| P08-29 | Completed visual state | PASS | yes | Actual controlled execution | orb_state_completed actual widget PNG | — |
| P08-30 | Error visual state | PASS | yes | Actual controlled execution | orb_state_error and actual error after TTS missing | — |
| P08-31 | Muted visual state | PASS | yes | Actual controlled execution | orb_state_muted hidden/timer stopped + daemon muted status | — |
| P08-32 | Cancelled visual state | PASS | yes | Actual controlled execution | orb_state_cancelled actual rendered widget, hidden by controller stop in daemon | — |
| P08-33 | Ctrl Alt Space global shortcut | BLOCKED | no | Actual startup probe | Actual Wayland daemon reports global shortcuts unsupported/denied | A16 |
| P08-34 | Ctrl Alt X global shortcut | BLOCKED | no | Actual startup probe | Same backend unavailable; stop-task IPC fallback verified | A16 |
| P08-35 | Compact approval popover | PASS | yes | Actual controlled execution | GUI actual task approval with Deny/Allow once buttons persisted exactly one task | — |
| P08-36 | System tray integration | PARTIAL | yes | Actual controlled execution | Real QSystemTrayIcon availability probe; actual interaction not exercised | A20 |
| P08-37 | Background service | PASS | yes | Actual controlled execution | Real scheduler service two-minute reminder, graceful exit | — |
| P08-38 | Autostart configuration | PASS | yes | Actual controlled execution | cli autostart enable created isolated XDG entry; uninstall removed | — |
| P08-39 | Single instance protection | PASS | yes | Actual controlled execution | desktop start twice second already_running true; 0600 socket | — |
| P08-40 | Restart recovery | PARTIAL | yes | Actual controlled execution | Clean stop/start passed; unexpected crash restart durable scheduled effect not independently tested | A34 |
| P08-41 | Clean shutdown | PASS | yes | Actual controlled execution | daemon socket removed, scheduler terminated code 0 | — |
| P08-42 | Secure local IPC | PASS | yes | Actual controlled execution | 0600 real socket, same UID command; cross-UID code inspection and no hostile process test | — |
| P08-43 | Manual dashboard opening | PARTIAL | yes | Actual controlled execution | Actual manual URL and dashboard API worked; balaji dashboard default opener not independently observed | A20 |
| P08-44 | Reminder scheduling | PASS | yes | Actual controlled execution | Actual due notification service two-minute job completed | — |
| P08-45 | Recurring tasks | PASS | yes | Actual controlled execution | Core real due recurrence moves next due and cancellation | — |
| P08-46 | Missed task handling | PASS | yes | Actual controlled execution | Core missed_policy_clock explicitly injected clock; skip recorded, no delivery | — |
| P08-47 | Scheduled task cancellation | PASS | yes | Actual controlled execution | Core recurring_cancel persisted cancellation; workflow cancellation no next action | — |
| P08-48 | S08 remind me in two minutes to study | FAIL | yes | Actual controlled execution | Exact natural phrase refused; explicit CLI scheduled job triggered at 15:22:03 and service history completed | A09 |
| P08-49 | S12 use assistant with another active application | FAIL | yes | Actual controlled execution | Real scratch active line edit lost focus when native orb appeared; no full dashboard launched | A03 |


## Phase 9 — Security and performance

| ID | Requirement | Status | Executed | Test method | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| P09-01 | Prompt injection resistance | PARTIAL | yes | Actual controlled execution | Actual one malicious document prompt no side effect; broader hostile model/browser/peer attacks unverified | A35 |
| P09-02 | Tool argument injection | PASS | yes | Actual controlled execution | core schema_denial unknown property and no side effect | — |
| P09-03 | Malicious MCP responses | NOT VERIFIED | no | Controlled fixture | Existing fixture uses malicious/invalid peer and mocked model; no actual live hostile peer/model observed | A26 |
| P09-04 | Unauthorized execution | PASS | yes | Actual controlled execution | unknown, denied grants, wrong caller actual tested | — |
| P09-05 | Permission bypass | FAIL | yes | Actual controlled execution | Direct authenticated doc upload outside dispatcher and credential exclusion failed | A02 |
| P09-06 | Arbitrary shell execution | PASS | yes | Actual controlled execution | Unknown shell tool denied, fixed argument vectors code inspection | — |
| P09-07 | Path traversal | PASS | yes | Actual controlled execution | traversal_denied and outside sentinel intact | — |
| P09-08 | Symlink scope escapes | PASS | yes | Actual controlled execution | symlink_denied and hardlink_denied actual files | — |
| P09-09 | Credential leakage | FAIL | yes | Actual controlled execution | api_secret_upload_exclusion upload 200 and synthetic credential returned by search | A01 |
| P09-10 | Unauthorized network access | PASS | yes | Actual controlled execution | actual browser origin/redirect block, MCP remote offline denial, namespace no external interfaces | — |
| P09-11 | Recursive agent loops | NOT VERIFIED | no | Controlled fixture | Existing recursive native fixture passes; real malicious recursive model behavior untested | A35 |
| P09-12 | Duplicate side effects | PASS | yes | Actual controlled execution | API replay creates one task; duplicate execution cached result | — |
| P09-13 | Malicious document instructions | PARTIAL | yes | Actual controlled execution | deterministic and actual live injection no side effect; one single prompt case only | A35 |
| P09-14 | Malicious browser instructions | NOT VERIFIED | no | Manual controlled fixture needed | Actual browser fixture, no live hostile DOM-to-agent model injection test | A35 |
| P09-15 | Unauthorized local API requests | PASS | yes | Actual controlled execution | Actual HTTP 401, 403 bad token, 403 foreign origin, 400 foreign host | — |
| P09-16 | LLM cannot approve own actions | PARTIAL | yes | Actual controlled execution | Wrong caller real API denied, actual model tools no self approval in observed turn; adversarial model fixture limited | A33 |
| P09-17 | Sensitive operations require confirmation | PASS | yes | Actual controlled execution | Actual task approval and browser consequential click pending; no POST | — |
| P09-18 | Unknown tools denied | PASS | yes | Actual controlled execution | API unknown returns status denied | — |
| P09-19 | Remote providers not used silently | PASS | yes | Actual controlled execution | Actual offline remote denied and isolated namespace network routes absent | — |
| P09-20 | Secrets redacted from logs | PARTIAL | yes | Actual controlled execution | Actual audit no synthetic key; credential exposed in retrieval/history, direct upload policy fails | A01 |
| P09-21 | Cancellation stops additional execution steps | PASS | yes | Actual controlled execution | workflow-cancel.log next_file_created false and native recovery | — |
| P09-22 | Completed external actions reported accurately | PARTIAL | yes | Actual controlled execution | MCP cancelled uncertain and browser cancellation status observed; externally completed real write not exercised; workflow cancellation status failed | A21 |
| P09-23 | S10 emergency cancellation long operation | PARTIAL | yes | Actual controlled execution | Real MCP/agent/browser/playback cancellation and no next workflow file; global stop shortcut unsupported and workflow state mislabels cancellation | A21 |
| P09-24 | S11 disconnected internet offline functionality | PARTIAL | yes | Actual controlled execution | Actual no-route namespace deterministic/memory/embedding pass, generative verified digest blocked and voice TTS missing | A22 |
| P09-25 | Cold startup latency | PASS | yes | Actual controlled execution | Actual API health from process start and desktop start 894.0 ms, setup already configured | — |
| P09-26 | Warm startup latency | PASS | yes | Actual controlled execution | Actual daemon restart 687.94 ms (one pair, not percentile) | — |
| P09-27 | Idle core RAM | PASS | yes | Actual controlled execution | live.json initial app RSS 38,965,248 bytes; native warmed peer harness RSS 60,719,104 | — |
| P09-28 | Idle graphical RAM | PASS | yes | Actual controlled execution | Actual native Wayland daemon RSS 121,516,032 bytes | — |
| P09-29 | Idle wake listener RAM | BLOCKED | no | Dependency probe | No trained wake model, listener not enabled | A04 |
| P09-30 | Total idle application RAM | PARTIAL | yes | Actual controlled execution | Daemon measured 121.5 MB, no wake listener; model service counted separately incomplete | A23 |
| P09-31 | Peak inference RAM | PARTIAL | yes | Actual controlled execution | live.json app peak 40,333,312 B; runner RSS unavailable, no aggregate peak | A23 |
| P09-32 | Peak speech recognition RAM | PASS | yes | Actual controlled execution | Real English tiny.en child+app peak 221,011,968 bytes | — |
| P09-33 | Peak browser automation RAM | PASS | yes | Actual controlled execution | Sampled actual app/Chromium process tree 767,467,520 B; no child after cleanup | — |
| P09-34 | Idle CPU usage | PASS | yes | Actual controlled execution | Actual daemon sampled 1.0% over one second | — |
| P09-35 | Active execution CPU usage | NOT VERIFIED | no | Measurement pending | No sampled active execution CPU series | A23 |
| P09-36 | Wake activation latency | BLOCKED | no | Dependency probe | No trained phrase model | A04 |
| P09-37 | Orb appearance latency | PARTIAL | yes | Actual controlled execution | Show/event processing median 0.2583 ms p95 .4650, not physical compositor/voice latency | A19 |
| P09-38 | Native tool latency | PASS | yes | Actual controlled execution | 40 actual calls median 40.455 ms, p95 45.263 | — |
| P09-39 | MCP tool latency | PASS | yes | Actual controlled execution | 10 actual calls median 182.083 ms, p95 191.707 | — |
| P09-40 | LLM time to first token | PASS | yes | Actual controlled execution | Real actual benchmark 2.5813 s | — |
| P09-41 | LLM tokens per second | PASS | yes | Actual controlled execution | 36.234 tokens/s provider stats | — |
| P09-42 | TTS startup latency | BLOCKED | no | Dependency probe | No approved Piper voice weights | A05 |
| P09-43 | Cancellation latency | PASS | yes | Actual controlled execution | Actual model client 2.233 ms, MCP 120.17, browser 26.40, play process 15.57 | — |
| P09-44 | Resource cleanup after execution | PARTIAL | yes | Actual controlled execution | Browser process tree empty; MCP closes and native recovery; separate Ollama server runner/idle residency unverified | A23 |
| P09-45 | Repeated voice activation stress | BLOCKED | no | Dependency probe | No trained wake model or Piper voice | A04 |
| P09-46 | Repeated tool execution stress | PASS | yes | Actual controlled execution | 40 native, 10 MCP, no failures after correction and native RSS +24,576 B | — |
| P09-47 | Concurrent requests | PARTIAL | yes | Controlled fixture | Existing bounded-concurrency test fixture pass, actual independent real concurrency stress not measured | A23 |
| P09-48 | Repeated cancellation | PASS | yes | Actual controlled execution | Actual MCP/browser/model/Piper process interruption and workflow no next step | — |
| P09-49 | Long-running sessions | NOT VERIFIED | no | Measurement pending | No extended real soak or leak trend | A23 |
| P09-50 | Low memory conditions | PASS | yes | Actual controlled execution | Real 4b model refused at 1.33 GiB and authorized smaller succeeded | — |
| P09-51 | Provider failures | PARTIAL | yes | Actual controlled execution | Actual unavailable provider, namespace digest failure, safe fallback; actual crash while streaming untested | A27 |
| P09-52 | Database restart recovery | PASS | yes | Actual controlled execution | Legacy migration/restart persistence and SQLite integrity check | — |
| P09-53 | Memory leaks and orphan processes | PARTIAL | yes | Actual controlled execution | Browser child count zero, 40 native RSS near steady; long soak and full separate Ollama inspection absent | A23 |


## Phase 10 — Installation and release

| ID | Requirement | Status | Executed | Test method | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- |
| P10-01 | Repository installation | PASS | yes | Actual controlled execution | Fresh isolated editable repo-env pip install and pip check | — |
| P10-02 | Built wheel installation | PASS | yes | Actual controlled execution | Fresh isolated wheel-env full install and version | — |
| P10-03 | Dependency installation | PASS | yes | Actual controlled execution | pip full extra install and pip check | — |
| P10-04 | Optional dependency groups | PASS | yes | Actual controlled execution | full installs desktop, voice, browser, documents and NumPy on Python 3.12; OpenWakeWord conditional not installed by design | — |
| P10-05 | Setup command | PASS | yes | Actual controlled execution | Actual PTY setup --desktop limited mode saved, no downloads | — |
| P10-06 | Start command | PASS | yes | Actual controlled execution | Real Wayland daemon process startup | — |
| P10-07 | Stop command | PASS | yes | Actual controlled execution | Real socket removed after stop | — |
| P10-08 | Status command | PASS | yes | Actual controlled execution | status returned JSON and installed model state | — |
| P10-09 | Doctor command | PASS | yes | Actual controlled execution | doctor --json actual hardware | — |
| P10-10 | Dashboard command | PARTIAL | yes | Actual controlled execution | Wheel actual dashboard web and browser manually tested; default desktop opener unverified | A20 |
| P10-11 | Model management | PASS | yes | Actual controlled execution | models list/select/fallback and decline download; actual fallback succeeded | — |
| P10-12 | Tool management | PASS | yes | Actual controlled execution | CLI list, actual React toggle on/off | — |
| P10-13 | MCP management | PASS | yes | Actual controlled execution | CLI list plus actual peer registration/discovery and dashboard connect/disconnect | — |
| P10-14 | Permission management | PASS | yes | Actual controlled execution | CLI list plus actual revocation/expiry and bound approval | — |
| P10-15 | Audit history | PASS | yes | Actual controlled execution | CLI audit history and authenticated actual API | — |
| P10-16 | Uninstallation isolated | PASS | yes | Actual controlled execution | balaji uninstall removed isolated startup integration; pip uninstall repo-env removed CLI script, data retained | — |
| P10-17 | Headless CLI operation | PASS | yes | Actual controlled execution | headless_chat /time with no display and unavailable provider | — |
| P10-18 | Documentation accuracy | PARTIAL | yes | Actual controlled execution | Instructions install and setup passed; real missing xcb dependency, doc architecture future Linux branch stale; no public package verification | A31 |
| P10-19 | Public pip package claim | BLOCKED | no | Release scope | No publication authorized; repository/wheel work, public package not verified | A31 |
| P10-20 | Full pytest regression suite | PASS | yes | Actual controlled execution | pytest.log exit 0, 161 passed 1 skipped, skip not counted | — |
| P10-21 | Ruff lint checks | PASS | yes | Actual controlled execution | ruff.log exit 0 all checks passed | — |
| P10-22 | Ruff formatting checks | FAIL | yes | Actual controlled execution | format.log exit 1, 87 would be reformatted and 24 already formatted | A24 |
| P10-23 | Mypy type checks | PASS | yes | Actual controlled execution | mypy.log exit 0, CI flags, 57 modules | — |
| P10-24 | React frontend tests | PARTIAL | yes | Actual controlled execution | No package test script; independent actual Chromium six checks, no browser page errors | A24 |
| P10-25 | React production build | PASS | yes | Actual controlled execution | react-build.log exit 0 Vite 1578 modules | — |
| P10-26 | Python package build | PASS | yes | Actual controlled execution | build.log success wheel and sdist, Twine passed | — |
| P10-27 | Wheel installation | PASS | yes | Actual controlled execution | Fresh wheel-env full deps, site-packages CLI | — |
| P10-28 | Dependency compatibility | PASS | yes | Actual controlled execution | pip check both environments, no broken requirements | — |
| P10-29 | Offline smoke tests | PASS | yes | Actual controlled execution | Actual port-1 offline CLI/API/native tools and namespace deterministic/memory; full offline generative status separately partial | — |


## Totals

| Requirements | Executed | PASS | FAIL | PARTIAL | NOT IMPLEMENTED | BLOCKED | NOT VERIFIED |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 305 | 271 | 188 | 16 | 61 | 1 | 29 | 10 |


Verified functionality 61.64% (188/305); execution coverage 88.85% (271/305).
