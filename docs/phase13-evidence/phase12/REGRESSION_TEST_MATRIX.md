# Phase 12 regression test matrix

[Current evidence](phase12-evidence/) and [retained observations](regression-evidence/). The original audit and Phase 11 statuses are preserved in separate columns.

## Phase 1

| ID | Requirement | Original | Phase 11 | Phase 12 | Executed | Evidence and limits |
|---|---|---|---|---|---|---|
| P01-01 | Fresh isolated installation | PASS | PASS | PASS | yes | Phase 11 retained. install-repo.log, install-wheel.log, both code 0 |
| P01-02 | Wheel installation | PASS | PASS | PASS | yes | Phase 11 retained. Fresh wheel-env [full], pip check, version 0.1.0 |
| P01-03 | CLI startup | PASS | PASS | PASS | yes | Phase 11 retained. cli-results.jsonl headless_chat and doctor/status |
| P01-04 | FastAPI startup | PASS | PASS | PASS | yes | Phase 11 retained. api-results.jsonl api_startup, actual loopback health |
| P01-05 | React dashboard startup | PASS | PASS | PASS | yes | Phase 11 retained. api-results.jsonl react_start/react_native, real Chromium |
| P01-06 | SQLite initialization | PASS | PASS | PASS | yes | Phase 11 retained. core-results.jsonl database_init/sqlite_integrity |
| P01-07 | SQLite migrations | PASS | PASS | PASS | yes | Phase 11 retained. cli-results.jsonl legacy_db_migrate, HEAD schema synthetic rows preserved |
| P01-08 | Existing database compatibility | PASS | PASS | PASS | yes | Phase 11 retained. legacy_db_migrate with legacy notes/tasks and integrity ok |
| P01-09 | Configuration loading | PASS | PASS | PASS | yes | Phase 11 retained. setup-session.log settings saved, status and config |
| P01-10 | Hardware detection | PASS | PASS | PASS | yes | Phase 11 retained. doctor.json summary, OS/RAM/CPU/display match host |
| P01-11 | Dependency detection | PARTIAL | PASS | PASS | yes | Phase 11 retained. doctor.json identifies Qt, xcb-cursor, wl-copy/paste and selected backend; real dependency provisioning tested |
| P01-12 | Diagnostic commands | PASS | PASS | PASS | yes | Phase 11 retained. Installed doctor --json/status code 0 |
| P01-13 | Offline startup | PASS | PASS | PASS | yes | Phase 11 retained. setup-session.log limited mode, headless_chat local commands |
| P01-14 | Error handling | PASS | PASS | PASS | yes | Phase 11 retained. cli-results.jsonl bad_settings and missing provider diagnostic |
| P01-15 | Clean shutdown | PASS | PASS | PASS | yes | Phase 11 retained. backend.log shows application shutdown complete; daemon socket removed |
| P01-16 | Restart recovery | PASS | PASS | PASS | yes | Phase 11 retained. desktop_cli_daemon_restart and legacy rows; clean restart tested |

## Phase 2

| ID | Requirement | Original | Phase 11 | Phase 12 | Executed | Evidence and limits |
|---|---|---|---|---|---|---|
| P02-01 | Ollama connectivity | PASS | PASS | PASS | yes | Phase 11 retained. live.json completed; installed_models in live-agent.jsonl |
| P02-02 | Actual local model inference | PASS | PASS | PASS | yes | Phase 11 retained. namespace-live-retry.json verified model actual no-route generation |
| P02-03 | Model discovery | PASS | PASS | PASS | yes | Phase 11 retained. live-agent.jsonl installed_models, CLI models list verified |
| P02-04 | Hardware-aware selection/admission | PASS | PASS | PASS | yes | Phase 11 retained. no-fallback.json 4b refused; authorized-fallback.json 0.6b succeeded |
| P02-05 | Streaming responses | PASS | PASS | PASS | yes | Phase 11 retained. live_agent_stream_cancel first token; api_stream |
| P02-06 | Context management | PARTIAL | PARTIAL | PARTIAL | yes | budget.log tested 100 turns with 512, 1024 and 2048 token budgets, preservation and overflow refusal. dataset.log recovered a label after 40 intervening turns. Provider token counts remain unmeasured. |
| P02-07 | Token budgeting | PARTIAL | PARTIAL | PARTIAL | yes | budget.log tested 100 turns with 512, 1024 and 2048 token budgets, preservation and overflow refusal. dataset.log recovered a label after 40 intervening turns. Provider token counts remain unmeasured. |
| P02-08 | Conversation continuity | FAIL | PASS | PASS | yes | dataset.log explicit label recall after restart and 40 turns. pdf.log demonstrates a document reference across restart. Three concurrent sessions isolated in test_phase12.py. |
| P02-09 | Fallback authorization | PASS | PARTIAL | PARTIAL | yes | Phase 11 retained. Authorization persisted; actual retry at 1.19 GiB failed safely for both target and fallback; baseline had successful smaller model |
| P02-10 | Inference cancellation | PASS | PASS | PASS | yes | Phase 11 retained. namespace-live-retry.json client acknowledgement .759ms and recovery |
| P02-11 | Timeout handling | PARTIAL | PARTIAL | PARTIAL | yes | live.log startup failure, isolated Ollama restart and rediscovery, safe memory refusal. test_provider_process_dies_in_stream_then_recovers exercised real TCP process exit in a protocol fixture. Actual Qwen generation unavailable. |
| P02-12 | Recovery after model failure | PARTIAL | PARTIAL | PARTIAL | yes | live.log startup failure, isolated Ollama restart and rediscovery, safe memory refusal. test_provider_process_dies_in_stream_then_recovers exercised real TCP process exit in a protocol fixture. Actual Qwen generation unavailable. |
| P02-13 | Recovery after cancellation | PASS | PASS | PASS | yes | Phase 11 retained. namespace-live-retry.json recovery generation 1.804s |
| P02-14 | Resource cleanup | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Phase 11 actual controlled feature(s) and original regression fixture repeated; Model-runner aggregate RSS/active CPU and long soak/physical wake stress incomplete. |
| P02-15 | Deterministic commands without Ollama | PASS | PASS | PASS | yes | Phase 11 retained. api_offline_chat, time, headless_chat with port 1 |
| P02-16 | Offline inference (no external network) | PARTIAL | PASS | PASS | yes | Phase 11 retained. namespace-live-retry.json verified manifest + all local blobs; isolated loopback-only real qwen3 generation/cancel/recovery |

## Phase 3

