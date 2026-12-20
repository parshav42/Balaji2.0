# Balaji AI

A privacy-first personal AI assistant for local computers. Balaji uses Ollama for on-device inference, SQLite for conversation and task persistence, and a local document knowledge base. Linux is the initial target.

**Development status:** The master implementation includes a native Linux orb, local voice and custom wake training, scoped Linux tools, advanced memory and indexing, dedicated browser tools, generated documents, scheduling and authenticated dashboard management. The local installed-model benchmark and controlled browser/desktop fixtures pass. Physical wake-word, audio, Wayland placement and focus acceptance require target-device verification. See [implementation status](docs/IMPLEMENTATION_STATUS.md) and the [master report](docs/MASTER_IMPLEMENTATION_REPORT.md).

## Install and launch

Python 3.11 or 3.12 is recommended. The package is being prepared for PyPI and has not been published as part of this work.

From this checkout:

```bash
python -m venv .venv
source .venv/bin/activate
pip install .
balaji
```

For the native assistant install optional groups using `pip install -e '.[desktop,voice,wake,browser,documents]'`. See [native desktop instructions](docs/desktop-assistant.md).

Once released, the intended installation is `pip install balaji-ai`.

The first launch opens guided setup. Balaji detects available RAM, CPU, GPU, disk, audio devices, desktop and Ollama availability, and recommends a local quantized model. With approval, setup can install a checksum-verified Ollama runtime in your own directory on supported Linux architectures and pull a reviewed model. Existing local Ollama installations and compatible models are reused. The wizard can be repeated with `balaji setup` and saves progress before downloads. It supports finishing in limited mode when inference is unavailable.

Setup defaults to offline operation. In limited mode, terminal commands such as /time, /tasks, /memory, /remember, /search and /status continue to work locally. Public downloads require separate consent, and no operating-system packages are installed with administrator privileges. On Windows/macOS, runtime installation remains manual and the full product has yet to be tested on those platforms.

## Commands

| Command | Function |
| --- | --- |
| `balaji` | Guided setup, then native desktop when available or terminal fallback |
| `balaji chat` | Explicit headless terminal assistant |
| `balaji start`, `balaji activate`, `balaji stop-task`, `balaji stop` | Manage the native desktop and emergency cancellation |
| `balaji dashboard` | Open the authenticated secondary dashboard |
| `balaji scope`, `balaji index`, `balaji memory-config`, `balaji schedule`, `balaji workflow` | Manage approved scopes, memory and persistent local workflows |
| `balaji setup --desktop` | Configure optional speech and native desktop |
| `balaji setup` | Revisit guided configuration and model provisioning |
| `balaji doctor` | Show hardware, dependency and runtime diagnostics |
| `balaji doctor --json` | Machine-readable diagnostics |
| `balaji status` | Local configuration and runtime readiness |
| `balaji config` | Inspect persisted settings and data paths |
| `balaji models list` | List the reviewed catalog and installed models |
| `balaji models select qwen3:0.6b` | Save model selection; use setup if a download is needed |
| `balaji models fallback qwen3:0.6b` | Authorize that reviewed model for smaller installed-model fallback |
| `balaji models fallback --clear` | Revoke automatic fallback authorization |
| `balaji benchmark` | Measure the configured local model with a synthetic prompt |
| `balaji benchmark --cancel` | Also measure client cancellation and recovery |
| `balaji offline` | Save the offline preference |
| `balaji offline --restricted` | Block setup downloads as well |
| `balaji tools list`, `balaji tools inspect TOOL_ID` | List and inspect registered tools |
| `balaji tools enable TOOL_ID`, `balaji tools disable TOOL_ID` | Manage tool availability |
| `balaji tools run TOOL_ID --args '{}'` | Execute through the permission and verification workflow |
| `balaji mcp list`, `balaji mcp status`, `balaji mcp doctor` | Inspect registrations and check MCP health |
| `balaji mcp connect SERVER_ID`, `balaji mcp disconnect SERVER_ID` | Manage approved connections |
| `balaji mcp serve` | Export approved Balaji capabilities over stdio |
| `balaji permissions list`, `balaji permissions revoke TOOL_ID` | Review or revoke scoped permissions |
| `balaji audit list`, `balaji audit inspect EXECUTION_ID` | Inspect redacted execution history |
| `balaji online` | Allow explicitly approved remote HTTPS MCP servers |
| `balaji web` | Launch local dashboard at http://127.0.0.1:8000 |
| `balaji voice` | Existing Linux push-to-talk mode, with speech prerequisites installed |
| `balaji --help` | List currently implemented commands |

