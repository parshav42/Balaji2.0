# Phase 3 implementation report

**Date:** 2026-12-20  
**Repository:** `parshav42/Balaji2.0`  
**Working branch:** `balaji`

## 1. Executive summary

Phase 3 extends the existing local-first Phase 1 and Phase 2 foundation with a native Tool SDK, an MCP client and restricted MCP server, a shared capability registry, centralized scoped authorization, an explicit durable execution lifecycle, cancellation, verification, persistent audit logging and operator controls in the CLI and both browser dashboards. Routine native operations remain independent of inference and require no MCP subprocess. External integrations are opt-in and use the same permission boundary. The partial MCP implementation present in the working tree was retained and strengthened. The initial full suite passed 127 tests with one opt-in live-model test skipped.

## 2. Architecture diagram

```mermaid
flowchart LR
  User[CLI / React / Web / MCP exports] --> Router[Deterministic intents and capability router]
  Agent[Local model agent] --> Router
  Router --> Registry[Shared registry and Tool SDK]
  Router --> Policy[Scoped permissions and approval claims]
  Policy --> Lifecycle[Bounded execution and cancellation]
  Lifecycle --> Native[Native tools]
  Lifecycle --> MCP[MCP SDK client]
  MCP --> Local[Approved stdio peer]
  MCP --> Remote[Authorized Streamable HTTPS peer]
  Native --> Verify[Observe and verify]
  MCP --> Verify
  Lifecycle --> Audit[(SQLite execution and audit data)]
  Policy --> Audit
  Verify --> Audit
```

The [architecture document](architecture.md) includes the detailed system and observe-act-verify sequence diagrams.

## 3. Completed features

| Area | Delivered |
| --- | --- |
| Tool SDK and inventory | Typed metadata, sync/async handlers, required input/output schemas, duplicate rejection, validation, capability search, permission/platform/resource filtering, enable/disable and unregister |
| Local MCP client | Official `ClientSession`, bounded stdio transport, negotiation, paginated capability discovery, resource/prompt retrieval, exact executable approval, health checks, bounded stale-connection retry, deadlines, cancellation and cleanup |
| HTTP MCP client | Restricted authenticated Streamable HTTPS, operator-approved exact endpoint, TLS, OS keyring credentials, offline denial and response limits |
| MCP exports | Safe default system/time read tools, explicitly selected task/memory/document tools, central authorization and one-time private dispatch binding |
| Router | Deterministic native intent handling, relevant schema selection, risk/resource/provider ranking with recent health and observed latency, model proposal allowlist and future adapter interface |
| Permission engine | Per-tool identity and revision, ask/once/session/always/deny, expiry, revocation, exact caller/session/arguments/destination binding and atomic approval claims |
| Execution | Unique IDs, validated transitions, progress, cancellation and deadlines, output-schema checks, observable SQLite mutation verification, unverified/uncertain outcomes and no side-effect retries |
| Auditing | Redacted metadata, decision and approval state, execution history, filters, configurable retention and deletion |
| Interfaces | CLI commands, original packaged dashboard and React Tools & activity controls, chat approvals and cancellation, doctor integration |
| Resource management | Lazy SDK connections, two bounded native worker slots, two MCP connection slots, no unbounded operation queue, profile-based memory checks and idle connection cleanup |

## 4. Files created

The following files are new relative to the Phase 2 Git commit, including MCP components and peer integration tests already present as untracked working-tree files when this task began.

- `src/balaji/mcp/__init__.py`, `types.py`, `sdk.py`, `catalog.py`, `registry.py`, `router.py`, `dispatcher.py`, `lifecycle.py`, `state.py`, `client.py`, `stdio.py`, `builtin_server.py`, `admin.py`
- `frontend/src/ToolsPanel.jsx`
- `tests/integration/test_mcp_permissions.py`, `test_mcp_remote.py`, `test_phase3_sdk.py`
- `examples/phase3_native.py`, `phase3_mcp_server.py`, `phase3_benchmark.py`
- `docs/phase3-tools.md`, `phase3-report.md`

## 5. Files modified

- Python entry points and runtime: `src/balaji/agent.py`, `cli.py`, `config.py`, `intents.py`, `legacy_chat.py`, `rag.py`, `resource_manager.py`, `server.py`, `storage.py`, `terminal.py`, `tools.py`, `voice.py`
- Dashboard: `src/balaji/web/dashboard.js`, `index.html`, `frontend/src/App.jsx`, `styles.css`, `frontend/vite.config.js`
- Packaging and CI: `pyproject.toml`, `MANIFEST.in`, `.github/workflows/tests.yml`
- Documentation: `README.md`, `SECURITY.md`, `PROGRESS.md`, `CHANGELOG.md`, `docs/architecture.md`, `implementation-plan.md`, `resource-management.md`, `benchmark-results.md`, `third-party-licenses.md`
- Regression test compatibility: `tests/conftest.py`, `tests/integration/test_inference_runtime.py`, `tests/test_agent_api.py`, `tests/test_rag.py`, `tests/test_voice.py`, `tests/test_voice_api.py`

