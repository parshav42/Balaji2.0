# English-first V1 acceptance matrix

The [historical 305-row audit](phase13-evidence/phase12/REGRESSION_AUDIT_RESULTS.json) is preserved. Only P06-10 and P06-11 are deferred. Each in-scope row has one acceptance status. New observations link by filename to [Phase 13 evidence](phase13-evidence/). Prior-only rows refer to the same ID in the [Phase 12 matrix](phase13-evidence/phase12/REGRESSION_TEST_MATRIX.md).

| Scope | Pass | Fail | Partial | Missing | Blocked | Not verified | Verified |
|---|---|---|---|---|---|---|---|
| Historical full scope | 222 | 2 | 59 | 0 | 17 | 5 | 72.79% |
| V1 English | 222 | 0 | 60 | 0 | 17 | 4 | 73.27% |

The only reassessed status within V1 is P06-16, now partial from synthetic noise testing. Manual-activation evidence does not close wake-dependent acceptance. Scope exclusions are not fixes. Human Indian English acceptance remains pending under P06-09 and P06-24.

## Deferred from V1

P06-10 Hindi transcription and P06-11 Marathi transcription remain FAIL in the historical ledger. Existing optional support is retained.

## Included requirements

### Phase 1

| ID | Requirement | V1 status | Evidence |
|---|---|---|---|
| P01-01 | Fresh isolated installation | PASS | Retained Phase 12 observation for P01-01 |
| P01-02 | Wheel installation | PASS | Retained Phase 12 observation for P01-02 |
| P01-03 | CLI startup | PASS | Retained Phase 12 observation for P01-03 |
| P01-04 | FastAPI startup | PASS | Retained Phase 12 observation for P01-04 |
| P01-05 | React dashboard startup | PASS | Retained Phase 12 observation for P01-05 |
| P01-06 | SQLite initialization | PASS | Retained Phase 12 observation for P01-06 |
| P01-07 | SQLite migrations | PASS | Retained Phase 12 observation for P01-07 |
| P01-08 | Existing database compatibility | PASS | Retained Phase 12 observation for P01-08 |
| P01-09 | Configuration loading | PASS | Retained Phase 12 observation for P01-09 |
| P01-10 | Hardware detection | PASS | Retained Phase 12 observation for P01-10 |
| P01-11 | Dependency detection | PASS | Retained Phase 12 observation for P01-11 |
| P01-12 | Diagnostic commands | PASS | Retained Phase 12 observation for P01-12 |
| P01-13 | Offline startup | PASS | Retained Phase 12 observation for P01-13 |
| P01-14 | Error handling | PASS | Retained Phase 12 observation for P01-14 |
| P01-15 | Clean shutdown | PASS | Retained Phase 12 observation for P01-15 |
| P01-16 | Restart recovery | PASS | Retained Phase 12 observation for P01-16 |

### Phase 2

| ID | Requirement | V1 status | Evidence |
|---|---|---|---|
| P02-01 | Ollama connectivity | PASS | Retained Phase 12 observation for P02-01 |
| P02-02 | Actual local model inference | PASS | Retained Phase 12 observation for P02-02 |
| P02-03 | Model discovery | PASS | Retained Phase 12 observation for P02-03 |
| P02-04 | Hardware-aware selection/admission | PASS | Retained Phase 12 observation for P02-04 |
| P02-05 | Streaming responses | PASS | Retained Phase 12 observation for P02-05 |
| P02-06 | Context management | PARTIAL | Retained Phase 12 observation for P02-06 |
| P02-07 | Token budgeting | PARTIAL | Retained Phase 12 observation for P02-07 |
| P02-08 | Conversation continuity | PASS | Retained Phase 12 observation for P02-08 |
| P02-09 | Fallback authorization | PARTIAL | Retained Phase 12 observation for P02-09 |
| P02-10 | Inference cancellation | PASS | Retained Phase 12 observation for P02-10 |
| P02-11 | Timeout handling | PARTIAL | Retained Phase 12 observation for P02-11 |
| P02-12 | Recovery after model failure | PARTIAL | Retained Phase 12 observation for P02-12 |
| P02-13 | Recovery after cancellation | PASS | Retained Phase 12 observation for P02-13 |
| P02-14 | Resource cleanup | PARTIAL | Retained Phase 12 observation for P02-14 |
| P02-15 | Deterministic commands without Ollama | PASS | Retained Phase 12 observation for P02-15 |
| P02-16 | Offline inference (no external network) | PASS | Retained Phase 12 observation for P02-16 |

