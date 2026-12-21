![The BALAJI AI saffron orb appearing and fading in a loop](https://raw.githubusercontent.com/parshav42/Balaji2.0/balaji/docs/assets/balaji-orb-loop.gif)

# BALAJI AI

**Intelligence without the cloud.**

[![TestPyPI](https://img.shields.io/badge/TestPyPI-0.1.0a4_preview-F28C18)](https://test.pypi.org/project/balaji-ai/)
![Python](https://img.shields.io/badge/Python-3.11_|_3.12-F28C18)
![Windows](https://img.shields.io/badge/Windows-experimental-555555)
[![Linux](https://img.shields.io/badge/platform-Linux-F28C18)](https://github.com/parshav42/Balaji2.0)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-white)](https://github.com/parshav42/Balaji2.0/blob/main/LICENSE)
[![Alpha](https://img.shields.io/badge/release-alpha-F28C18)](https://github.com/parshav42/Balaji2.0/releases)
[![Local inference](https://img.shields.io/badge/inference-on--device-F28C18)](https://github.com/parshav42/Balaji2.0)
[![Offline by default](https://img.shields.io/badge/network-offline%20by%20default-white)](https://github.com/parshav42/Balaji2.0/blob/main/SECURITY.md)

![BALAJI AI — Intelligence without the cloud](https://raw.githubusercontent.com/parshav42/Balaji2.0/balaji/docs/assets/balaji-banner.png)

> **Experimental alpha 4 · Linux and Windows preview**
> Activate once, ask a question and keep talking while the orb listens. Follow-up listening requires consent. Wake detection ships off. Windows hardware acceptance and reliable live speech recognition remain open.

## Meet BALAJI

Use local models and native tools from a terminal, web dashboard, or a small voice orb. Basic commands such as checking the time or listing tasks work without an LLM. Writing data or performing external actions stays behind explicit permissions and approval.

### What it can do

- Chat in the terminal or local dashboard, stream responses, and cancel an active request.
- Keep tasks, notes, reminders, approvals, and conversations in a local SQLite database.
- Search explicitly approved TXT, Markdown, and PDF documents. Keyword search works without embeddings; optional embeddings use local Ollama.
- Use Linux push-to-talk voice with local Whisper transcription and Piper speech. Raw microphone recordings are not retained by default.
- Request scoped desktop, filesystem, document, and browser tools. Exact installed apps can launch without a prompt. Confirm sensitive operations individually.
- Create text documents, spreadsheets, or simple presentations; merge PDFs (annotations and forms are not preserved).
- Connect optional MCP servers only after explicit registration and approval. Remote HTTPS connections require online mode.

## See it running

These are genuine screenshots captured from the packaged interfaces served by a running local BALAJI instance. They show an isolated, empty demo profile; the screenshots have not been fabricated or retouched.

**Local dashboard**

![BALAJI local dashboard running on localhost](https://raw.githubusercontent.com/parshav42/Balaji2.0/balaji/docs/assets/balaji-dashboard.png)

**Chat workspace**

![BALAJI chat workspace running locally](https://raw.githubusercontent.com/parshav42/Balaji2.0/balaji/docs/assets/balaji-chat.png)

## How it works

Requests pass from the CLI, desktop orb, or local dashboard through a bounded agent and shared permission boundary. Local inference uses Ollama over loopback HTTP. Native tools run under the current operating-system user; approved remote MCP tools are an explicit opt-in.

![Static BALAJI AI local-first architecture diagram](https://raw.githubusercontent.com/parshav42/Balaji2.0/balaji/docs/assets/balaji-architecture.png)

**Inside a voice session**

```text
Tray / shortcut / optional validated wake model
                    │
                    ▼
            Orb + local capture ◄──── consented follow-up
                    │                         ▲
                 Whisper                      │
                    ▼                         │
             Agent → scoped tools → reply → Piper
                        │                     │
             SQLite permissions       timeout / dismissal
                                              ▼
                                            idle
```

Linux and experimental Windows adapters provide the platform services below.

![Static BALAJI AI cross-platform adapter architecture](https://raw.githubusercontent.com/parshav42/Balaji2.0/balaji/docs/assets/balaji-cross-platform-architecture.png)

The database and settings remain on your device. SQLite data is plaintext, so protect your account and backups. BALAJI is not an operating-system sandbox.

## Install

Use a fresh directory. After approval download the exact TestPyPI wheel below. For a local preview, put the supplied wheel here and skip the download line. Verify the SHA-256 against the release checksums before installing.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip --isolated download --index-url https://test.pypi.org/simple/ --no-deps --only-binary=:all: balaji-ai==0.1.0a4
sha256sum balaji_ai-0.1.0a4-py3-none-any.whl
python -m pip --isolated install --index-url https://pypi.org/simple/ ./balaji_ai-0.1.0a4-py3-none-any.whl
python -m pip check
balaji setup --desktop
balaji doctor
balaji voice-config --continuous on --timeout 30 --wake off
balaji permissions set builtin__list_tasks always
balaji start
balaji activate
```

Ask “What time is it?” Wait for the reply, then say “List my tasks.” Say “Go to sleep” to end the session. “Stop listening” pauses capture. Disable follow-ups with `balaji voice-config --continuous off` while stopped.

The explicit grant above remembers one local read. Review grants with `balaji permissions list`. Use `balaji permissions revoke builtin__list_tasks` to deny it or `balaji permissions set builtin__list_tasks ask` to prompt. The source distribution includes Linux setup, the Windows PowerShell checklist and wake evaluation in `docs/INSTALL.md`, `docs/WINDOWS_TEST.md` and `docs/WAKE_WORD_EVALUATION.md`.

### Hardware and downloads

- Use 64-bit Linux or an experimental Windows x64 test account with Python 3.11 or newer. Python 3.11 and 3.12 are the tested/classified versions; compatibility on newer versions depends on upstream wheels.
- A GPU is optional. The reference setup is x86-64 with 4 GB RAM; under memory pressure, model inference or browser work may be declined.
- Allow about 10 GB of free disk for installation and a fresh setup, including temporary extraction. Browser engines need additional space.
- The package installs Python dependencies. Models and the Ollama runtime are separate, downloaded only during guided setup after review and approval. A small reference setup provisions Qwen3 0.6B, Whisper tiny.en, and Piper LJSpeech medium. Download sizes vary by architecture and availability.
- On Linux the desktop orb requires a graphical session with X11 or XWayland and Qt system libraries. Voice additionally requires audio utilities, FFmpeg, a microphone, and working audio output.

Setup prints proposed system-package commands for review; normal operation runs as your user. Review [third-party licenses](https://github.com/parshav42/Balaji2.0/blob/main/docs/third-party-licenses.md) before approving downloads. No cloud account, API key, or subscription is required for local inference.

## Privacy architecture

- **Local by default:** inference uses loopback Ollama. A BALAJI-started Ollama process disables cloud features; an independently running Ollama service has its own settings.
- **Network is deliberate:** setup downloads require consent. Remote MCP requires an approved server and explicit online mode; browser tools use a dedicated profile and approved origins.
- **Actions are gated:** scoped permissions, argument validation, approvals, cancellation, outcome checks, and metadata-only audit records share a central execution boundary.
- **Your data stays local:** settings and SQLite records are stored in your user data directory. Database contents are plaintext; keep backups private.
- **Not a sandbox:** native tools and approved subprocesses have the permissions of your OS user. Use synthetic data when evaluating the alpha.

Read the [security policy](https://github.com/parshav42/Balaji2.0/blob/main/SECURITY.md) before enabling integrations.

## CLI

| Command | Purpose |
| --- | --- |
| `balaji test-report > balaji-report.json` | Save a limited environment summary without paths, device names or transcripts |
| `balaji --help` | List implemented commands |
| `balaji setup` | Review hardware, dependencies, and local model provisioning |
| `balaji doctor` / `balaji doctor --json` | Diagnose the environment |
| `balaji start`, `balaji activate`, `balaji stop-task`, `balaji stop` | Start, activate, cancel, or stop the desktop assistant |
| `balaji chat` | Start an interactive terminal session |
| `balaji dashboard` / `balaji web --port 8000` | Open or serve the local dashboard |
| `balaji status`, `balaji config` | Inspect readiness and local configuration |
| `balaji models list`, `balaji models select MODEL` | Review and select a local model |
| `balaji scope list`, `balaji scope add PATH` | Manage approved filesystem roots |
| `balaji index list`, `balaji index add PATH` | Manage approved document indexing |
| `balaji tools list`, `balaji tools inspect TOOL_ID` | Review available tools |
| `balaji permissions list`, `balaji permissions revoke TOOL_ID` | Review or revoke tool grants |
| `balaji mcp list`, `balaji mcp status`, `balaji mcp doctor` | Inspect MCP registrations and health |
| `balaji schedule list`, `balaji workflow list` | Review local schedules and workflows |
| `balaji offline --restricted` / `balaji online` | Set network preferences |
| `balaji audit list`, `balaji benchmark` | Inspect execution metadata or measure local inference |

Use `balaji voice` for manual push-to-talk after speech setup. Wake-word activation is off by default and no wake model ships with this alpha.

## Known limitations

- The Linux replay recognized two synthesized commands and dismissal. Live microphone capture did not establish two correct answers. Qt reported an exposed XWayland orb between turns. Human visibility and audible output remain unconfirmed.
- No representative held-out results exist for Hey Balaji, Balaji or Suno. Keep all disabled. Echo rejection and eight-hour standby are unverified.

- English speech recognition is inconsistent, especially for short application names. Retry or use text chat, and deny incorrect proposals.
- Wake-word activation is disabled by default. Physical microphone and speaker performance depends on the host.
- Native Wayland support is incomplete. Orb placement, global shortcuts, focus, and window observation vary by compositor; XWayland may be needed.
- A 4 GB machine can refuse inference or browser work under memory pressure. Model answers and multi-step plans can be wrong.
- A desktop launch can be accepted without independent confirmation that the application window opened. Already completed actions cannot be undone by cancellation.
- Windows adapter behavior is experimental and unverified; no Windows screenshot is included because a genuine Windows capture is not available.
- Local chat, settings, and document data are plaintext SQLite. Debug output may reveal transcripts, arguments, or results.
- The application targets a single local user. Multi-user authentication and OS-level isolation are not provided.

See the [alpha release notes](https://github.com/parshav42/Balaji2.0/blob/main/RELEASE_NOTES.md) and [security policy](https://github.com/parshav42/Balaji2.0/blob/main/SECURITY.md) before testing.

## Contributing

Contributions and reproducible reports are welcome. Use synthetic data, keep databases, model files, recordings, credentials, and personal documents out of commits, and include focused tests for behavior changes.

```bash
python -m pip install -e '.[dev]'
python -m pytest -q
python -m ruff check src/balaji tests
python -m mypy src/balaji --follow-imports=silent --ignore-missing-imports
python -m build
python -m twine check --strict dist/*.whl dist/*.tar.gz
```

Read [contribution guidance](https://github.com/parshav42/Balaji2.0/blob/main/CONTRIBUTING.md), [architecture](https://github.com/parshav42/Balaji2.0/blob/main/docs/architecture.md), and the [Apache 2.0 license](https://github.com/parshav42/Balaji2.0/blob/main/LICENSE). Third-party assets retain their own terms.

---

**BALAJI AI** · Intelligence without the cloud. · Built for local control.
