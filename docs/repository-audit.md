# Repository audit

Audit date: 2026-12-19. Baseline: commit 17c19ca plus the existing local comment in balaji/agent.py.

## Existing product

| Component | Existing implementation | Decision |
| --- | --- | --- |
| Terminal and web | Interactive Python CLI, FastAPI routes, local HTML/JS dashboard with SSE, browser recording and playback | Package the working entry points and static assets. |
| Inference | Standard-library Ollama HTTP client, streaming, optional embeddings | Keep protocol support and add setup/model configuration. Replace provider internals in Phase 2. |
| Agent | Five-turn bounded tool loop, seven allowlisted tools, user confirmation for writes, persistent web approvals | Preserve APIs. Move enforcement and tool discovery into MCP in Phase 3. |
| Storage | SQLite notes, tasks, messages, approvals, documents/chunks | Preserve schema and existing databases. Expand memory/indexing in Phase 5. |
| Retrieval | TXT, Markdown, PDF, character chunks, optional Ollama embeddings and keyword scoring | Preserve current retrieval. Add scoped ingestion, provenance and incremental hybrid indexing in Phase 5. |
| Voice | Linux ALSA/PulseAudio, FFmpeg, whisper.cpp and Piper; browser silence detection and conversation mode | Preserve actual speech execution. Provision speech models and add wake-word pipeline in Phase 6. |
| Frontend | A served web dashboard and an orphaned React build index whose JS/CSS assets are ignored | Package the served dashboard. The original React source is absent. |
| Build | Requirements files, GitHub Actions, no package metadata, license or console script | Introduce a src-layout distribution and documented installation. |

## Risks and limitations

- Existing defaults place personal data in the checkout, with permissions inherited from the user umask. No guided setup or hardware-based configuration exists.
- Local Ollama address validation alone leaves HTTP proxy/redirect exposure. Model name and context size are fixed, and runtime lifecycle is manual.
- The REST API is localhost-only with trusted-host and origin checks. It has no local user authentication. Direct local callers can access data and approvals.
- Current tools have limited shape checking and separate dispatch and approval logic. Web approvals are single-use but do not resume plans, and status is inferred from result strings. Model prompt instructions alone cannot enforce security.
- Retrieval is bounded to the newest 3000 chunks, lacks consistent embedding-version metadata, provenance, scope, deletion and a vector index. Conversation memory is not yet classified or retention-controlled.
- Voice needs separately installed operating-system dependencies, engine and weights. No trained wake-word model or physical-device validation exists.
- No source license previously existed. Original code licensing and a third-party inventory are needed before release.
- Windows and macOS runtime behavior, accessibility, actual tool reliability and low-memory inference performance have not been tested.

## Baseline

Python 3.12.3 on Linux. After installing test tooling into the existing virtual environment, the complete existing suite passed: **45 tests in 2.02 seconds**. Tests use temporary SQLite databases and simulated model/speech inputs. The host has approximately 3.6 GiB total RAM, less than 1 GiB available during inspection, and an existing Ollama service with qwen3:1.7b, qwen3:4b and nomic-embed-text. No model inference or download was performed in the audit.

## Selected branch

During inspection the working tree switched to branch balaji (12c2f96). Its tracked backend comprises main.py and llm/llm.py, serving a stateless chat endpoint through the OpenAI-compatible local Ollama interface. The React/Vite source implements a chat UI, with fixed Qwen model labels and in-memory conversation history. The voice and memory architecture sketch is present, without corresponding runtime implementations. The baseline working modules and regression tests above came from main, where these capabilities already exist. Phase 1 combines them into the package and preserves the selected branch's frontend and original chat request/response format.