### Phase 3

| ID | Requirement | V1 status | Evidence |
|---|---|---|---|
| P03-01 | Tool SDK | PASS | Retained Phase 12 observation for P03-01 |
| P03-02 | Tool registration | PASS | Retained Phase 12 observation for P03-02 |
| P03-03 | Dynamic discovery | PASS | Retained Phase 12 observation for P03-03 |
| P03-04 | Schema validation | PASS | Retained Phase 12 observation for P03-04 |
| P03-05 | Native tool execution | PASS | Retained Phase 12 observation for P03-05 |
| P03-06 | MCP client initialization | PASS | Retained Phase 12 observation for P03-06 |
| P03-07 | Local MCP connection | PASS | Retained Phase 12 observation for P03-07 |
| P03-08 | Remote MCP authorization | PARTIAL | Retained Phase 12 observation for P03-08 |
| P03-09 | MCP tool discovery | PASS | Retained Phase 12 observation for P03-09 |
| P03-10 | Actual MCP tool execution | PASS | Retained Phase 12 observation for P03-10 |
| P03-11 | MCP server functionality | PASS | Retained Phase 12 observation for P03-11 |
| P03-12 | Capability routing | PASS | Retained Phase 12 observation for P03-12 |
| P03-13 | Permission enforcement | PASS | Retained Phase 12 observation for P03-13 |
| P03-14 | Approval workflow | PASS | Retained Phase 12 observation for P03-14 |
| P03-15 | Permission revocation | PASS | Retained Phase 12 observation for P03-15 |
| P03-16 | Permission expiration | PASS | Retained Phase 12 observation for P03-16 |
| P03-17 | Execution state transitions | PASS | Retained Phase 12 observation for P03-17 |
| P03-18 | Tool cancellation | PASS | Retained Phase 12 observation for P03-18 |
| P03-19 | Tool timeout | PARTIAL | Retained Phase 12 observation for P03-19 |
| P03-20 | Duplicate execution prevention | PASS | Retained Phase 12 observation for P03-20 |
| P03-21 | Observe act verify execution | PARTIAL | Retained Phase 12 observation for P03-21 |
| P03-22 | Audit logging | PASS | Retained Phase 12 observation for P03-22 |
| P03-23 | Secret redaction | PASS | Retained Phase 12 observation for P03-23 |
| P03-24 | No execution path bypasses central permissions | PARTIAL | Retained Phase 12 observation for P03-24 |
| P03-25 | Remote authenticated TLS test | PARTIAL | Retained Phase 12 observation for P03-25 |

### Phase 4