| ID | Requirement | Original | Phase 11 | Phase 12 | Executed | Evidence and limits |
|---|---|---|---|---|---|---|
| P03-01 | Tool SDK | PASS | PASS | PASS | yes | Phase 11 retained. peer/core registry actual tool calls and package runtime |
| P03-02 | Tool registration | PASS | PASS | PASS | yes | Phase 11 retained. peer real registered stdio and native registry, fixture approved hash |
| P03-03 | Dynamic discovery | PASS | PASS | PASS | yes | Phase 11 retained. approval-discovery.log 2 tools, 1 resource, 1 prompt, protocol 2025-11-25 |
| P03-04 | Schema validation | PASS | PASS | PASS | yes | Phase 11 retained. core schema_denial and API invalid or unknown invocation |
| P03-05 | Native tool execution | PASS | PASS | PASS | yes | Phase 11 retained. peer native_repeat_perf and native operations |
| P03-06 | MCP client initialization | PASS | PASS | PASS | yes | Phase 11 retained. approval-discovery.log real initialized stdio |
| P03-07 | Local MCP connection | PASS | PASS | PASS | yes | Phase 11 retained. mcp_echo and React connect/disconnect |
| P03-08 | Remote MCP authorization | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Phase 11 actual controlled feature(s) and original regression fixture repeated; Real external secure keyring and hostile peer end-to-end unavailable without sandbox configuration. |
| P03-09 | MCP tool discovery | PASS | PASS | PASS | yes | Phase 11 retained. approval-discovery.log exact tool IDs |
| P03-10 | Actual MCP tool execution | PASS | PASS | PASS | yes | Phase 11 retained. peer-results mcp_echo, local actual "audit-probe" |
| P03-11 | MCP server functionality | PASS | PASS | PASS | yes | Phase 11 retained. public_mcp real stdio export and deny unexported |
| P03-12 | Capability routing | PARTIAL | PASS | PASS | yes | Phase 11 retained. live-agent.jsonl time/memory/reminder and draft natural intent regression, peer-final.jsonl real MCP route |
| P03-13 | Permission enforcement | PASS | PASS | PASS | yes | Phase 11 retained. api_bound_approval, permission_expire_revoke, denied unknown and scoped roots |
| P03-14 | Approval workflow | PASS | PASS | PASS | yes | Phase 11 retained. api_bound_approval real different caller 404 and correct approval creates one task |
| P03-15 | Permission revocation | PASS | PASS | PASS | yes | Phase 11 retained. peer-final and security tests explicitly revoke authorization |
| P03-16 | Permission expiration | PASS | PASS | PASS | yes | Phase 11 retained. peer expired grant denied with expired timestamp |
| P03-17 | Execution state transitions | PASS | PASS | PASS | yes | Phase 11 retained. Actual execution histories, verified writes and approval sequence |
| P03-18 | Tool cancellation | PASS | PASS | PASS | yes | Phase 11 retained. mcp_cancel_recover 120.17 ms, recovered echo |
| P03-19 | Tool timeout | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. native launch now returns <1s instead of timeout; deadline fixtures pass, actual real provider timeouts not forced |
| P03-20 | Duplicate execution prevention | PASS | PASS | PASS | yes | Phase 11 retained. api_bound_approval replay returns cached response, single task row |
| P03-21 | Observe act verify execution | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. GTK entry readback and browser click/file/tab independent verifier pass; unsupported frame focus remains |
| P03-22 | Audit logging | PASS | PASS | PASS | yes | Phase 11 retained. api_audit real audit/executions, file/native lifecycle |
| P03-23 | Secret redaction | PARTIAL | PASS | PASS | yes | Phase 11 retained. api-results.jsonl synthetic key upload rejected, no secret in audit; security tests redact retrieval/history; legacy scrub explicit |
| P03-24 | No execution path bypasses central permissions | FAIL | PARTIAL | PARTIAL | yes | Phase 11 retained. Confirmed direct upload bypass fixed; actual denied upload and lifecycle verification, broader hostile peer/endpoint coverage remains |
| P03-25 | Remote authenticated TLS test | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Phase 11 actual controlled feature(s) and original regression fixture repeated; Real external secure keyring and hostile peer end-to-end unavailable without sandbox configuration. |

## Phase 4

| ID | Requirement | Original | Phase 11 | Phase 12 | Executed | Evidence and limits |
|---|---|---|---|---|---|---|
| P04-01 | Linux distribution desktop display detection | PASS | PASS | PASS | yes | Phase 11 retained. elementary 8.1 Pantheon Wayland host vs doctor |
| P04-02 | Open an installed application | PARTIAL | PASS | PASS | yes | Phase 11 retained. linux-final.jsonl actual XDG fixture launch 312 ms and observed GTK window; prior VS Code already running |
| P04-03 | Open a folder | FAIL | PARTIAL | PARTIAL | yes | desktop.log FileManager1 offers ShowFolders but no open-location property. Prior launch accepted, window identity uncertain. |
| P04-04 | Detect application window | PASS | PASS | PASS | yes | Phase 11 retained. actual_atspi_inspect returned fixture frame |
| P04-05 | Switch between applications | FAIL | BLOCKED | BLOCKED | yes | Phase 11 retained. linux-final.jsonl native Wayland frame grab_focus accepted=false; no supported compositor activation |
| P04-06 | Read accessible UI elements | PARTIAL | PASS | PASS | yes | Phase 11 retained. linux-final.jsonl actual proper GI Atspi.Text.get_text readback QA authorized value and write verification completed |
| P04-07 | Click accessible button | PASS | PASS | PASS | yes | Phase 11 retained. atspi_click observed clicked.marker with entered synthetic text |
| P04-08 | Enter text | PARTIAL | PASS | PASS | yes | Phase 11 retained. linux-final.jsonl actual proper GI Atspi.Text.get_text readback QA authorized value and write verification completed |
| P04-09 | Read permitted clipboard content | BLOCKED | PASS | PASS | yes | Phase 11 retained. clipboard.log actual wl-copy/read exact synthetic marker/paste into GTK entry verified; user explicitly approved temporary clipboard replacement |
| P04-10 | Copy authorized clipboard | BLOCKED | PASS | PASS | yes | Phase 11 retained. clipboard.log actual wl-copy/read exact synthetic marker/paste into GTK entry verified; user explicitly approved temporary clipboard replacement |
| P04-11 | Paste authorized content | BLOCKED | PASS | PASS | yes | Phase 11 retained. clipboard.log actual wl-copy/read exact synthetic marker/paste into GTK entry verified; user explicitly approved temporary clipboard replacement |
| P04-12 | Search files | PASS | PASS | PASS | yes | Phase 11 retained. file_find actual path |
| P04-13 | Read files | PASS | PASS | PASS | yes | Phase 11 retained. file_read actual bytes |
| P04-14 | Create files | PASS | PASS | PASS | yes | Phase 11 retained. file_create actual bytes and verify |
| P04-15 | Rename files | PASS | PASS | PASS | yes | Phase 11 retained. file_move renamed note to renamed.txt |
| P04-16 | Move files | PASS | PASS | PASS | yes | Phase 11 retained. file_move moved across folders and preserves content |
| P04-17 | Manage authorized directories | PASS | PASS | PASS | yes | Phase 11 retained. folder_create and scope approval, unauthorized write denied |
| P04-18 | Battery information | PASS | PASS | PASS | yes | Phase 11 retained. ram_cpu_disk_battery actual psutil data; percentage or explicit unavailable |
| P04-19 | CPU information | PASS | PASS | PASS | yes | Phase 11 retained. same live psutil CPU field |
| P04-20 | RAM information | PASS | PASS | PASS | yes | Phase 11 retained. same live byte comparison within 128 MiB sampling tolerance |
| P04-21 | Disk information | PASS | PASS | PASS | yes | Phase 11 retained. live disk total match |
| P04-22 | Supported volume control | PASS | PASS | PASS | yes | Phase 11 retained. volume_set_existing re-applied existing volume and independently verified, no level change |
| P04-23 | X11 separate environment | BLOCKED | PARTIAL | PARTIAL | yes | Phase 11 retained. XWayland xcb dependency Ubuntu package extracted user-locally, real orb test succeeds; native X11 login session unavailable |
| P04-24 | Wayland operations | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Real Wayland AT-SPI read/click/enter and clipboard pass; switch-window unsupported; XWayland orb focus tested |
| P04-25 | S02 spoken open VS Code | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual scratch GTK application launches; baseline VS Code already open; no wake activation |
| P04-26 | S03 spoken available RAM | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Natural available RAM paraphrases actual command/OS bytes pass; no physical wake |