The working-tree MCP regression test explicitly exercises `native=False` for the first-party stdio transport, preserving real protocol coverage while native execution is the normal default. Previously existing tests remain present. Minor import and type fixes allow full-source Ruff/mypy checks. React retains its visual layout and now uses session-bound agent chat. The legacy stateless API remains available. The Vite proxy preserves the browser-facing Host so the backend can enforce same-origin writes. External font fetching was removed so the React UI can render offline with local fallback fonts.

## 6. Database changes

The idempotent SQLite initializer creates additive tables and adds missing columns in an atomic migration. Original tasks, memory, conversations, documents, chunks and the approval table remain compatible.

| Table | Purpose |
| --- | --- |
| `mcp_servers` | Approved server configuration, fingerprint and revision |
| `mcp_permissions` | Exact tool grants and expiry (`expires` added) |
| `mcp_browser_callers` | Hashed browser authority and expiry |
| `mcp_approval_bindings` | Tool identity, destination, argument digest, caller, revision, expiry, process claim and execution link |
| `tool_executions` | Execution ID, session, tool, current state, decision, approval, duration, verification, error and process ownership |
| `tool_events` | Ordered lifecycle transitions with timestamps |
| `tool_preferences`, `mcp_connection_preferences` | Persistent enable/disable controls |
| `mcp_dispatch_tokens` | Expiring single-use authorization binding for exact MCP dispatch |
| `mcp_audit` | Metadata-only policy and dispatch events |

Legacy pending approvals without authority binding expire safely, and claimed actions from a dead process become uncertain. Migration was verified using a fixture with existing task and legacy permission tables. Approval expiry and one-use claims are atomic. Audit retention defaults to 30 days in settings. Deleting old execution events preserves the assistant's primary records.

## 7. Test and build results

| Check | Result |
| --- | --- |
| Starting working-tree baseline | 127 passed, 1 skipped |
| Full Phase 3 regression suite | 143 passed, 1 skipped |
| Ruff (`src/balaji`, `tests`, Phase 3 examples) | Passed |
| mypy (`src/balaji`, 40 source files) | Passed |
| React production build | Passed |
| Packaged dashboard JS syntax | Passed |
| Headless Chromium UI smoke (React and packaged dashboard) | Passed |
| Wheel and sdist build | Passed |
| Twine metadata validation | Passed, both artifacts |
| Installation in fresh virtual environment | Passed |
| `pip check` in fresh environment | Passed |
| Installed offline smoke test outside checkout | Passed |

The optional live inference test was skipped because its explicit opt-in flag was unset. Other tests use isolated databases and local loopback peers including the HTTPS fixture, with no paid APIs or model downloads. Installed-wheel verification covered offline chat, native tools, approved task persistence, actual local MCP registration/discovery/execution/disconnection, revoked permissions, audit inspection and the packaged dashboard API/static assets. Headless Chromium with the installed backend verified React native tool runs, tool enable/disable, approval and verified task creation, execution history, audit, real first-party MCP connect/disconnect, offline chat and packaged dashboard tool management. The UI check exposed and confirmed a correction to the Vite proxy Host handling.

## 8. Security validation

- Unknown/unapproved server and tool rejection before execution, schema validation and duplicate ID detection, malformed wire response handling, definition fingerprint change detection and exact destination validation passed.
- Explicit write/external confirmation, caller-bound browser isolation, one-use grants, session grants, revocation, expiry, simultaneous approval clicks and crash/replay recovery passed.
- Direct MCP dispatch without an authorized execution binding was denied. Public stdio default exports and explicit private export restrictions passed. Native recursive invocation was denied.
- Offline and restricted modes blocked remote connections before credential access. A local TLS fixture verified authenticated HTTPS calls, untrusted certificate rejection and redirect rejection.
- Metadata-only audit and history tests verified that synthetic credentials, raw arguments and external prompt-injection payloads were absent from audit records. External outputs are handled as data. Cross-origin browser mutations were blocked.
- Timeout, cancellation, output validation, verification failure and concurrent-worker saturation tests passed. Interrupted external effects remain uncertain and receive no automatic retry.

## 9. Performance measurements