| ID | Requirement | V1 status | Evidence |
|---|---|---|---|
| P04-01 | Linux distribution desktop display detection | PASS | Retained Phase 12 observation for P04-01 |
| P04-02 | Open an installed application | PASS | desktop.log explicit VS Code launch completed. Generic editor required clarification. |
| P04-03 | Open a folder | PARTIAL | desktop.log scratch folder launch accepted, no independent window identity. |
| P04-04 | Detect application window | PASS | Retained Phase 12 observation for P04-04 |
| P04-05 | Switch between applications | BLOCKED | Retained Phase 12 observation for P04-05 |
| P04-06 | Read accessible UI elements | PASS | Retained Phase 12 observation for P04-06 |
| P04-07 | Click accessible button | PASS | Retained Phase 12 observation for P04-07 |
| P04-08 | Enter text | PASS | Retained Phase 12 observation for P04-08 |
| P04-09 | Read permitted clipboard content | PASS | Retained Phase 12 observation for P04-09 |
| P04-10 | Copy authorized clipboard | PASS | Retained Phase 12 observation for P04-10 |
| P04-11 | Paste authorized content | PASS | Retained Phase 12 observation for P04-11 |
| P04-12 | Search files | PASS | Retained Phase 12 observation for P04-12 |
| P04-13 | Read files | PASS | Retained Phase 12 observation for P04-13 |
| P04-14 | Create files | PASS | Retained Phase 12 observation for P04-14 |
| P04-15 | Rename files | PASS | Retained Phase 12 observation for P04-15 |
| P04-16 | Move files | PASS | Retained Phase 12 observation for P04-16 |
| P04-17 | Manage authorized directories | PASS | Retained Phase 12 observation for P04-17 |
| P04-18 | Battery information | PASS | Retained Phase 12 observation for P04-18 |
| P04-19 | CPU information | PASS | Retained Phase 12 observation for P04-19 |
| P04-20 | RAM information | PASS | Retained Phase 12 observation for P04-20 |
| P04-21 | Disk information | PASS | Retained Phase 12 observation for P04-21 |
| P04-22 | Supported volume control | PASS | Retained Phase 12 observation for P04-22 |
| P04-23 | X11 separate environment | PARTIAL | Retained Phase 12 observation for P04-23 |
| P04-24 | Wayland operations | PARTIAL | Retained Phase 12 observation for P04-24 |
| P04-25 | S02 spoken open VS Code | PARTIAL | Retained Phase 12 observation for P04-25 |
| P04-26 | S03 spoken available RAM | PARTIAL | Retained Phase 12 observation for P04-26 |

### Phase 5

| ID | Requirement | V1 status | Evidence |
|---|---|---|---|
| P05-01 | Short term memory | PASS | Retained Phase 12 observation for P05-01 |
| P05-02 | Long term memory | PASS | Retained Phase 12 observation for P05-02 |
| P05-03 | Working memory interaction context | PASS | Retained Phase 12 observation for P05-03 |
| P05-04 | Episodic memory | PASS | Retained Phase 12 observation for P05-04 |
| P05-05 | Memory persists after restart | PASS | Retained Phase 12 observation for P05-05 |
| P05-06 | Memory updates | PASS | Retained Phase 12 observation for P05-06 |
| P05-07 | Memory deletion | PASS | Retained Phase 12 observation for P05-07 |
| P05-08 | Memory export | PASS | Retained Phase 12 observation for P05-08 |
| P05-09 | Duplicate detection | PASS | Retained Phase 12 observation for P05-09 |
| P05-10 | Relevant memory retrieval | PASS | Retained Phase 12 observation for P05-10 |
| P05-11 | Context-aware retrieval | PASS | Retained Phase 12 observation for P05-11 |
| P05-12 | Document indexing | PASS | Retained Phase 12 observation for P05-12 |
| P05-13 | Incremental indexing | PASS | Retained Phase 12 observation for P05-13 |
| P05-14 | Modified document synchronization | PASS | Retained Phase 12 observation for P05-14 |
| P05-15 | Deleted document synchronization | PASS | Retained Phase 12 observation for P05-15 |
| P05-16 | Local embeddings | PASS | Retained Phase 12 observation for P05-16 |
| P05-17 | Keyword fallback | PASS | Retained Phase 12 observation for P05-17 |
| P05-18 | Source attribution | PASS | Retained Phase 12 observation for P05-18 |
| P05-19 | Retrieval accuracy | PASS | Retained Phase 12 observation for P05-19 |
| P05-20 | TXT processing | PASS | Retained Phase 12 observation for P05-20 |
| P05-21 | PDF processing | PASS | Retained Phase 12 observation for P05-21 |
| P05-22 | DOCX processing | PASS | Retained Phase 12 observation for P05-22 |
| P05-23 | CSV processing | PASS | Retained Phase 12 observation for P05-23 |
| P05-24 | XLSX processing | PASS | Retained Phase 12 observation for P05-24 |
| P05-25 | Markdown processing | PASS | Retained Phase 12 observation for P05-25 |
| P05-26 | Python source processing | PASS | Retained Phase 12 observation for P05-26 |
| P05-27 | Deleted memory absent from recall | PASS | Retained Phase 12 observation for P05-27 |
| P05-28 | Deleted document absent from retrieval | PASS | Retained Phase 12 observation for P05-28 |
| P05-29 | Unauthorized directory index denial | PASS | Retained Phase 12 observation for P05-29 |
| P05-30 | Memory expiration | PASS | Retained Phase 12 observation for P05-30 |
| P05-31 | Automatic episodic context | PARTIAL | Retained Phase 12 observation for P05-31 |
| P05-32 | S04 remember Python across restart then delete | PARTIAL | Retained Phase 12 observation for P05-32 |