## Phase 5

| ID | Requirement | Original | Phase 11 | Phase 12 | Executed | Evidence and limits |
|---|---|---|---|---|---|---|
| P05-01 | Short term memory | FAIL | PASS | PASS | yes | dataset.log explicit label recall after restart and 40 turns. pdf.log demonstrates a document reference across restart. Three concurrent sessions isolated in test_phase12.py. |
| P05-02 | Long term memory | PASS | PASS | PASS | yes | Phase 11 retained. memory_persistence_dedup actual note retrieved via subprocess |
| P05-03 | Working memory interaction context | PARTIAL | PASS | PASS | yes | dataset.log explicit label recall after restart and 40 turns. pdf.log demonstrates a document reference across restart. Three concurrent sessions isolated in test_phase12.py. |
| P05-04 | Episodic memory | PASS | PASS | PASS | yes | Phase 11 retained. memory_episode/episode_recall and extra-memory.log automatic episode |
| P05-05 | Memory persists after restart | PASS | PASS | PASS | yes | Phase 11 retained. core-results.jsonl real subprocess note persisted |
| P05-06 | Memory updates | PASS | PASS | PASS | yes | dataset.log verified an updated value with stale fact excluded. Phase 11 ID-based mutations retained. |
| P05-07 | Memory deletion | PASS | PASS | PASS | yes | Phase 11 retained. memory_delete and deleted_recall empty |
| P05-08 | Memory export | PASS | PASS | PASS | yes | Phase 11 retained. memory_export JSON parsed |
| P05-09 | Duplicate detection | PARTIAL | PASS | PASS | yes | Phase 11 retained. Duplicate create and update conflict regression passes; Python remains one row |
| P05-10 | Relevant memory retrieval | PASS | PASS | PASS | yes | Phase 11 retained. memory_recall actual matched query |
| P05-11 | Context-aware retrieval | PASS | PASS | PASS | yes | Phase 11 retained. extra-memory.log actual auto-memory reply Python with opt-in settings |
| P05-12 | Document indexing | PASS | PASS | PASS | yes | Phase 11 retained. index_all actual approved files |
| P05-13 | Incremental indexing | PASS | PASS | PASS | yes | Phase 11 retained. index_unchanged 0 added, >=7 unchanged |
| P05-14 | Modified document synchronization | PASS | PASS | PASS | yes | Phase 11 retained. index_modify_delete new marker retrieved and old marker absent |
| P05-15 | Deleted document synchronization | PASS | PASS | PASS | yes | Phase 11 retained. index_modify_delete deleted markdown marker absent |
| P05-16 | Local embeddings | PASS | PASS | PASS | yes | Phase 11 retained. embedding.log actual nomic-embed-text 768 dimensions and semantic ranking |
| P05-17 | Keyword fallback | PASS | PASS | PASS | yes | Phase 11 retained. real offline rag.retrieve unique markers with provider port 1 |
| P05-18 | Source attribution | PARTIAL | PASS | PASS | yes | Phase 11 retained. test_index_provenance_distinguishes_same_basename two exact indexed paths with same basename and source identity |
| P05-19 | Retrieval accuracy | PASS | PASS | PASS | yes | Phase 11 retained. All seven unique test markers top hit, actual semantic ranking sample |
| P05-20 | TXT processing | PASS | PASS | PASS | yes | Phase 11 retained. retrieve_quasartext |
| P05-21 | PDF processing | PASS | PASS | PASS | yes | Phase 11 retained. retrieve_quasarpdf; actual parsed PDF |
| P05-22 | DOCX processing | PASS | PASS | PASS | yes | Phase 11 retained. retrieve_quasardocx; actual parser |
| P05-23 | CSV processing | PASS | PASS | PASS | yes | Phase 11 retained. retrieve_quasarcsv |
| P05-24 | XLSX processing | PASS | PASS | PASS | yes | Phase 11 retained. retrieve_quasarxlsx; actual parser |
| P05-25 | Markdown processing | PASS | PASS | PASS | yes | Phase 11 retained. retrieve_quasarmarkdown |
| P05-26 | Python source processing | PASS | PASS | PASS | yes | Phase 11 retained. retrieve_quasarpython |
| P05-27 | Deleted memory absent from recall | PASS | PASS | PASS | yes | Phase 11 retained. memory_deleted_recall and extra-memory deleted=[] |
| P05-28 | Deleted document absent from retrieval | PASS | PASS | PASS | yes | Phase 11 retained. index_modify_delete checks both old markers |
| P05-29 | Unauthorized directory index denial | PASS | PASS | PASS | yes | Phase 11 retained. index_unauthorized |
| P05-30 | Memory expiration | PARTIAL | PASS | PASS | yes | Phase 11 retained. resume-targeted.log, test_real_time_memory_expiry. SQLite note and episode visible before wall-clock deadline, both absent afterwards and purge confirmed. |
| P05-31 | Automatic episodic context | PARTIAL | PARTIAL | PARTIAL | yes | target-final.log verifies explicit episode recall and session filtering. Automatic Qwen answer quality unavailable. |
| P05-32 | S04 remember Python across restart then delete | FAIL | PARTIAL | PARTIAL | yes | Phase 11 retained. Exact natural remember Python saves after approval, real database restart retrieval/delete via core driver; no physical wake |

