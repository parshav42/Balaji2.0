![The BALAJI AI saffron orb appearing and fading in a loop](https://raw.githubusercontent.com/parshav42/Balaji2.0/balaji/docs/assets/balaji-orb-loop.gif)

# BALAJI AI

**Intelligence without the cloud.**

[![PyPI](https://img.shields.io/pypi/v/balaji-ai?label=PyPI&color=F28C18)](https://pypi.org/project/balaji-ai/)
[![Python](https://img.shields.io/pypi/pyversions/balaji-ai?color=F28C18)](https://pypi.org/project/balaji-ai/)
[![Linux](https://img.shields.io/badge/platform-Linux-F28C18)](https://github.com/parshav42/Balaji2.0)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-white)](https://github.com/parshav42/Balaji2.0/blob/main/LICENSE)
[![Alpha](https://img.shields.io/badge/release-alpha-F28C18)](https://github.com/parshav42/Balaji2.0/releases)
[![Local inference](https://img.shields.io/badge/inference-on--device-F28C18)](https://github.com/parshav42/Balaji2.0)
[![Offline by default](https://img.shields.io/badge/network-offline%20by%20default-white)](https://github.com/parshav42/Balaji2.0/blob/main/SECURITY.md)

![BALAJI AI — Intelligence without the cloud](https://raw.githubusercontent.com/parshav42/Balaji2.0/balaji/docs/assets/balaji-banner.png)

> **Experimental Linux alpha.** BALAJI AI is a local-first desktop and chat assistant. It can make mistakes; review every proposed action. No public PyPI release has been made yet.
>
> A Windows adapter is under development. Windows 10/11, physical audio, local inference, and desktop behavior have not been runtime-verified and are not advertised as supported.

## Meet BALAJI

Use local models and native tools from a terminal, web dashboard, or a small voice orb. Basic commands such as checking the time or listing tasks work without an LLM. Writing data or performing external actions stays behind explicit permissions and approval.

### What it can do

- Chat in the terminal or local dashboard, stream responses, and cancel an active request.
- Keep tasks, notes, reminders, approvals, and conversations in a local SQLite database.
- Search explicitly approved TXT, Markdown, and PDF documents. Keyword search works without embeddings; optional embeddings use local Ollama.
- Use Linux push-to-talk voice with local Whisper transcription and Piper speech. Raw microphone recordings are not retained by default.
- Request scoped desktop, filesystem, document, and browser tools. Review application launch proposals and approve actions before they run.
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

The following diagram shows the adapter target, not a Windows compatibility claim. Windows acceptance is still pending.

![Static BALAJI AI cross-platform adapter architecture](https://raw.githubusercontent.com/parshav42/Balaji2.0/balaji/docs/assets/balaji-cross-platform-architecture.png)

The database and settings remain on your device. SQLite data is plaintext, so protect your account and backups. BALAJI is not an operating-system sandbox.

## Install

The project is in alpha and is **not yet published on PyPI**. After an approved release, install it in a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --pre balaji-ai==0.1.0a3
balaji setup
balaji doctor
balaji start
balaji activate
```

For externally managed Linux Python installations, `pipx install --pre balaji-ai==0.1.0a3` is an alternative. The PyPI install command will work after publication approval; no upload or release is implied by this README.

### Hardware and downloads

- 64-bit Linux and Python 3.11 or newer are required. Python 3.11 and 3.12 are the tested/classified versions; compatibility on newer versions depends on upstream wheels.
- A GPU is optional. The reference setup is x86-64 with 4 GB RAM; under memory pressure, model inference or browser work may be declined.
- Allow about 10 GB of free disk for installation and a fresh setup, including temporary extraction. Browser engines need additional space.
- The package installs Python dependencies. Models and the Ollama runtime are separate, downloaded only during guided setup after review and approval. A small reference setup provisions Qwen3 0.6B, Whisper tiny.en, and Piper LJSpeech medium. Download sizes vary by architecture and availability.
- The desktop orb requires a graphical Linux session with X11 or XWayland and Qt system libraries. Voice additionally requires audio utilities, FFmpeg, a microphone, and working audio output.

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