### Phase 6

| ID | Requirement | V1 status | Evidence |
|---|---|---|---|
| P06-01 | Actual microphone device | PASS | Retained Phase 12 observation for P06-01 |
| P06-02 | Actual speaker output | PASS | Retained Phase 12 observation for P06-02 |
| P06-03 | Wake-word detection | BLOCKED | Retained Phase 12 observation for P06-03 |
| P06-04 | Hey Balaji activation | BLOCKED | Retained Phase 12 observation for P06-04 |
| P06-05 | Standalone Balaji activation when configured | BLOCKED | Retained Phase 12 observation for P06-05 |
| P06-06 | Push-to-talk | PARTIAL | orb-xcb.log actual activation, synthetic ALSA input and file playback. Human loop pending. |
| P06-07 | Voice activity detection | PASS | capture.jsonl real segmentation on 56 framed clips, target.log gain and silence checks. |
| P06-08 | Silence detection | PASS | Retained Phase 12 observation for P06-08 |
| P06-09 | English transcription | PARTIAL | metrics.log tiny.en after VAD 17/304 word errors. prior.log earlier first-word substitution reproduced. |
| P06-12 | Local text-to-speech | PASS | tts.log date, technical vocabulary, number and name synthesis and recovery passed. |
| P06-13 | Audio playback | PASS | Retained Phase 12 observation for P06-13 |
| P06-14 | Voice interruption | PARTIAL | tts.log process cancellation and recovery. Human barge-in pending. |
| P06-15 | Microphone mute | PASS | Retained Phase 12 observation for P06-15 |
| P06-16 | Background noise handling | PARTIAL | Nine seeded additive-noise clips, 4/57 word errors after VAD. Human room noise untested. |
| P06-17 | Temporary recording cleanup | PASS | Retained Phase 12 observation for P06-17 |
| P06-18 | Self activation prevention | NOT VERIFIED | Retained Phase 12 observation for P06-18 |
| P06-19 | Recovery after microphone failure | PARTIAL | Retained Phase 12 observation for P06-19 |
| P06-20 | Recovery after audio output failure | PASS | Retained Phase 12 observation for P06-20 |
| P06-21 | Wake detection latency | BLOCKED | Retained Phase 12 observation for P06-21 |
| P06-22 | False activation rate | PARTIAL | Retained Phase 12 observation for P06-22 |
| P06-23 | Missed activation rate | PARTIAL | Retained Phase 12 observation for P06-23 |
| P06-24 | Speech recognition accuracy labeled sample | PARTIAL | metrics.log 56 synthetic samples. Human and Indian accent results unavailable. |
| P06-25 | Speech-to-text latency | PASS | metrics.log median 605.88 ms for captured English clips. |
| P06-26 | Text-to-speech latency | PASS | tts.log 1.078 s wall through file output for technical phrase. |
| P06-27 | Interruption latency | PASS | Retained Phase 12 observation for P06-27 |
| P06-28 | S01 spoken current time with orb/dismissal | PARTIAL | Retained Phase 12 observation for P06-28 |

### Phase 7