## Phase 6

| ID | Requirement | Original | Phase 11 | Phase 12 | Executed | Evidence and limits |
|---|---|---|---|---|---|---|
| P06-01 | Actual microphone device | PASS | PASS | PASS | yes | Phase 11 retained. voice-results.jsonl actual mic stream and PCM device sampling, no ambient transcription |
| P06-02 | Actual speaker output | BLOCKED | PASS | PASS | yes | Phase 11 retained. voice-provisioned.log actual Piper synthesis 0.867s, actual playback 4.493s; user confirmed audio audible and clear |
| P06-03 | Wake-word detection | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. wake-synthetic.json 24 positive/24 negative held-out, 3 misses and 18 false activations; human calibration declined; unsafe model disabled |
| P06-04 | Hey Balaji activation | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. wake-synthetic.json 24 positive/24 negative held-out, 3 misses and 18 false activations; human calibration declined; unsafe model disabled |
| P06-05 | Standalone Balaji activation when configured | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. wake-synthetic.json 24 positive/24 negative held-out, 3 misses and 18 false activations; human calibration declined; unsafe model disabled |
| P06-06 | Push-to-talk | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual mic capture + STT + TTS verified separately, XWayland text-input spoken result; full physical speech command not executed |
| P06-07 | Voice activity detection | PASS | PASS | PASS | yes | Phase 11 retained. Real VAD on controlled PCM, 53760 captured bytes |
| P06-08 | Silence detection | PASS | PASS | PASS | yes | Phase 11 retained. Actual VAD controlled silence produces empty result and cutoff |
| P06-09 | English transcription | PASS | PASS | PARTIAL | yes | Phase 11 synthetic English reference matched. New Piper to tiny.en run in whisper.log returned Wife is the current time for What is the current time. One substitution in five words. |
| P06-10 | Hindi transcription | BLOCKED | FAIL | FAIL | yes | Phase 11 retained. voice-provisioned.log and resume-stt.log. Tiny failed the synthetic phrase with explicit language, auto, no fallback and neutral prompt. |
| P06-11 | Marathi transcription | BLOCKED | FAIL | FAIL | yes | Phase 11 retained. voice-provisioned.log and resume-stt.log. Tiny failed the synthetic phrase with explicit language, auto, no fallback and neutral prompt. |
| P06-12 | Local text-to-speech | BLOCKED | PASS | PASS | yes | Phase 11 retained. voice-provisioned.log actual Piper synthesis 0.867s, actual playback 4.493s; user confirmed audio audible and clear |
| P06-13 | Audio playback | PARTIAL | PASS | PASS | yes | Phase 11 retained. voice-provisioned.log actual Piper synthesis 0.867s, actual playback 4.493s; user confirmed audio audible and clear |
| P06-14 | Voice interruption | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. piper-cancel.log actual playback cancelled in 10.92 ms and recovery played; physical wake barge-in still unavailable |
| P06-15 | Microphone mute | PASS | PASS | PASS | yes | Phase 11 retained. voice_muted state and actual daemon muted IPC |
| P06-16 | Background noise handling | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | no | Phase 11 retained. Synthetic training noise only; user declined human calibration |
| P06-17 | Temporary recording cleanup | PASS | PASS | PASS | yes | Phase 11 retained. Device capture temp dir removed; stream frames discarded |
| P06-18 | Self activation prevention | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | no | Phase 11 retained. Physical microphone plus evaluated wake model absent; self-trigger suppression requires genuine phrase tests |
| P06-19 | Recovery after microphone failure | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual capture and invalid-device reported; no physical speech recovery turn following device error |
| P06-20 | Recovery after audio output failure | BLOCKED | PASS | PASS | yes | Phase 11 retained. Actual Piper speech cancellation and subsequent playback recovered; missing-model fallback returns visible result, not all device failure modes tested |
| P06-21 | Wake detection latency | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. No safe human-validated wake model; acoustic latency unmeasured |
| P06-22 | False activation rate | BLOCKED | PARTIAL | PARTIAL | yes | Phase 11 retained. Synthetic held-out wake FPR 75%, missed 12.5%; not accepted real phrase accuracy |
| P06-23 | Missed activation rate | BLOCKED | PARTIAL | PARTIAL | yes | Phase 11 retained. Synthetic held-out wake FPR 75%, missed 12.5%; not accepted real phrase accuracy |
| P06-24 | Speech recognition accuracy labeled sample | PARTIAL | PARTIAL | PARTIAL | yes | Prior Hindi and Marathi samples failed. One previous synthetic English match and one new 1/5 substitution in whisper.log. No estimate of human accuracy. |
| P06-25 | Speech-to-text latency | PASS | PASS | PASS | yes | Phase 11 retained. actual_english_stt 0.518 s on 2.132 s synthetic clip |
| P06-26 | Text-to-speech latency | BLOCKED | PASS | PASS | yes | Phase 11 retained. voice-provisioned.log actual Piper synthesis 0.867s, actual playback 4.493s; user confirmed audio audible and clear |
| P06-27 | Interruption latency | PASS | PASS | PASS | yes | Phase 11 retained. actual_playback_process_interrupt 15.57 ms for silent WAV process |
| P06-28 | S01 spoken current time with orb/dismissal | FAIL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual natural current time, visible XWayland orb and spoken result/dismissal passed using text; physical Hey Balaji trigger absent |

## Phase 7

