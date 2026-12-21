# Native Linux desktop assistant

Balaji uses the existing local agent, memory, permission engine and tool execution lifecycle behind a compact Qt orb. The primary graphical experience is a 54 logical pixel circular window with a transparent background, no title bar or permanent text box. It uses warm saffron and white gradients with state-dependent color and pulse. Idle animation stops and the orb hides. The main browser dashboard remains manually accessible.

## Install and launch

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[desktop,voice,wake,browser,documents]'
balaji setup --desktop
balaji doctor --json
balaji start
balaji activate
balaji stop-task
balaji stop
```

A Python 3.12 compatible wake training backend is included; openWakeWord ONNX integration is also available on Python 3.11. Local model and speech weights require separate explicit installation/configuration. If GUI libraries are missing, use `balaji chat`. `balaji desktop` runs in the foreground. With a configured graphical session and desktop enabled, plain `balaji` starts the desktop assistant. `balaji activate` provides an activation fallback if the tray or global shortcuts are unavailable. `balaji status` and `balaji doctor` report local runtime readiness.

For a hands-free session, configure a trained model using [speech setup](speech.md), enable wake detection, and start Balaji. Wake detection captures local audio only when explicitly enabled. The orb appears when activation is detected, follows listening/transcribing/thinking/executing/approval/speaking/completed/error states, and hides again when idle. Manual activation works without wake weights. The desktop's default shortcuts are Ctrl+Alt+Space and Ctrl+Alt+X, subject to X11 registration conflicts or Wayland GlobalShortcuts portal availability and user consent. Change `activate_shortcut` and `stop_shortcut` in settings to customize them. The tray or `balaji activate` / `balaji stop-task` remains available on unsupported compositors. The user can mute the microphone and pause the assistant.

A tool approval appears in a temporary compact popover showing the exact arguments and destination. The central dispatcher verifies identity and claims approval only once. Click the orb for compact text controls or copy the most recent result. Right-click for the tray-style menu. The settings popover configures wake model and orb diameter. Dragging and bottom-center positioning depend on compositor window-placement support. Qt uses logical pixels and the available geometry of the screen under the pointer. Native Wayland compositors retain control over top-level placement; XWayland via `QT_QPA_PLATFORM=xcb` is an optional operator choice where installed. Actual compositor focus/full-screen/multimonitor and physical microphone acceptance have to be tested on the target system.

## Background service and dashboard

`balaji start` creates one user-level desktop process with a private 0600 Unix-domain socket, owner credential validation and an exclusive lock. `balaji stop` stops it and `balaji stop-task` cancels the active voice turn and scheduled work. `balaji autostart enable` explicitly installs an XDG graphical-session startup entry. `balaji autostart disable` removes it. Use `balaji service install` to create the optional headless scheduler user unit and then `systemctl --user daemon-reload` and `systemctl --user enable --now balaji-scheduler.service` only if desired. Stop and disable that service before removing its unit. The scheduler lock allows one worker per application data directory. The GUI must run in the user's graphical session. Unfinished scheduled effects are marked uncertain after a restart and are not automatically replayed.

`balaji dashboard` opens the secondary local management interface. `balaji web` runs the API/dashboard at localhost:8000 and prints the private local token file location. Open the dashboard with `balaji dashboard` and enter the private token if your browser is not already authenticated. The launcher does not place the credential in its command-line arguments. All protected `/api/` requests require the owner token or an HttpOnly same-site browser session. Browser origin validation, exact per-action approval and registered scopes still apply. Programmatic clients can use `Authorization: Bearer TOKEN`. The explicit `BALAJI_API_DEV=1` setting is for isolated legacy development fixtures.

## Linux tools and file scopes

```bash
balaji scope add /absolute/path/to/approved-folder
balaji tools list
balaji tools run linux__system_info
balaji tools run linux__list_applications --args '{"query":"code"}'
balaji tools run linux__open_application --args '{"application":"code.desktop"}'
balaji tools run files__find_files --args '{"query":"resume"}'
balaji tools run files__create_file --args '{"path":"/absolute/path/to/approved-folder/note.txt","content":"Local note"}'
balaji scope remove /absolute/path/to/approved-folder
```

Installed XDG desktop entries are reviewed by the operator for launch. The AT-SPI adapter uses the system's GI bindings and semantic accessibility methods; it rejects password roles and binds actions to a named accessible target. Inspect the desktop first, then provide the exact element ID and name. Clipboard support uses `wl-copy`/`wl-paste` or X11 `xclip` when installed. Volume uses `wpctl`. The tool inventory exposes available operations and returns failures when technologies are absent. File access walks descriptors without following symlinks, excludes sensitive paths and hard-linked regular files, creates exclusively, and moves atomically without overwrite. Launching a system file manager hands a validated pathname to the desktop service; it is still subject to the desktop process's OS privileges and concurrency.

## Memory, approved indexing and documents

```bash
balaji memory-config --recall on --episodes on
balaji index add /absolute/path/to/approved-folder
balaji index sync
balaji tools run memory__recall --args '{"query":"Python"}'
balaji tools run documents__generate --args '{"path":"/absolute/path/to/approved-folder/tasks.xlsx","tasks":true}'
balaji index remove /absolute/path/to/approved-folder
```

Approve the underlying filesystem root first and deliberately opt in to the exact index directory. Scan runs are bounded and compare document digests. Removed or changed files are synchronized and excluded credential-like files are skipped. Revoked directories are excluded from retrieval. TXT, Markdown, PDF, DOCX, XLSX, CSV and selected code formats are supported. No arbitrary code is evaluated. Optional local Ollama embeddings fall back to keyword retrieval. Automatic memory retrieval and episodic persistence are opt-in. Explicit update, delete, export and expiry are supported by the shared SDK. Generated files are checked by native libraries where appropriate and verified against their saved bytes.

## Browser and workflows

Install the `browser` extra and use Playwright's Chromium installation instructions for browser binaries, or configure an existing compatible installed Chromium executable. Browser downloads are a separate operator action. The default is a dedicated visible Balaji profile. Remote traffic requires the online preference and exact approved HTTPS origins. Loopback HTTP is available for local controlled fixtures. All network tools require individual confirmation. Requests to other origins, redirects, service workers and WebSockets are blocked by the application's browser network layer. Browser binaries and native plugins retain their operating-system privileges.

```bash
balaji online
balaji browser-config add https://example.com
balaji tools run browser__open --args '{"url":"https://example.com"}'
balaji tools run browser__read
balaji tools run browser__inspect
balaji offline
```

Use `balaji browser-config search 'https://your-approved-search-host.example/search?q={query}'` after approving the exact origin to enable the search tool. Browser read/inspect yields actual DOM text, accessible targets and links. Forms require exact target names and approved values, with obvious authentication fields blocked. Passwords, payment data and CAPTCHA remain manual. Approve downloads/uploads separately with an approved path; redirects and unexpected destinations fail closed. A dashboard/orb is a long-lived browser session; CLI commands close their own worker connection when the CLI exits. Optional email/calendar/messaging/productivity integrations use the already reviewed MCP registration workflow with explicit provider credentials and permissions. No real external service is configured by default.

A workflow JSON file contains `name`, optional `description`, `input_schema` and one to eight `steps`, each with `tool`, exact `arguments` and optional `require_verified`. An argument can refer to a declared input using `{"$input":"name"}`. For example:

```json
{"name":"time_report","steps":[{"tool":"builtin__get_current_time","arguments":{},"require_verified":true}]}
```

Run `balaji workflow add workflow.json` then `balaji workflow run time_report`. A workflow binds each tool's definition fingerprint, audits each step and stops on a failed/unverified step by default. Code execution and arbitrary shell steps are excluded.

## Reminders and persistent schedules

```bash
balaji schedule add "Study" --at 2026-12-21T06:00:00 --repeat once
balaji schedule add "Review notes" --at 2026-12-21T17:00:00 --repeat daily
balaji schedule list
balaji schedule history
balaji schedule cancel JOB_ID
```

Timezone defaults to the system IANA zone and can be overridden with the `timezone` setting. Use a future local or offset-aware ISO timestamp. `--missed run` coalesces a missed occurrence; `--missed skip` skips overdue occurrences older than 60 seconds. `balaji schedule workflow NAME --at TIMESTAMP --inputs '{}'` reviews a named workflow fingerprint and schedules it; background execution can use only permissions eligible for automatic invocation. A scheduled workflow needing new confirmation stops at the authorization boundary. The desktop worker triggers notifications while the orb is hidden; `balaji schedule service` runs a standalone headless scheduler. Physical notification delivery and compositor behavior should be checked on the target device.


## Phase 11 platform and speech verification

On this Pantheon Wayland laptop the native Qt tool window took keyboard focus. The safe native fallback uses status notifications. The auto backend selects XWayland when the display and xcb-cursor library are available, remaining inside the current Wayland login session. The 54-pixel XWayland orb was observed with retained scratch-editor focus, real Piper time response and automatic hiding. The current compositor does not expose the GlobalShortcuts portal; set Ctrl+Alt+Space / Ctrl+Alt+X in the desktop keyboard settings to the installed `balaji activate` and `balaji stop-task` commands. See [Phase 11 manual verification](USER_MANUAL_VERIFICATION.md) for reproducible user-local dependency provisioning and actual remaining tests.

Use `balaji voice-models list` and `balaji voice-models install en_US-ljspeech-medium` to discover and explicitly provision the reviewed Piper voice. The installer pins upstream file hashes, validates actual WAV synthesis and preserves existing files. Hindi/Marathi / automatic language uses an available multilingual tiny model or an explicitly configured `balaji voice-config --whisper-model PATH`. Actual tiny-model synthetic Hindi/Marathi recognition was inaccurate. The synthetic wake classifier failed hold-out acceptance and is disabled until human-labeled data are available.

`balaji index sensitive` lists flagged derived document IDs. `balaji index quarantine` previews IDs and requires confirmation before removing those index records. Source documents are retained. See [security](../SECURITY.md).