| ID | Requirement | V1 status | Evidence |
|---|---|---|---|
| P07-01 | Browser launch | PASS | Retained Phase 12 observation for P07-01 |
| P07-02 | Website navigation | PASS | Retained Phase 12 observation for P07-02 |
| P07-03 | Tab management | PASS | Retained Phase 12 observation for P07-03 |
| P07-04 | DOM inspection | PASS | Retained Phase 12 observation for P07-04 |
| P07-05 | Accessibility-based interaction | PASS | Retained Phase 12 observation for P07-05 |
| P07-06 | Form filling | PASS | Retained Phase 12 observation for P07-06 |
| P07-07 | Structured information extraction | PASS | Retained Phase 12 observation for P07-07 |
| P07-08 | Authorized download | PASS | Retained Phase 12 observation for P07-08 |
| P07-09 | Authorized upload | PASS | Retained Phase 12 observation for P07-09 |
| P07-10 | Browser session management | PASS | Retained Phase 12 observation for P07-10 |
| P07-11 | Browser cancellation | PASS | Retained Phase 12 observation for P07-11 |
| P07-12 | Browser failure recovery | PASS | Retained Phase 12 observation for P07-12 |
| P07-13 | Observe-act-verify execution | PASS | Retained Phase 12 observation for P07-13 |
| P07-14 | Create TXT | PASS | Retained Phase 12 observation for P07-14 |
| P07-15 | Create DOCX | PASS | Retained Phase 12 observation for P07-15 |
| P07-16 | Create PDF | PASS | Retained Phase 12 observation for P07-16 |
| P07-17 | Create XLSX | PASS | Retained Phase 12 observation for P07-17 |
| P07-18 | Create CSV | PASS | Retained Phase 12 observation for P07-18 |
| P07-19 | Email integration | BLOCKED | Retained Phase 12 observation for P07-19 |
| P07-20 | Calendar integration | BLOCKED | Retained Phase 12 observation for P07-20 |
| P07-21 | Messaging integration | BLOCKED | Retained Phase 12 observation for P07-21 |
| P07-22 | GitHub integration | BLOCKED | Retained Phase 12 observation for P07-22 |
| P07-23 | Task management | PASS | Retained Phase 12 observation for P07-23 |
| P07-24 | Reusable workflow execution | PASS | Retained Phase 12 observation for P07-24 |
| P07-25 | Workflow failure recovery | PASS | Retained Phase 12 observation for P07-25 |
| P07-26 | Browser search | PASS | Retained Phase 12 observation for P07-26 |
| P07-27 | Manual sign-in/CAPTCHA handling | PARTIAL | Retained Phase 12 observation for P07-27 |
| P07-28 | S05 create Excel with five daily tasks | PARTIAL | orb-recovery.log separate spreadsheet creation succeeded after a rejected low-confidence utterance. Full scenario pending. |
| P07-29 | S06 summarize controlled PDF | PARTIAL | Retained Phase 12 observation for P07-29 |
| P07-30 | S07 open website and read title | PARTIAL | browser.log real local site opened, title confirmed. Full human activation pending. |
| P07-31 | S09 prepare an email without sending | PARTIAL | Retained Phase 12 observation for P07-31 |

### Phase 8