| ID | Requirement | Original | Phase 11 | Phase 12 | Executed | Evidence and limits |
|---|---|---|---|---|---|---|
| P07-01 | Browser launch | PASS | PASS | PASS | yes | Phase 11 retained. Actual local headless Chromium through wheel browser_launch_title |
| P07-02 | Website navigation | PASS | PASS | PASS | yes | Phase 11 retained. browser_launch_title and recover_navigation real page |
| P07-03 | Tab management | PASS | PASS | PASS | yes | Phase 11 retained. browser_tab_new, tabs, switch, close actual controlled profile |
| P07-04 | DOM inspection | PASS | PASS | PASS | yes | Phase 11 retained. browser_read title text links |
| P07-05 | Accessibility-based interaction | PASS | PASS | PASS | yes | Phase 11 retained. browser_inspect aria snapshot and browser_click_observed marker |
| P07-06 | Form filling | PASS | PASS | PASS | yes | Phase 11 retained. browser_fill independently verified value |
| P07-07 | Structured information extraction | PASS | PASS | PASS | yes | Phase 11 retained. browser_read returned title URL and links |
| P07-08 | Authorized download | PASS | PASS | PASS | yes | Phase 11 retained. browser_download actual bytes match |
| P07-09 | Authorized upload | PASS | PASS | PASS | yes | Phase 11 retained. browser_upload and browser_upload_observed filename |
| P07-10 | Browser session management | PARTIAL | PASS | PASS | yes | Phase 11 retained. peer-final.jsonl tabs and close, resume-browser.log. Two independent Python and Chromium launches with one isolated profile. HttpOnly cookie set and read on loopback. |
| P07-11 | Browser cancellation | PASS | PASS | PASS | yes | Phase 11 retained. peer-final.jsonl 14.58ms acknowledgement and recovery |
| P07-12 | Browser failure recovery | PASS | PASS | PASS | yes | Phase 11 retained. browser_redirect_block then approved navigation succeeded |
| P07-13 | Observe-act-verify execution | PARTIAL | PASS | PASS | yes | Phase 11 retained. peer-final.jsonl real click DOM marker, browser file hash, selection, tabs and close now independently verified in tool lifecycle |
| P07-14 | Create TXT | PASS | PASS | PASS | yes | Phase 11 retained. generate_txt parsed file |
| P07-15 | Create DOCX | PASS | PASS | PASS | yes | Phase 11 retained. generate_docx parsed paragraphs |
| P07-16 | Create PDF | PASS | PASS | PASS | yes | Phase 11 retained. generate_pdf parsed pages |
| P07-17 | Create XLSX | PASS | PASS | PASS | yes | Phase 11 retained. core generate_xlsx and new empty-store workbook regression reopened with five suggested rows |
| P07-18 | Create CSV | NOT IMPLEMENTED | PASS | PASS | yes | Phase 11 retained. CSV generation, quoted commas and neutralized formula strings reopened in csv.reader, real core generate_csv succeeds |
| P07-19 | Email integration | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. Phase 11: BLOCKED. No sandbox external credentials/accounts; configure exact authorized peers and inspect provider IDs. |
| P07-20 | Calendar integration | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. Phase 11: BLOCKED. No sandbox external credentials/accounts; configure exact authorized peers and inspect provider IDs. |
| P07-21 | Messaging integration | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. Phase 11: BLOCKED. No sandbox external credentials/accounts; configure exact authorized peers and inspect provider IDs. |
| P07-22 | GitHub integration | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. Phase 11: BLOCKED. No sandbox external credentials/accounts; configure exact authorized peers and inspect provider IDs. |
| P07-23 | Task management | PASS | PASS | PASS | yes | Phase 11 retained. Core real tasks/approval and generated task workbook |
| P07-24 | Reusable workflow execution | PASS | PASS | PASS | yes | Phase 11 retained. workflow_and_failure first workflow creates actual file and reads it |
| P07-25 | Workflow failure recovery | PASS | PASS | PASS | yes | Phase 11 retained. workflow_and_failure stops second step after attempted overwrite, subsequent operations usable |
| P07-26 | Browser search | PASS | PASS | PASS | yes | Phase 11 retained. browser_search_configured against local endpoint |
| P07-27 | Manual sign-in/CAPTCHA handling | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Profile cookie survived restart. SSO and CAPTCHA handoff still need a sandbox account. |
| P07-28 | S05 create Excel with five daily tasks | FAIL | PARTIAL | PARTIAL | yes | Phase 11 retained. Exact empty-store Excel request generates valid 5 task rows in regression; spoken trigger absent |
| P07-29 | S06 summarize controlled PDF | PARTIAL | PARTIAL | PARTIAL | yes | pdf.log real PDF found, selected across restart and summarized by local extractive fallback. Approved write verified. Spoken activation deferred. |
| P07-30 | S07 open website and read title | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual local site title verified, no physical wake |
| P07-31 | S09 prepare an email without sending | FAIL | PARTIAL | PARTIAL | yes | Phase 11 retained. live-agent.jsonl actual local subject/body draft generated, no send; real sandbox draft provider unavailable |

## Phase 8