Settings and new database files live in your application data directory (`~/.local/share/balaji-ai` on Linux, or the directory specified by `BALAJI_HOME`). Existing source checkouts with `data/balaji.sqlite3` continue using that database unless you set an alternate data directory. `BALAJI_MODEL`, `BALAJI_DB`, `BALAJI_OLLAMA_URL` and `BALAJI_EMBED_MODEL` remain optional advanced overrides. The inference engine refreshes available resources and budgets context before loading a model. Newly requested models have bounded retention, with immediate release requested on low-memory profiles. Already resident shared models retain the service's policy. Swapping is excluded from the memory budget.

Terminal chat streams replies as they arrive. Press **Ctrl+C during generation** to stop and return to the same prompt. Both browser clients support stopping an active request. Incomplete answers are excluded from completed conversation history. Unambiguous local commands such as "What time is it?", "Show my tasks", "Show my saved memories", "Check system status" and "Search my documents for SQLite" work without LLM generation. Existing write commands retain explicit approvals.

Automatic fallback requires a smaller, installed and explicitly authorized reviewed model. Use the fallback command above to grant permission. Model selection in settings remains unchanged when a fallback is used. If no model safely fits, the CLI returns an actionable explanation and local commands remain usable.

## Current capabilities

- Local streamed terminal and dashboard chat, cancellation, resource-aware provider and context budgeting, bounded agent loop and explicit approval of memory/task modifications.
- SQLite-backed chat history, notes, tasks and approval state.
- Local TXT, Markdown and PDF ingestion from dashboard uploads, keyword retrieval and optional local Ollama embeddings.
- Linux voice through whisper.cpp, FFmpeg and Piper with no default retention of raw microphone recordings. Use `pip install '.[voice]'` for the Piper Python dependency. Install compatible local weights and audio dependencies using the [speech instructions](docs/speech.md). Hands-free voice uses a configured local wake model and remains optional.
- The original React/Vite chat source remains under `frontend/`. Run `uvicorn main:app --host 127.0.0.1 --port 8000` and `npm run dev` in that directory after installing its dependencies. React uses session-bound agent chat and includes a Tools & activity view for registry, MCP, permissions, approvals and execution history. The legacy stateless API remains available for existing clients. The packaged dashboard at the backend root supports history, streaming, documents, approvals, voice and tool management.

## Security and privacy

The application uses loopback Ollama endpoints and refuses redirects and HTTP proxies for them. A Balaji-started Ollama process disables cloud features and is stopped when that foreground session exits. An already running Ollama service uses its own settings; disable Ollama cloud features in that service for local-only usage. Catalog models are local quantized model weights.

The web interface is intended for a single local user. It requires the local owner token or authenticated browser session by default, with origin/host validation, browser-bound approvals and a centralized tool permission boundary. Multi-user authentication remains future work. Keep it on localhost. Existing memory and document storage is plaintext SQLite. See [SECURITY.md](SECURITY.md) and [the audit](docs/repository-audit.md).

## Development

```bash
pip install -e '.[dev]'
python -m pytest -q
python -m build
python -m twine check dist/*
```

For custom tools, local MCP examples and permission configuration, see [Phase 3 guide](docs/phase3-tools.md). See [inference engine](docs/inference-engine.md), [resource management](docs/resource-management.md), [benchmark results](docs/benchmark-results.md), [implementation plan](docs/implementation-plan.md), [progress](PROGRESS.md), [architecture decisions](docs/decisions/0001-package-and-runtime.md), and [contributing](CONTRIBUTING.md).

Original Balaji code is licensed under Apache 2.0. See [LICENSE](LICENSE) and [third-party inventory](docs/third-party-licenses.md).