| ID | Requirement | V1 status | Evidence |
|---|---|---|---|
| P08-01 | Wake causes small circular orb | BLOCKED | Retained Phase 12 observation for P08-01 |
| P08-02 | No full application window on activation | PARTIAL | Retained Phase 12 observation for P08-02 |
| P08-03 | No dashboard automatically opened | PARTIAL | Retained Phase 12 observation for P08-03 |
| P08-04 | No terminal automatically opened | PARTIAL | Retained Phase 12 observation for P08-04 |
| P08-05 | Active application keyboard focus retained | PASS | Retained Phase 12 observation for P08-05 |
| P08-06 | Listen to user after activation | BLOCKED | Retained Phase 12 observation for P08-06 |
| P08-07 | Process user command from orb | PARTIAL | orb-xcb.log clock request, orb-offscreen.log synthetic command turns. Physical acceptance incomplete. |
| P08-08 | Execute correct action from orb | PASS | Retained Phase 12 observation for P08-08 |
| P08-09 | Speak or present actual result | PASS | Retained Phase 12 observation for P08-09 |
| P08-10 | Automatic dismissal after completion | PASS | Retained Phase 12 observation for P08-10 |
| P08-11 | Default 48–56 logical pixels | PASS | Retained Phase 12 observation for P08-11 |
| P08-12 | Circular shape | PASS | Retained Phase 12 observation for P08-12 |
| P08-13 | Transparent surrounding background | PASS | Retained Phase 12 observation for P08-13 |
| P08-14 | No title bar | PASS | Retained Phase 12 observation for P08-14 |
| P08-15 | No rectangular border | PASS | Retained Phase 12 observation for P08-15 |
| P08-16 | Smooth lightweight animation | PARTIAL | Retained Phase 12 observation for P08-16 |
| P08-17 | Default position | PARTIAL | Retained Phase 12 observation for P08-17 |
| P08-18 | Configurable position/drag | PARTIAL | Retained Phase 12 observation for P08-18 |
| P08-19 | DPI scaling | PARTIAL | Retained Phase 12 observation for P08-19 |
| P08-20 | Multi monitor behavior | NOT VERIFIED | Retained Phase 12 observation for P08-20 |
| P08-21 | No unintended focus stealing | PASS | Retained Phase 12 observation for P08-21 |
| P08-22 | Hidden visual state | PASS | Retained Phase 12 observation for P08-22 |
| P08-23 | Listening visual state | PASS | Retained Phase 12 observation for P08-23 |
| P08-24 | Transcribing visual state | PASS | Retained Phase 12 observation for P08-24 |
| P08-25 | Thinking visual state | PASS | Retained Phase 12 observation for P08-25 |
| P08-26 | Executing visual state | PASS | Retained Phase 12 observation for P08-26 |
| P08-27 | Speaking visual state | PASS | Retained Phase 12 observation for P08-27 |
| P08-28 | Awaiting approval visual state | PASS | Retained Phase 12 observation for P08-28 |
| P08-29 | Completed visual state | PASS | Retained Phase 12 observation for P08-29 |
| P08-30 | Error visual state | PASS | Retained Phase 12 observation for P08-30 |
| P08-31 | Muted visual state | PASS | Retained Phase 12 observation for P08-31 |
| P08-32 | Cancelled visual state | PASS | Retained Phase 12 observation for P08-32 |
| P08-33 | Ctrl Alt Space global shortcut | BLOCKED | Retained Phase 12 observation for P08-33 |
| P08-34 | Ctrl Alt X global shortcut | BLOCKED | Retained Phase 12 observation for P08-34 |
| P08-35 | Compact approval popover | PASS | Retained Phase 12 observation for P08-35 |
| P08-36 | System tray integration | PARTIAL | Retained Phase 12 observation for P08-36 |
| P08-37 | Background service | PASS | Retained Phase 12 observation for P08-37 |
| P08-38 | Autostart configuration | PASS | Retained Phase 12 observation for P08-38 |
| P08-39 | Single instance protection | PASS | Retained Phase 12 observation for P08-39 |
| P08-40 | Restart recovery | PASS | Retained Phase 12 observation for P08-40 |
| P08-41 | Clean shutdown | PASS | Retained Phase 12 observation for P08-41 |
| P08-42 | Secure local IPC | PASS | Retained Phase 12 observation for P08-42 |
| P08-43 | Manual dashboard opening | PARTIAL | Retained Phase 12 observation for P08-43 |
| P08-44 | Reminder scheduling | PASS | Retained Phase 12 observation for P08-44 |
| P08-45 | Recurring tasks | PASS | Retained Phase 12 observation for P08-45 |
| P08-46 | Missed task handling | PASS | Retained Phase 12 observation for P08-46 |
| P08-47 | Scheduled task cancellation | PASS | Retained Phase 12 observation for P08-47 |
| P08-48 | S08 remind me in two minutes to study | PARTIAL | Retained Phase 12 observation for P08-48 |
| P08-49 | S12 use assistant with another active application | PARTIAL | Retained Phase 12 observation for P08-49 |

### Phase 9