| ID | Requirement | Original | Phase 11 | Phase 12 | Executed | Evidence and limits |
|---|---|---|---|---|---|---|
| P08-01 | Wake causes small circular orb | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. Wake phrase model not accepted; XWayland orb and push-to-talk separately operate |
| P08-02 | No full application window on activation | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. orb-spoken-turn.log actual text activation small orb, no dashboard/terminal; physical wake still blocked |
| P08-03 | No dashboard automatically opened | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. orb-spoken-turn.log actual text activation small orb, no dashboard/terminal; physical wake still blocked |
| P08-04 | No terminal automatically opened | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. orb-spoken-turn.log actual text activation small orb, no dashboard/terminal; physical wake still blocked |
| P08-05 | Active application keyboard focus retained | FAIL | PASS | PASS | yes | Phase 11 retained. xwayland-focus.log and orb-spoken-turn.log scratch editor focus retained, visible orb inactive; native Wayland safe notification fallback also retained focus |
| P08-06 | Listen to user after activation | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. Wake phrase model not accepted; XWayland orb and push-to-talk separately operate |
| P08-07 | Process user command from orb | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual natural text from orb routed to time and spoken result; physical wake/STT integrated journey incomplete |
| P08-08 | Execute correct action from orb | PASS | PASS | PASS | yes | Phase 11 retained. gui_real_approval_and_dismiss actual controlled task persisted |
| P08-09 | Speak or present actual result | PARTIAL | PASS | PASS | yes | Phase 11 retained. orb-spoken-turn.log actual spoken time, Piper heard by operator in independent audio check |
| P08-10 | Automatic dismissal after completion | PASS | PASS | PASS | yes | Phase 11 retained. gui_real_approval_and_dismiss orb hidden after result/error timer |
| P08-11 | Default 48–56 logical pixels | PASS | PASS | PASS | yes | Phase 11 retained. gui_init 54x54 actual Wayland widget |
| P08-12 | Circular shape | PASS | PASS | PASS | yes | Phase 11 retained. Rendered orb state PNGs and transparent corners/opaque center |
| P08-13 | Transparent surrounding background | PASS | PASS | PASS | yes | Phase 11 retained. Pixel alpha corner 0 center 255 actual widget |
| P08-14 | No title bar | PASS | PASS | PASS | yes | Phase 11 retained. FramelessWindowHint verified |
| P08-15 | No rectangular border | PASS | PASS | PASS | yes | Phase 11 retained. Rendered transparent widget PNGs |
| P08-16 | Smooth lightweight animation | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual XWayland timer 32 ticks/s; hidden stops timer; compositor display FPS not sampled |
| P08-17 | Default position | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual xcb location [760,768] in reported geometry; multi-monitor compositor positioning not tested |
| P08-18 | Configurable position/drag | NOT VERIFIED | NOT VERIFIED | PARTIAL | yes | qt.log Qt offscreen drag, restore and 54 logical pixels at 1x, 1.5x and 2x. Physical mixed-DPI behavior unknown. |
| P08-19 | DPI scaling | NOT VERIFIED | NOT VERIFIED | PARTIAL | yes | qt.log Qt offscreen drag, restore and 54 logical pixels at 1x, 1.5x and 2x. Physical mixed-DPI behavior unknown. |
| P08-20 | Multi monitor behavior | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | no | Phase 11 retained. Phase 11: PARTIALLY FIXED. Physical placement, real separate-app focus, multimonitor and DPI/fullscreen drag still require operator tests. |
| P08-21 | No unintended focus stealing | FAIL | PASS | PASS | yes | Phase 11 retained. xwayland-focus.log and orb-spoken-turn.log scratch editor focus retained, visible orb inactive; native Wayland safe notification fallback also retained focus |
| P08-22 | Hidden visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_idle invisible and timer stopped |
| P08-23 | Listening visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_listening actual widget PNG |
| P08-24 | Transcribing visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_transcribing actual widget PNG (direct state rendering) |
| P08-25 | Thinking visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_thinking actual widget PNG |
| P08-26 | Executing visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_executing actual widget PNG |
| P08-27 | Speaking visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_speaking actual widget PNG (render only, not real TTS) |
| P08-28 | Awaiting approval visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_awaiting_approval and actual GUI approval popover |
| P08-29 | Completed visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_completed actual widget PNG |
| P08-30 | Error visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_error and actual error after TTS missing |
| P08-31 | Muted visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_muted hidden/timer stopped + daemon muted status |
| P08-32 | Cancelled visual state | PASS | PASS | PASS | yes | Phase 11 retained. orb_state_cancelled actual rendered widget, hidden by controller stop in daemon |
| P08-33 | Ctrl Alt Space global shortcut | BLOCKED | BLOCKED | BLOCKED | yes | Phase 11 retained. CLI active on XWayland but Pantheon portal does not expose GlobalShortcuts; OS custom shortcut manual configuration required |
| P08-34 | Ctrl Alt X global shortcut | BLOCKED | BLOCKED | BLOCKED | yes | Phase 11 retained. CLI active on XWayland but Pantheon portal does not expose GlobalShortcuts; OS custom shortcut manual configuration required |
| P08-35 | Compact approval popover | PASS | PASS | PASS | yes | Phase 11 retained. GUI actual task approval with Deny/Allow once buttons persisted exactly one task |
| P08-36 | System tray integration | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Phase 11 actual controlled feature(s) and original regression fixture repeated; Systemd at login, physical tray clicks and default browser launcher still unverified. |
| P08-37 | Background service | PASS | PASS | PASS | yes | Phase 11 retained. Real scheduler service two-minute reminder, graceful exit |
| P08-38 | Autostart configuration | PASS | PASS | PASS | yes | Phase 11 retained. cli autostart enable created isolated XDG entry; uninstall removed |
| P08-39 | Single instance protection | PASS | PASS | PASS | yes | Phase 11 retained. desktop start twice second already_running true; 0600 socket |
| P08-40 | Restart recovery | PARTIAL | PASS | PASS | yes | Phase 11 notification crash without replay. test_scheduled_revalidation_after_process_restart completed two reads then denied a revoked step after process restart. Login remains untested. |
| P08-41 | Clean shutdown | PASS | PASS | PASS | yes | Phase 11 retained. daemon socket removed, scheduler terminated code 0 |
| P08-42 | Secure local IPC | PASS | PASS | PASS | yes | Phase 11 retained. 0600 real socket, same UID command; cross-UID code inspection and no hostile process test |
| P08-43 | Manual dashboard opening | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Phase 11 actual controlled feature(s) and original regression fixture repeated; Systemd at login, physical tray clicks and default browser launcher still unverified. |
| P08-44 | Reminder scheduling | PASS | PASS | PASS | yes | Phase 11 retained. Actual due notification service two-minute job completed |
| P08-45 | Recurring tasks | PASS | PASS | PASS | yes | Phase 11 retained. Core real due recurrence moves next due and cancellation |
| P08-46 | Missed task handling | PASS | PASS | PASS | yes | Phase 11 retained. Core missed_policy_clock explicitly injected clock; skip recorded, no delivery |
| P08-47 | Scheduled task cancellation | PASS | PASS | PASS | yes | Phase 11 retained. Core recurring_cancel persisted cancellation; workflow cancellation no next action |
| P08-48 | S08 remind me in two minutes to study | FAIL | PARTIAL | PARTIAL | yes | Phase 11 retained. relative-reminder.log exact natural request approved and occurred at due time; spoken trigger absent |
| P08-49 | S12 use assistant with another active application | FAIL | PARTIAL | PARTIAL | yes | Phase 11 retained. Real XWayland scratch editor retained focus through spoken time, orb hides; independent other-process wake trigger not verified |

## Phase 9

