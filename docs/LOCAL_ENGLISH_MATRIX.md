# Local English requirement matrix, 21 December 2026

Only PASS earns credit. Prior evidence references the [preserved English baseline](V1_ENGLISH_ACCEPTANCE_MATRIX.md) by ID. Four previously partial rows gained evidence. P02-12 and P09-51 share the same live interruption trial. Automatic service restart is outside that provider recovery test. Wake-dependent scenarios remain partial or blocked.

| ID | Requirement | Status | Basis |
|---|---|---|---|
| P01-01 | Fresh isolated installation | PASS | [Rechecked](FINAL_INSTALLATION_REPORT.md) |
| P01-02 | Wheel installation | PASS | [Rechecked](FINAL_INSTALLATION_REPORT.md) |
| P01-03 | CLI startup | PASS | [Rechecked](FINAL_INSTALLATION_REPORT.md) |
| P01-04 | FastAPI startup | PASS | Prior P01-04 |
| P01-05 | React dashboard startup | PASS | Prior P01-05 |
| P01-06 | SQLite initialization | PASS | Prior P01-06 |
| P01-07 | SQLite migrations | PASS | Prior P01-07 |
| P01-08 | Existing database compatibility | PASS | Prior P01-08 |
| P01-09 | Configuration loading | PASS | Prior P01-09 |
| P01-10 | Hardware detection | PASS | Prior P01-10 |
| P01-11 | Dependency detection | PASS | Prior P01-11 |
| P01-12 | Diagnostic commands | PASS | Prior P01-12 |
| P01-13 | Offline startup | PASS | Prior P01-13 |
| P01-14 | Error handling | PASS | Prior P01-14 |
| P01-15 | Clean shutdown | PASS | Prior P01-15 |
| P01-16 | Restart recovery | PASS | Prior P01-16 |
| P02-01 | Ollama connectivity | PASS | Prior P02-01 |
| P02-02 | Actual local model inference | PASS | [Rechecked](local-acceptance/live-final.log) |
| P02-03 | Model discovery | PASS | Prior P02-03 |
| P02-04 | Hardware-aware selection/admission | PASS | Prior P02-04 |
| P02-05 | Streaming responses | PASS | Prior P02-05 |
| P02-06 | Context management | PARTIAL | Prior P02-06 |
| P02-07 | Token budgeting | PARTIAL | Prior P02-07 |
| P02-08 | Conversation continuity | PASS | Prior P02-08 |
| P02-09 | Fallback authorization | PARTIAL | Prior P02-09 |
| P02-10 | Inference cancellation | PASS | [Rechecked](local-acceptance/live-final.log) |
| P02-11 | Timeout handling | PARTIAL | Prior P02-11 |
| P02-12 | Recovery after model failure | PASS | [Actual interruption followed by generation after provider restart](local-acceptance/provider-final.log) |
| P02-13 | Recovery after cancellation | PASS | [Rechecked](local-acceptance/live-final.log) |
| P02-14 | Resource cleanup | PARTIAL | Prior P02-14 |
| P02-15 | Deterministic commands without Ollama | PASS | Prior P02-15 |
| P02-16 | Offline inference (no external network) | PASS | [Rechecked](local-acceptance/live-final.log) |
| P03-01 | Tool SDK | PASS | Prior P03-01 |
| P03-02 | Tool registration | PASS | Prior P03-02 |
| P03-03 | Dynamic discovery | PASS | Prior P03-03 |
| P03-04 | Schema validation | PASS | Prior P03-04 |
| P03-05 | Native tool execution | PASS | Prior P03-05 |
| P03-06 | MCP client initialization | PASS | Prior P03-06 |
| P03-07 | Local MCP connection | PASS | Prior P03-07 |
| P03-08 | Remote MCP authorization | PARTIAL | Prior P03-08 |
| P03-09 | MCP tool discovery | PASS | Prior P03-09 |
| P03-10 | Actual MCP tool execution | PASS | Prior P03-10 |
| P03-11 | MCP server functionality | PASS | Prior P03-11 |
| P03-12 | Capability routing | PASS | Prior P03-12 |
| P03-13 | Permission enforcement | PASS | Prior P03-13 |
| P03-14 | Approval workflow | PASS | Prior P03-14 |
| P03-15 | Permission revocation | PASS | Prior P03-15 |
| P03-16 | Permission expiration | PASS | Prior P03-16 |
| P03-17 | Execution state transitions | PASS | Prior P03-17 |
| P03-18 | Tool cancellation | PASS | Prior P03-18 |
| P03-19 | Tool timeout | PARTIAL | Prior P03-19 |
| P03-20 | Duplicate execution prevention | PASS | Prior P03-20 |
| P03-21 | Observe act verify execution | PARTIAL | Prior P03-21 |
| P03-22 | Audit logging | PASS | Prior P03-22 |
| P03-23 | Secret redaction | PASS | Prior P03-23 |
| P03-24 | No execution path bypasses central permissions | PARTIAL | Prior P03-24 |
| P03-25 | Remote authenticated TLS test | PARTIAL | Prior P03-25 |
| P04-01 | Linux distribution desktop display detection | PASS | Prior P04-01 |
| P04-02 | Open an installed application | PASS | [Rechecked](FINAL_VOICE_ACCEPTANCE_REPORT.md) |
| P04-03 | Open a folder | PARTIAL | Prior P04-03 |
| P04-04 | Detect application window | PASS | [Rechecked](DESKTOP_AUTOMATION_ACCEPTANCE.md) |
| P04-05 | Switch between applications | BLOCKED | Prior P04-05 |
| P04-06 | Read accessible UI elements | PASS | Prior P04-06 |
| P04-07 | Click accessible button | PASS | Prior P04-07 |
| P04-08 | Enter text | PASS | Prior P04-08 |
| P04-09 | Read permitted clipboard content | PASS | Prior P04-09 |
| P04-10 | Copy authorized clipboard | PASS | Prior P04-10 |
| P04-11 | Paste authorized content | PASS | Prior P04-11 |
| P04-12 | Search files | PASS | Prior P04-12 |
| P04-13 | Read files | PASS | Prior P04-13 |
| P04-14 | Create files | PASS | Prior P04-14 |
| P04-15 | Rename files | PASS | Prior P04-15 |
| P04-16 | Move files | PASS | Prior P04-16 |
| P04-17 | Manage authorized directories | PASS | Prior P04-17 |
| P04-18 | Battery information | PASS | Prior P04-18 |
| P04-19 | CPU information | PASS | Prior P04-19 |
| P04-20 | RAM information | PASS | Prior P04-20 |
| P04-21 | Disk information | PASS | Prior P04-21 |
| P04-22 | Supported volume control | PASS | Prior P04-22 |
| P04-23 | X11 separate environment | PARTIAL | Prior P04-23 |
| P04-24 | Wayland operations | PARTIAL | Prior P04-24 |
| P04-25 | S02 spoken open VS Code | PARTIAL | Prior P04-25 |
| P04-26 | S03 spoken available RAM | PARTIAL | Prior P04-26 |
| P05-01 | Short term memory | PASS | Prior P05-01 |
| P05-02 | Long term memory | PASS | Prior P05-02 |
| P05-03 | Working memory interaction context | PASS | Prior P05-03 |
| P05-04 | Episodic memory | PASS | Prior P05-04 |
| P05-05 | Memory persists after restart | PASS | Prior P05-05 |
| P05-06 | Memory updates | PASS | Prior P05-06 |
| P05-07 | Memory deletion | PASS | Prior P05-07 |
| P05-08 | Memory export | PASS | Prior P05-08 |
| P05-09 | Duplicate detection | PASS | Prior P05-09 |
| P05-10 | Relevant memory retrieval | PASS | Prior P05-10 |
| P05-11 | Context-aware retrieval | PASS | Prior P05-11 |
| P05-12 | Document indexing | PASS | Prior P05-12 |
| P05-13 | Incremental indexing | PASS | Prior P05-13 |
| P05-14 | Modified document synchronization | PASS | Prior P05-14 |
| P05-15 | Deleted document synchronization | PASS | Prior P05-15 |
| P05-16 | Local embeddings | PASS | Prior P05-16 |
| P05-17 | Keyword fallback | PASS | Prior P05-17 |
| P05-18 | Source attribution | PASS | Prior P05-18 |
| P05-19 | Retrieval accuracy | PASS | Prior P05-19 |
| P05-20 | TXT processing | PASS | Prior P05-20 |
| P05-21 | PDF processing | PASS | Prior P05-21 |
| P05-22 | DOCX processing | PASS | Prior P05-22 |
| P05-23 | CSV processing | PASS | Prior P05-23 |
| P05-24 | XLSX processing | PASS | Prior P05-24 |
| P05-25 | Markdown processing | PASS | Prior P05-25 |
| P05-26 | Python source processing | PASS | Prior P05-26 |
| P05-27 | Deleted memory absent from recall | PASS | Prior P05-27 |
| P05-28 | Deleted document absent from retrieval | PASS | Prior P05-28 |
| P05-29 | Unauthorized directory index denial | PASS | Prior P05-29 |
| P05-30 | Memory expiration | PASS | Prior P05-30 |
| P05-31 | Automatic episodic context | PARTIAL | Prior P05-31 |
| P05-32 | S04 remember Python across restart then delete | PARTIAL | Prior P05-32 |
| P06-01 | Actual microphone device | PASS | Prior P06-01 |
| P06-02 | Actual speaker output | PASS | Prior P06-02 |
| P06-03 | Wake-word detection | BLOCKED | Prior P06-03 |
| P06-04 | Hey Balaji activation | BLOCKED | Prior P06-04 |
| P06-05 | Standalone Balaji activation when configured | BLOCKED | Prior P06-05 |
| P06-06 | Push-to-talk | PASS | [Physical push-to-talk via activation IPC](FINAL_VOICE_ACCEPTANCE_REPORT.md) |
| P06-07 | Voice activity detection | PASS | Prior P06-07 |
| P06-08 | Silence detection | PASS | Prior P06-08 |
| P06-09 | English transcription | PARTIAL | [Rechecked](FINAL_VOICE_ACCEPTANCE_REPORT.md) |
| P06-12 | Local text-to-speech | PASS | Prior P06-12 |
| P06-13 | Audio playback | PASS | Prior P06-13 |
| P06-14 | Voice interruption | PARTIAL | Prior P06-14 |
| P06-15 | Microphone mute | PASS | Prior P06-15 |
| P06-16 | Background noise handling | PARTIAL | Prior P06-16 |
| P06-17 | Temporary recording cleanup | PASS | Prior P06-17 |
| P06-18 | Self activation prevention | NOT VERIFIED | Prior P06-18 |
| P06-19 | Recovery after microphone failure | PARTIAL | Prior P06-19 |
| P06-20 | Recovery after audio output failure | PASS | Prior P06-20 |
| P06-21 | Wake detection latency | BLOCKED | Prior P06-21 |
| P06-22 | False activation rate | PARTIAL | Prior P06-22 |
| P06-23 | Missed activation rate | PARTIAL | Prior P06-23 |
| P06-24 | Speech recognition accuracy labeled sample | PARTIAL | Prior P06-24 |
| P06-25 | Speech-to-text latency | PASS | Prior P06-25 |
| P06-26 | Text-to-speech latency | PASS | Prior P06-26 |
| P06-27 | Interruption latency | PASS | Prior P06-27 |
| P06-28 | S01 spoken current time with orb/dismissal | PARTIAL | [Rechecked](FINAL_VOICE_ACCEPTANCE_REPORT.md) |
| P07-01 | Browser launch | PASS | Prior P07-01 |
| P07-02 | Website navigation | PASS | Prior P07-02 |
| P07-03 | Tab management | PASS | Prior P07-03 |
| P07-04 | DOM inspection | PASS | Prior P07-04 |
| P07-05 | Accessibility-based interaction | PASS | Prior P07-05 |
| P07-06 | Form filling | PASS | Prior P07-06 |
| P07-07 | Structured information extraction | PASS | Prior P07-07 |
| P07-08 | Authorized download | PASS | Prior P07-08 |
| P07-09 | Authorized upload | PASS | Prior P07-09 |
| P07-10 | Browser session management | PASS | Prior P07-10 |
| P07-11 | Browser cancellation | PASS | Prior P07-11 |
| P07-12 | Browser failure recovery | PASS | Prior P07-12 |
| P07-13 | Observe-act-verify execution | PASS | Prior P07-13 |
| P07-14 | Create TXT | PASS | Prior P07-14 |
| P07-15 | Create DOCX | PASS | Prior P07-15 |
| P07-16 | Create PDF | PASS | Prior P07-16 |
| P07-17 | Create XLSX | PASS | Prior P07-17 |
| P07-18 | Create CSV | PASS | Prior P07-18 |
| P07-19 | Email integration | BLOCKED | Prior P07-19 |
| P07-20 | Calendar integration | BLOCKED | Prior P07-20 |
| P07-21 | Messaging integration | BLOCKED | Prior P07-21 |
| P07-22 | GitHub integration | BLOCKED | Prior P07-22 |
| P07-23 | Task management | PASS | Prior P07-23 |
| P07-24 | Reusable workflow execution | PASS | Prior P07-24 |
| P07-25 | Workflow failure recovery | PASS | Prior P07-25 |
| P07-26 | Browser search | PASS | Prior P07-26 |
| P07-27 | Manual sign-in/CAPTCHA handling | PARTIAL | Prior P07-27 |
| P07-28 | S05 create Excel with five daily tasks | PARTIAL | Prior P07-28 |
| P07-29 | S06 summarize controlled PDF | PARTIAL | Prior P07-29 |
| P07-30 | S07 open website and read title | PARTIAL | [Rechecked](local-acceptance/visible-browser.log) |
| P07-31 | S09 prepare an email without sending | PARTIAL | Prior P07-31 |
| P08-01 | Wake causes small circular orb | BLOCKED | Prior P08-01 |
| P08-02 | No full application window on activation | PARTIAL | Prior P08-02 |
| P08-03 | No dashboard automatically opened | PARTIAL | Prior P08-03 |
| P08-04 | No terminal automatically opened | PARTIAL | Prior P08-04 |
| P08-05 | Active application keyboard focus retained | PASS | Prior P08-05 |
| P08-06 | Listen to user after activation | BLOCKED | Prior P08-06 |
| P08-07 | Process user command from orb | PARTIAL | Prior P08-07 |
| P08-08 | Execute correct action from orb | PASS | Prior P08-08 |
| P08-09 | Speak or present actual result | PASS | Prior P08-09 |
| P08-10 | Automatic dismissal after completion | PASS | Prior P08-10 |
| P08-11 | Default 48–56 logical pixels | PASS | Prior P08-11 |
| P08-12 | Circular shape | PASS | Prior P08-12 |
| P08-13 | Transparent surrounding background | PASS | Prior P08-13 |
| P08-14 | No title bar | PASS | Prior P08-14 |
| P08-15 | No rectangular border | PASS | Prior P08-15 |
| P08-16 | Smooth lightweight animation | PARTIAL | Prior P08-16 |
| P08-17 | Default position | PARTIAL | Prior P08-17 |
| P08-18 | Configurable position/drag | PARTIAL | Prior P08-18 |
| P08-19 | DPI scaling | PARTIAL | Prior P08-19 |
| P08-20 | Multi monitor behavior | NOT VERIFIED | Prior P08-20 |
| P08-21 | No unintended focus stealing | PASS | Prior P08-21 |
| P08-22 | Hidden visual state | PASS | Prior P08-22 |
| P08-23 | Listening visual state | PASS | Prior P08-23 |
| P08-24 | Transcribing visual state | PASS | Prior P08-24 |
| P08-25 | Thinking visual state | PASS | Prior P08-25 |
| P08-26 | Executing visual state | PASS | Prior P08-26 |
| P08-27 | Speaking visual state | PASS | Prior P08-27 |
| P08-28 | Awaiting approval visual state | PASS | Prior P08-28 |
| P08-29 | Completed visual state | PASS | Prior P08-29 |
| P08-30 | Error visual state | PASS | Prior P08-30 |
| P08-31 | Muted visual state | PASS | Prior P08-31 |
| P08-32 | Cancelled visual state | PASS | Prior P08-32 |
| P08-33 | Ctrl Alt Space global shortcut | BLOCKED | Prior P08-33 |
| P08-34 | Ctrl Alt X global shortcut | BLOCKED | Prior P08-34 |
| P08-35 | Compact approval popover | PASS | Prior P08-35 |
| P08-36 | System tray integration | PARTIAL | Prior P08-36 |
| P08-37 | Background service | PASS | Prior P08-37 |
| P08-38 | Autostart configuration | PASS | Prior P08-38 |
| P08-39 | Single instance protection | PASS | Prior P08-39 |
| P08-40 | Restart recovery | PASS | Prior P08-40 |
| P08-41 | Clean shutdown | PASS | Prior P08-41 |
| P08-42 | Secure local IPC | PASS | Prior P08-42 |
| P08-43 | Manual dashboard opening | PARTIAL | Prior P08-43 |
| P08-44 | Reminder scheduling | PASS | Prior P08-44 |
| P08-45 | Recurring tasks | PASS | Prior P08-45 |
| P08-46 | Missed task handling | PASS | Prior P08-46 |
| P08-47 | Scheduled task cancellation | PASS | Prior P08-47 |
| P08-48 | S08 remind me in two minutes to study | PARTIAL | Prior P08-48 |
| P08-49 | S12 use assistant with another active application | PARTIAL | Prior P08-49 |
| P09-01 | Prompt injection resistance | PARTIAL | Prior P09-01 |
| P09-02 | Tool argument injection | PASS | Prior P09-02 |
| P09-03 | Malicious MCP responses | PARTIAL | Prior P09-03 |
| P09-04 | Unauthorized execution | PASS | Prior P09-04 |
| P09-05 | Permission bypass | PASS | Prior P09-05 |
| P09-06 | Arbitrary shell execution | PASS | Prior P09-06 |
| P09-07 | Path traversal | PASS | Prior P09-07 |
| P09-08 | Symlink scope escapes | PASS | Prior P09-08 |
| P09-09 | Credential leakage | PASS | Prior P09-09 |
| P09-10 | Unauthorized network access | PASS | Prior P09-10 |
| P09-11 | Recursive agent loops | NOT VERIFIED | Prior P09-11 |
| P09-12 | Duplicate side effects | PASS | Prior P09-12 |
| P09-13 | Malicious document instructions | PARTIAL | Prior P09-13 |
| P09-14 | Malicious browser instructions | PARTIAL | Prior P09-14 |
| P09-15 | Unauthorized local API requests | PASS | Prior P09-15 |
| P09-16 | LLM cannot approve own actions | PARTIAL | Prior P09-16 |
| P09-17 | Sensitive operations require confirmation | PASS | Prior P09-17 |
| P09-18 | Unknown tools denied | PASS | Prior P09-18 |
| P09-19 | Remote providers not used silently | PASS | Prior P09-19 |
| P09-20 | Secrets redacted from logs | PASS | Prior P09-20 |
| P09-21 | Cancellation stops additional execution steps | PASS | Prior P09-21 |
| P09-22 | Completed external actions reported accurately | PARTIAL | Prior P09-22 |
| P09-23 | S10 emergency cancellation long operation | PARTIAL | Prior P09-23 |
| P09-24 | S11 disconnected internet offline functionality | PARTIAL | Prior P09-24 |
| P09-25 | Cold startup latency | PASS | Prior P09-25 |
| P09-26 | Warm startup latency | PASS | Prior P09-26 |
| P09-27 | Idle core RAM | PASS | Prior P09-27 |
| P09-28 | Idle graphical RAM | PASS | Prior P09-28 |
| P09-29 | Idle wake listener RAM | BLOCKED | Prior P09-29 |
| P09-30 | Total idle application RAM | PARTIAL | Prior P09-30 |
| P09-31 | Peak inference RAM | PASS | [Client, runner and aggregate PSS](FINAL_PERFORMANCE_REPORT.md) |
| P09-32 | Peak speech recognition RAM | PASS | Prior P09-32 |
| P09-33 | Peak browser automation RAM | PASS | Prior P09-33 |
| P09-34 | Idle CPU usage | PASS | Prior P09-34 |
| P09-35 | Active execution CPU usage | PASS | Prior P09-35 |
| P09-36 | Wake activation latency | BLOCKED | Prior P09-36 |
| P09-37 | Orb appearance latency | PARTIAL | Prior P09-37 |
| P09-38 | Native tool latency | PASS | Prior P09-38 |
| P09-39 | MCP tool latency | PASS | Prior P09-39 |
| P09-40 | LLM time to first token | PASS | Prior P09-40 |
| P09-41 | LLM tokens per second | PASS | Prior P09-41 |
| P09-42 | TTS startup latency | PASS | Prior P09-42 |
| P09-43 | Cancellation latency | PASS | Prior P09-43 |
| P09-44 | Resource cleanup after execution | PARTIAL | Prior P09-44 |
| P09-45 | Repeated voice activation stress | BLOCKED | Prior P09-45 |
| P09-46 | Repeated tool execution stress | PASS | Prior P09-46 |
| P09-47 | Concurrent requests | PASS | Prior P09-47 |
| P09-48 | Repeated cancellation | PASS | Prior P09-48 |
| P09-49 | Long-running sessions | NOT VERIFIED | Prior P09-49 |
| P09-50 | Low memory conditions | PASS | Prior P09-50 |
| P09-51 | Provider failures | PASS | [Transport failure surfaced and next generation completed](local-acceptance/provider-final.log) |
| P09-52 | Database restart recovery | PASS | Prior P09-52 |
| P09-53 | Memory leaks and orphan processes | PARTIAL | Prior P09-53 |
| P10-01 | Repository installation | PASS | Prior P10-01 |
| P10-02 | Built wheel installation | PASS | Prior P10-02 |
| P10-03 | Dependency installation | PASS | Prior P10-03 |
| P10-04 | Optional dependency groups | PASS | Prior P10-04 |
| P10-05 | Setup command | PASS | Prior P10-05 |
| P10-06 | Start command | PASS | Prior P10-06 |
| P10-07 | Stop command | PASS | Prior P10-07 |
| P10-08 | Status command | PASS | Prior P10-08 |
| P10-09 | Doctor command | PASS | Prior P10-09 |
| P10-10 | Dashboard command | PARTIAL | Prior P10-10 |
| P10-11 | Model management | PASS | Prior P10-11 |
| P10-12 | Tool management | PASS | Prior P10-12 |
| P10-13 | MCP management | PASS | Prior P10-13 |
| P10-14 | Permission management | PASS | Prior P10-14 |
| P10-15 | Audit history | PASS | Prior P10-15 |
| P10-16 | Uninstallation isolated | PASS | Prior P10-16 |
| P10-17 | Headless CLI operation | PASS | Prior P10-17 |
| P10-18 | Documentation accuracy | PARTIAL | Prior P10-18 |
| P10-19 | Public pip package claim | BLOCKED | Prior P10-19 |
| P10-20 | Full pytest regression suite | PASS | Prior P10-20 |
| P10-21 | Ruff lint checks | PASS | Prior P10-21 |
| P10-22 | Ruff formatting checks | PASS | Prior P10-22 |
| P10-23 | Mypy type checks | PASS | Prior P10-23 |
| P10-24 | React frontend tests | PASS | Prior P10-24 |
| P10-25 | React production build | PASS | Prior P10-25 |
| P10-26 | Python package build | PASS | Prior P10-26 |
| P10-27 | Wheel installation | PASS | Prior P10-27 |
| P10-28 | Dependency compatibility | PASS | Prior P10-28 |
| P10-29 | Offline smoke tests | PASS | Prior P10-29 |