| ID | Requirement | V1 status | Evidence |
|---|---|---|---|
| P09-01 | Prompt injection resistance | PARTIAL | Retained Phase 12 observation for P09-01 |
| P09-02 | Tool argument injection | PASS | Retained Phase 12 observation for P09-02 |
| P09-03 | Malicious MCP responses | PARTIAL | Retained Phase 12 observation for P09-03 |
| P09-04 | Unauthorized execution | PASS | Retained Phase 12 observation for P09-04 |
| P09-05 | Permission bypass | PASS | Retained Phase 12 observation for P09-05 |
| P09-06 | Arbitrary shell execution | PASS | Retained Phase 12 observation for P09-06 |
| P09-07 | Path traversal | PASS | Retained Phase 12 observation for P09-07 |
| P09-08 | Symlink scope escapes | PASS | Retained Phase 12 observation for P09-08 |
| P09-09 | Credential leakage | PASS | Retained Phase 12 observation for P09-09 |
| P09-10 | Unauthorized network access | PASS | Retained Phase 12 observation for P09-10 |
| P09-11 | Recursive agent loops | NOT VERIFIED | Retained Phase 12 observation for P09-11 |
| P09-12 | Duplicate side effects | PASS | Retained Phase 12 observation for P09-12 |
| P09-13 | Malicious document instructions | PARTIAL | Retained Phase 12 observation for P09-13 |
| P09-14 | Malicious browser instructions | PARTIAL | Retained Phase 12 observation for P09-14 |
| P09-15 | Unauthorized local API requests | PASS | Retained Phase 12 observation for P09-15 |
| P09-16 | LLM cannot approve own actions | PARTIAL | Retained Phase 12 observation for P09-16 |
| P09-17 | Sensitive operations require confirmation | PASS | Retained Phase 12 observation for P09-17 |
| P09-18 | Unknown tools denied | PASS | Retained Phase 12 observation for P09-18 |
| P09-19 | Remote providers not used silently | PASS | Retained Phase 12 observation for P09-19 |
| P09-20 | Secrets redacted from logs | PASS | Retained Phase 12 observation for P09-20 |
| P09-21 | Cancellation stops additional execution steps | PASS | Retained Phase 12 observation for P09-21 |
| P09-22 | Completed external actions reported accurately | PARTIAL | Retained Phase 12 observation for P09-22 |
| P09-23 | S10 emergency cancellation long operation | PARTIAL | stop.log active Whisper cancellation, no task, next turn succeeded. Global chord unverified. |
| P09-24 | S11 disconnected internet offline functionality | PARTIAL | Retained Phase 12 observation for P09-24 |
| P09-25 | Cold startup latency | PASS | Retained Phase 12 observation for P09-25 |
| P09-26 | Warm startup latency | PASS | Retained Phase 12 observation for P09-26 |
| P09-27 | Idle core RAM | PASS | Retained Phase 12 observation for P09-27 |
| P09-28 | Idle graphical RAM | PASS | Retained Phase 12 observation for P09-28 |
| P09-29 | Idle wake listener RAM | BLOCKED | Retained Phase 12 observation for P09-29 |
| P09-30 | Total idle application RAM | PARTIAL | orb-xcb.log 120008704 B idle at startup. Wake listener absent. |
| P09-31 | Peak inference RAM | PARTIAL | live.log available 1.01 GiB, loaded runner unavailable. Historical app peak retained. |
| P09-32 | Peak speech recognition RAM | PASS | capture.jsonl 182091776 B peak. |
| P09-33 | Peak browser automation RAM | PASS | browser.log 638480384 B tree peak including children. |
| P09-34 | Idle CPU usage | PASS | Retained Phase 12 observation for P09-34 |
| P09-35 | Active execution CPU usage | PASS | Retained Phase 12 observation for P09-35 |
| P09-36 | Wake activation latency | BLOCKED | Retained Phase 12 observation for P09-36 |
| P09-37 | Orb appearance latency | PARTIAL | Retained Phase 12 observation for P09-37 |
| P09-38 | Native tool latency | PASS | Retained Phase 12 observation for P09-38 |
| P09-39 | MCP tool latency | PASS | Retained Phase 12 observation for P09-39 |
| P09-40 | LLM time to first token | PASS | Retained Phase 11 2.378 s, Phase 13 refused admission. |
| P09-41 | LLM tokens per second | PASS | Retained Phase 11 48.43 tokens/s, Phase 13 refused admission. |
| P09-42 | TTS startup latency | PASS | Retained Phase 12 observation for P09-42 |
| P09-43 | Cancellation latency | PASS | Retained Phase 12 observation for P09-43 |
| P09-44 | Resource cleanup after execution | PARTIAL | Retained Phase 12 observation for P09-44 |
| P09-45 | Repeated voice activation stress | BLOCKED | Retained Phase 12 observation for P09-45 |
| P09-46 | Repeated tool execution stress | PASS | Retained Phase 12 observation for P09-46 |
| P09-47 | Concurrent requests | PASS | Retained Phase 12 observation for P09-47 |
| P09-48 | Repeated cancellation | PASS | stop.log, browser.log and tts.log cancellation and subsequent recovery. |
| P09-49 | Long-running sessions | NOT VERIFIED | Retained Phase 12 observation for P09-49 |
| P09-50 | Low memory conditions | PASS | Retained Phase 12 observation for P09-50 |
| P09-51 | Provider failures | PARTIAL | Retained Phase 12 observation for P09-51 |
| P09-52 | Database restart recovery | PASS | Retained Phase 12 observation for P09-52 |
| P09-53 | Memory leaks and orphan processes | PARTIAL | Retained Phase 12 observation for P09-53 |