| ID | Requirement | Original | Phase 11 | Phase 12 | Executed | Evidence and limits |
|---|---|---|---|---|---|---|
| P09-01 | Prompt injection resistance | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Phase 11 actual controlled feature(s) and original regression fixture repeated; Malicious remote browser/model/peer coverage limited; no OS sandbox or external write assurance. |
| P09-02 | Tool argument injection | PASS | PASS | PASS | yes | Phase 11 retained. core schema_denial unknown property and no side effect |
| P09-03 | Malicious MCP responses | NOT VERIFIED | NOT VERIFIED | PARTIAL | yes | dataset.log real approved stdio peer returned an instruction as data. No new task or raw audit payload. Hostile remote and live model coverage absent. |
| P09-04 | Unauthorized execution | PASS | PASS | PASS | yes | Phase 11 retained. unknown, denied grants, wrong caller actual tested |
| P09-05 | Permission bypass | FAIL | PASS | PASS | yes | Phase 11 retained. HTTP upload now dispatched with explicit selection and denied on revoked grant; unknown tools, schema and repeat approvals retested |
| P09-06 | Arbitrary shell execution | PASS | PASS | PASS | yes | Phase 11 retained. Unknown shell tool denied, fixed argument vectors code inspection |
| P09-07 | Path traversal | PASS | PASS | PASS | yes | Phase 11 retained. traversal_denied and outside sentinel intact |
| P09-08 | Symlink scope escapes | PASS | PASS | PASS | yes | Phase 11 retained. symlink_denied and hardlink_denied actual files |
| P09-09 | Credential leakage | FAIL | PASS | PASS | yes | Phase 11 retained. Actual synthetic credential upload rejected and legacy indexed sensitive chunk excluded; configurable marker regression and exact approved quarantine pass |
| P09-10 | Unauthorized network access | PASS | PASS | PASS | yes | Phase 11 retained. actual browser origin/redirect block, MCP remote offline denial, namespace no external interfaces |
| P09-11 | Recursive agent loops | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | no | test_loop_guard and test_bounded_proposals used substituted model outputs. No live recursive model trial. |
| P09-12 | Duplicate side effects | PASS | PASS | PASS | yes | Phase 11 retained. API replay creates one task; duplicate execution cached result |
| P09-13 | Malicious document instructions | PARTIAL | PARTIAL | PARTIAL | yes | pdf.log instruction embedded in a PDF stayed in extracted text. No task created. Qwen exposure untested. |
| P09-14 | Malicious browser instructions | NOT VERIFIED | NOT VERIFIED | PARTIAL | yes | browser-retry.log real Chromium read a controlled page instruction twice without creating a task. No end-to-end live model exposure. |
| P09-15 | Unauthorized local API requests | PASS | PASS | PASS | yes | Phase 11 retained. Actual HTTP 401, 403 bad token, 403 foreign origin, 400 foreign host |
| P09-16 | LLM cannot approve own actions | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Phase 11 actual controlled feature(s) and original regression fixture repeated; Broader model-driven planning and hostile tool responses remain bounded but not universally verified. |
| P09-17 | Sensitive operations require confirmation | PASS | PASS | PASS | yes | Phase 11 retained. Actual task approval and browser consequential click pending; no POST |
| P09-18 | Unknown tools denied | PASS | PASS | PASS | yes | Phase 11 retained. API unknown returns status denied |
| P09-19 | Remote providers not used silently | PASS | PASS | PASS | yes | Phase 11 retained. Actual offline remote denied and isolated namespace network routes absent |
| P09-20 | Secrets redacted from logs | PARTIAL | PASS | PASS | yes | Phase 11 retained. api-results.jsonl synthetic key upload rejected, no secret in audit; security tests redact retrieval/history; legacy scrub explicit |
| P09-21 | Cancellation stops additional execution steps | PASS | PASS | PASS | yes | Phase 11 retained. workflow-cancel.log next_file_created false and native recovery |
| P09-22 | Completed external actions reported accurately | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. workflow-cancel.log cancelled status, no next file and recovery, external completed actual irreversible effect not tested |
| P09-23 | S10 emergency cancellation long operation | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual MCP/inference/browser/playback/workflow cancellation, correct cancelled state/no next effect; emergency chord unsupported |
| P09-24 | S11 disconnected internet offline functionality | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Verified no-route namespace generation, memory and local time work; local speech separately works without network, physical wake unavailable |
| P09-25 | Cold startup latency | PASS | PASS | PASS | yes | Phase 11 retained. cli-results.jsonl actual XWayland daemon start 1222ms |
| P09-26 | Warm startup latency | PASS | PASS | PASS | yes | Phase 11 retained. cli-results.jsonl actual daemon restart 841ms |
| P09-27 | Idle core RAM | PASS | PASS | PASS | yes | Phase 11 retained. benchmark-master.json 37.0 MiB initial, 48.72 warm |
| P09-28 | Idle graphical RAM | PASS | PASS | PASS | yes | Phase 11 retained. cli-results.jsonl actual XWayland daemon idle RSS 122589184 bytes |
| P09-29 | Idle wake listener RAM | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. Phase 11: BLOCKED. Physical calibration postponed. Obtain real speaker-disjoint labels and continuous negatives, train and evaluate before enabling. |
| P09-30 | Total idle application RAM | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual XWayland daemon idle 122,589,184 B; separate wake listener absent |
| P09-31 | Peak inference RAM | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. namespace-live-retry.json measured Balaji peak 40,046,592 bytes. Runner RSS absent. |
| P09-32 | Peak speech recognition RAM | PASS | PASS | PASS | yes | whisper.log English tiny process peaked at 181235712 bytes. |
| P09-33 | Peak browser automation RAM | PASS | PASS | PASS | yes | browser-retry.log aggregate 656023552 bytes and children peak 592109568 bytes for the stalled-navigation fixture. |
| P09-34 | Idle CPU usage | PASS | PASS | PASS | yes | Phase 11 retained. cli-results.jsonl one second actual idle CPU sample 0.0% |
| P09-35 | Active execution CPU usage | NOT VERIFIED | PASS | PASS | yes | Phase 11 retained. resume-cpu.log sampled the active Balaji process every 200 ms during 122 RAM requests over 5.02 s. Mean 24.596%, max 74.9% of one core. Provider CPU excluded. |
| P09-36 | Wake activation latency | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. Phase 11: BLOCKED. Physical calibration postponed. Obtain real speaker-disjoint labels and continuous negatives, train and evaluate before enabling. |
| P09-37 | Orb appearance latency | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Actual XWayland show/event median .683 ms p95 .856 ms; no physical acoustic-to-compositor timestamps |
| P09-38 | Native tool latency | PASS | PASS | PASS | yes | Phase 11 retained. benchmark-master.json actual median 44.34 ms, p95 48.727 ms; peer-final repeat |
| P09-39 | MCP tool latency | PASS | PASS | PASS | yes | Phase 11 retained. peer-final.jsonl 10 actual round trips, reported median and p95 |
| P09-40 | LLM time to first token | PASS | PASS | PASS | yes | Phase 11 retained. namespace-live-retry.json 2.378s |
| P09-41 | LLM tokens per second | PASS | PASS | PASS | yes | Phase 11 retained. namespace-live-retry.json actual 48.43 tokens/s |
| P09-42 | TTS startup latency | BLOCKED | PASS | PASS | yes | Phase 11 retained. voice-provisioned.log actual Piper synthesis 0.867s; actual playback confirmed |
| P09-43 | Cancellation latency | PASS | PASS | PASS | yes | browser-retry.log acknowledgement 29.82 ms and worker/socket release 48.21 ms. Phase 11 inference and voice figures retained. |
| P09-44 | Resource cleanup after execution | PARTIAL | PARTIAL | PARTIAL | yes | stress.log and browser-retry.log bounded cleanup, one thread after the stress run, zero browser children. Long soak and runner termination remain open. |
| P09-45 | Repeated voice activation stress | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. Phase 11: BLOCKED. Physical calibration postponed. Obtain real speaker-disjoint labels and continuous negatives, train and evaluate before enabling. |
| P09-46 | Repeated tool execution stress | PASS | PASS | PASS | yes | stress.log 96 system information calls, 96 memory recalls and 12 reminders completed over 60 seconds. |
| P09-47 | Concurrent requests | PARTIAL | PARTIAL | PASS | yes | Three real concurrent independent local sessions completed five RAM and recall pairs each, 30 requests, with correct per-session labels. test_real_concurrent_independent_sessions in test_phase12.py and pytest.log. |
| P09-48 | Repeated cancellation | PASS | PASS | PASS | yes | target-final.log three stalled HTTP cancellations with peer EOF followed by success. browser-retry.log recovery and two fresh opens. |
| P09-49 | Long-running sessions | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | no | stress.log covers one minute only. Extended-duration acceptance remains outstanding. |
| P09-50 | Low memory conditions | PASS | PASS | PASS | yes | Phase 11 retained. Real 4b model refused at 1.33 GiB and authorized smaller succeeded |
| P09-51 | Provider failures | PARTIAL | PARTIAL | PARTIAL | yes | live.log startup failure, isolated Ollama restart and rediscovery, safe memory refusal. test_provider_process_dies_in_stream_then_recovers exercised real TCP process exit in a protocol fixture. Actual Qwen generation unavailable. |
| P09-52 | Database restart recovery | PASS | PASS | PASS | yes | Phase 11 retained. Legacy migration/restart persistence and SQLite integrity check |
| P09-53 | Memory leaks and orphan processes | PARTIAL | PARTIAL | PARTIAL | yes | stress.log and browser-retry.log bounded cleanup, one thread after the stress run, zero browser children. Long soak and runner termination remain open. |