Controlled measurements on the 3.61 GiB Linux host (Python 3.12) compared with a temporary Phase 2 checkout using the same interpreter and isolated home. Measured Phase 3 results include 217.63 ms to the offline terminal prompt, 36.15 MiB terminal idle RSS, 42.113 ms median deterministic native time invocation with audit writes, 0.414 ms permission check, 631.666 ms cold MCP discovery and 184.925 ms median warm MCP echo. Native cancellation took 30.988 ms and the local MCP client cancellation/cleanup took 156.648 ms. The connected process tree sampled 118.32 MiB RSS, two concurrent native handlers sampled a peak of 62.15 MiB, and stdio disconnect left zero fixture child processes. Phase 2 had 159.55 ms startup, 32.60 MiB idle RSS and 0.009 ms native time lookup before the durable authorization and lifecycle overhead.

Full figures, methodology, limitations and commands are in [benchmark results](benchmark-results.md). These are synthetic local measurements, and live inference performance remains unverified.

## 10. Installation and execution commands

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
python -m pytest -q
python -m ruff check src/balaji tests
python -m mypy src/balaji --follow-imports=silent --ignore-missing-imports
python -m build
python -m twine check dist/*
balaji doctor
balaji web
```

For the React interface with the backend running on localhost:

```bash
npm --prefix frontend ci
npm --prefix frontend run build
npm --prefix frontend run dev
```

## 11. Working usage examples

```bash
python examples/phase3_native.py
balaji tools run builtin__get_current_time
balaji tools run builtin__create_task --args '{"description":"Review Phase 3"}'
balaji audit list

balaji offline
balaji mcp add example --stdio "$(command -v python)" --arg="$(realpath examples/phase3_mcp_server.py)"
balaji mcp connect example
balaji permissions set example__echo ask
balaji tools run example__echo --args '{"value":"Hello from local MCP"}'
balaji mcp disconnect example
```

Review and confirm the registration and individual side effects at the prompts. Run `balaji mcp serve` to expose the default local time/system capabilities. Explicit `--allow-tool` flags permit selected other exports. See the [complete guide](phase3-tools.md) for tool authoring, HTTP configuration, public MCP approvals, audits, CLI and dashboard operation.

## 12. Known limitations

- The runtime supports an individual local user, with host/origin controls and caller-bound browser approvals. Multi-user authentication, OS process isolation, per-user data separation and encrypted SQLite storage require later work. Local executable registration and native extension installation are explicit trust decisions. An arbitrary approved program retains the privileges of the launching OS user.
- External MCP tool actions and resource/prompt results may lack a trustworthy independent verifier. Their result state is unverified. A dropped connection can leave an operation's outcome uncertain.
- Native sync cancellation is cooperative. The dispatcher returns by the deadline and a handler ignoring its token keeps its worker slot until it exits. Arbitrary OS subprocess descendants can have independent lifecycles.
- The supported HTTP mode is authenticated HTTPS at a fixed endpoint using an OS-store bearer token. OAuth negotiation, broad HTTP compatibility and dynamic MCP resource templates require further integrations. Schemas are deliberately limited to bounded object schemas, with remote references and regex-based constraints rejected.
- Process-local MCP connections close at CLI exit or after their idle interval. Long-lived management is available in the dashboard process. A separate CLI disconnect persists the disable preference and blocks subsequent requests from other Balaji processes when they next check the registration.
- Custom Python SDK extensions register within the application process through trusted initialization code. Automatic third-party plugin installation/loading is outside this phase.
- React and the packaged dashboard passed a local headless Chromium interaction smoke in development and production preview. Physical Linux desktop automation, audio devices, live Ollama throughput and real external HTTPS services remain environment-dependent.

## 13. Pending tasks

- Live model inference/runner memory benchmarking when a reviewed model fits available physical RAM.
- Physical desktop/device validation, and broader multi-user/local threat hardening in subsequent phases.
- Phase 4 filesystem, system and Linux accessibility/platform adapters, followed by later voice, browser, productivity, scheduling and service phases as defined by the [implementation plan](implementation-plan.md).

## 14. Phase 4 readiness assessment

The shared SDK, capability preference, scoped permissions, approval binding, execution history, cancellation and observable verification provide the required foundation for introducing narrowly scoped Linux filesystem/system operations. The `CapabilityProvider` protocol supports future AT-SPI, X11, Wayland, browser and vision adapters. Phase 4 should define explicit file roots and action constraints, validate paths and permissions, verify changes, and exercise the threat and failure cases for each new capability before exposing it. Existing local tools continue to operate without a language model or remote service. All changes are local to the `balaji` working branch.