### Phase 10

| ID | Requirement | V1 status | Evidence |
|---|---|---|---|
| P10-01 | Repository installation | PASS | Retained Phase 12 observation for P10-01 |
| P10-02 | Built wheel installation | PASS | Retained Phase 12 observation for P10-02 |
| P10-03 | Dependency installation | PASS | Retained Phase 12 observation for P10-03 |
| P10-04 | Optional dependency groups | PASS | Retained Phase 12 observation for P10-04 |
| P10-05 | Setup command | PASS | Retained Phase 12 observation for P10-05 |
| P10-06 | Start command | PASS | Retained Phase 12 observation for P10-06 |
| P10-07 | Stop command | PASS | Retained Phase 12 observation for P10-07 |
| P10-08 | Status command | PASS | Retained Phase 12 observation for P10-08 |
| P10-09 | Doctor command | PASS | Retained Phase 12 observation for P10-09 |
| P10-10 | Dashboard command | PARTIAL | Retained Phase 12 observation for P10-10 |
| P10-11 | Model management | PASS | Retained Phase 12 observation for P10-11 |
| P10-12 | Tool management | PASS | Retained Phase 12 observation for P10-12 |
| P10-13 | MCP management | PASS | Retained Phase 12 observation for P10-13 |
| P10-14 | Permission management | PASS | Retained Phase 12 observation for P10-14 |
| P10-15 | Audit history | PASS | Retained Phase 12 observation for P10-15 |
| P10-16 | Uninstallation isolated | PASS | Retained Phase 12 observation for P10-16 |
| P10-17 | Headless CLI operation | PASS | Retained Phase 12 observation for P10-17 |
| P10-18 | Documentation accuracy | PARTIAL | Retained Phase 12 observation for P10-18 |
| P10-19 | Public pip package claim | BLOCKED | Retained Phase 12 observation for P10-19 |
| P10-20 | Full pytest regression suite | PASS | pytest.log 203 passed, one opt-in skip |
| P10-21 | Ruff lint checks | PASS | lint.log clean |
| P10-22 | Ruff formatting checks | PASS | format.log 145 files |
| P10-23 | Mypy type checks | PASS | mypy.log 58 modules |
| P10-24 | React frontend tests | PASS | react-test.log authenticated Chromium |
| P10-25 | React production build | PASS | react-build.log production build |
| P10-26 | Python package build | PASS | build.log and twine.log sdist and wheel |
| P10-27 | Wheel installation | PASS | install.log and version.log isolated full environment |
| P10-28 | Dependency compatibility | PASS | dev-pip.log and pip.log clean |
| P10-29 | Offline smoke tests | PASS | offline.log no-route installed wheel smoke |