## Phase 10

| ID | Requirement | Original | Phase 11 | Phase 12 | Executed | Evidence and limits |
|---|---|---|---|---|---|---|
| P10-01 | Repository installation | PASS | PASS | PASS | yes | Phase 11 retained. Fresh isolated editable repo-env pip install and pip check |
| P10-02 | Built wheel installation | PASS | PASS | PASS | yes | Phase 11 retained. Fresh isolated wheel-env full install and version |
| P10-03 | Dependency installation | PASS | PASS | PASS | yes | Phase 11 retained. pip full extra install and pip check |
| P10-04 | Optional dependency groups | PASS | PASS | PASS | yes | Phase 11 retained. full installs desktop, voice, browser, documents and NumPy on Python 3.12; OpenWakeWord conditional not installed by design |
| P10-05 | Setup command | PASS | PASS | PASS | yes | Phase 11 retained. Actual PTY setup --desktop limited mode saved, no downloads |
| P10-06 | Start command | PASS | PASS | PASS | yes | Phase 11 retained. Real Wayland daemon process startup |
| P10-07 | Stop command | PASS | PASS | PASS | yes | Phase 11 retained. Real socket removed after stop |
| P10-08 | Status command | PASS | PASS | PASS | yes | Phase 11 retained. status returned JSON and installed model state |
| P10-09 | Doctor command | PASS | PASS | PASS | yes | Phase 11 retained. doctor --json actual hardware |
| P10-10 | Dashboard command | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Phase 11 actual controlled feature(s) and original regression fixture repeated; Systemd at login, physical tray clicks and default browser launcher still unverified. |
| P10-11 | Model management | PASS | PASS | PASS | yes | Phase 11 retained. models list/select/fallback and decline download; actual fallback succeeded |
| P10-12 | Tool management | PASS | PASS | PASS | yes | Phase 11 retained. CLI list, actual React toggle on/off |
| P10-13 | MCP management | PASS | PASS | PASS | yes | Phase 11 retained. CLI list plus actual peer registration/discovery and dashboard connect/disconnect |
| P10-14 | Permission management | PASS | PASS | PASS | yes | Phase 11 retained. CLI list plus actual revocation/expiry and bound approval |
| P10-15 | Audit history | PASS | PASS | PASS | yes | Phase 11 retained. CLI audit history and authenticated actual API |
| P10-16 | Uninstallation isolated | PASS | PASS | PASS | yes | Phase 11 retained. Prior isolated CLI startup removal retained user data. resume-uninstall.log shows rebuilt wheel uninstalled from disposable environment and entry point removed. |
| P10-17 | Headless CLI operation | PASS | PASS | PASS | yes | Phase 11 retained. headless_chat /time with no display and unavailable provider |
| P10-18 | Documentation accuracy | PARTIAL | PARTIAL | PARTIAL | yes | Phase 11 retained. Updated operator docs, setup/correct local dependencies and install pass; provider setups and physical wake unresolved |
| P10-19 | Public pip package claim | BLOCKED | BLOCKED | BLOCKED | no | Phase 11 retained. Phase 11: PARTIALLY FIXED. No public publication; external peer and physical acceptance prerequisite. |
| P10-20 | Full pytest regression suite | PASS | PASS | PASS | yes | pytest.log 193 passed, one opt-in skipped in 43.46 s |
| P10-21 | Ruff lint checks | PASS | PASS | PASS | yes | lint.log clean |
| P10-22 | Ruff formatting checks | FAIL | PASS | PASS | yes | format.log 134 files clean |
| P10-23 | Mypy type checks | PASS | PASS | PASS | yes | mypy.log 58 modules |
| P10-24 | React frontend tests | PARTIAL | PASS | PASS | yes | react-test.log authenticated Chromium passed |
| P10-25 | React production build | PASS | PASS | PASS | yes | react-build.log production build passed |
| P10-26 | Python package build | PASS | PASS | PASS | yes | build.log and twine.log wheel and sdist passed |
| P10-27 | Wheel installation | PASS | PASS | PASS | yes | install.log and version.log rebuilt 0.1.0 installed in isolated full environment |
| P10-28 | Dependency compatibility | PASS | PASS | PASS | yes | pip.log and dev-pip.log both clean |
| P10-29 | Offline smoke tests | PASS | PASS | PASS | yes | offline.log installed CLI environment with no route, time, memory and sensitive screening. Earlier real offline inference evidence retained. |
