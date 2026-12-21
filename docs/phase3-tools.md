# Phase 3 tool SDK, MCP and permissions

## Install and use

From the repository root with Python 3.11 or 3.12, install `pip install -e '.[dev]'`. MCP uses the pinned official Python SDK 1.30.0 for sessions, protocol messages, capability negotiation, HTTP transport and server handlers. Local deterministic commands require neither an Ollama model nor an MCP process. Optional speech remains an extra. Remote servers and their credential store are loaded lazily.

```bash
balaji tools list
balaji tools inspect builtin__get_current_time
balaji tools run builtin__get_current_time
balaji tools run builtin__create_task --args '{"description":"Review Phase 3"}'
balaji tools disable builtin__create_task
balaji tools enable builtin__create_task
balaji permissions list
balaji permissions set builtin__get_current_time once --seconds 300
balaji permissions revoke builtin__get_current_time
balaji permissions set builtin__get_current_time always
balaji audit list --tool builtin__create_task
balaji audit inspect EXECUTION_ID
balaji audit prune
balaji doctor --json
```

Tool run emits structured transitions to stderr and the final structured result to stdout. Mutations request operator confirmation. Ctrl+C cancels cooperative native work or the active MCP transport. Terminal `/time`, `/tasks`, `/task DESCRIPTION`, `/memory`, `/remember FACT`, `/search QUERY`, `/status` and `/capability CAPABILITY` use the permission boundary. Unsupported slash commands return an actionable response. Ordinary conversational questions continue through local inference.

## Native SDK developer guide

Define a unique namespace and name, developer-controlled version, human-readable description, object input/output JSON Schemas, required scoped permission(s), timeout in seconds, memory estimate in bytes, network dependency, risk, side-effect classification, cancellability and compatible platforms. Pass a handler receiving `(arguments: dict, cancel: Cancellation)` and returning `Outcome`. Both `def` and `async def` are supported. A verifier receives `(arguments, outcome, cancel)` and returns a Boolean based on observed evidence. An absent verifier yields `unverified`. Sync code should call `cancel.check()` during longer operations and use time-bounded I/O. Async handlers receive task cancellation. Exceptions are normalized to safe error categories.

`register_native()` returns a registered `Tool` and validates metadata and schemas, detects duplicate IDs, and fingerprints the definition. Register only code you trust. The SDK works in the process where the caller explicitly registers the tool. Builtins are installed with the package. A separately launched CLI or dashboard must initialize the extension in that process to discover it. A developer can use the `register_provider` interface to integrate multiple tools into a future application adapter.

```python
from balaji import storage
from balaji.mcp import dispatcher, state
from balaji.mcp.sdk import register_native
from balaji.mcp.types import Outcome

storage.init_db()


def calculate(args, cancel):
    cancel.check()
    return Outcome("success", "Calculation completed.", {"sum": args["a"] + args["b"]})


def verify(args, result, cancel):
    cancel.check()
    return result.data["sum"] - args["a"] == args["b"]


tool = register_native(
    namespace="example",
    name="add",
    version="1.0.0",
    description="Add two integers",
    input_schema={
        "type": "object",
        "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
        "required": ["a", "b"],
        "additionalProperties": False,
    },
    output_schema={"type": "object", "properties": {"sum": {"type": "integer"}}, "required": ["sum"]},
    permission="system.read",
    handler=calculate,
    verifier=verify,
    timeout=2,
    capabilities=("arithmetic",),
)
# Explicit operator authorization in trusted host code.
state.set_permission(tool, "once")
result = dispatcher.invoke(tool.id, {"a": 7, "b": 12}, state.local_caller("example"))
assert result.ok and result.verification == "verified"
```

Run the complete isolated example with `python examples/phase3_native.py`. Extension metadata also accepts `permissions`, `memory_bytes`, `network`, `risk`, `side_effect`, `cancellable`, `platforms`, `capabilities`, `provider` and `read`. A registered custom tool is denied until an operator assigns a permission. Change the version when handler behavior changes and review the corresponding grant. `inventory.discover(permissions=..., platform=..., max_memory_bytes=..., enabled_only=True)` filters the inventory. `inventory.search(capability)` ranks eligible providers by provider type, risk, recent execution health, resource estimate, connection readiness and observed latency (timeout budget when there is no sample). `inventory.unregister(tool_id)` removes registered extensions and invalidates grants in the current database. Enable/disable settings persist across restarts.

## Local MCP integration

The included [synthetic MCP server](../examples/phase3_mcp_server.py) exposes echo, a bounded wait, a resource and a prompt. Install Balaji, then use these commands from the checkout to register the exact local Python executable and script.

```bash
balaji offline
balaji mcp add example --stdio "$(command -v python)" --arg="$(realpath examples/phase3_mcp_server.py)"
# Review the executable and arguments, then answer y to approve.
balaji mcp list
balaji mcp connect example
balaji mcp tools example
balaji permissions set example__echo ask
balaji tools run example__echo --args '{"value":"Hello locally"}'
balaji mcp disconnect example
balaji mcp remove example
```

The client starts approved local processes on demand using an argument vector, limited environment and the official protocol session. Discovery negotiates capabilities, validates and pages schemas, and adds tools to the common registry under a unique server namespace. Resource and prompt definitions become individually authorizable registry entries with derived IDs. Use `balaji tools inspect TOOL_ID` to view their target. Resource reads and prompt retrieval follow the same explicit authorization and size limits as tool invocation. `balaji mcp doctor [SERVER_ID]` exercises discovery and protocol health. `balaji mcp status` shows current process-local connections and saved eligibility. A short-lived CLI `connect` performs a real handshake and discovery and enables later lazy connections. Its connection closes at command exit. A dashboard keeps its connection for active use, with idle cleanup. A CLI `disconnect` persists the disabled preference, closes its own connection, and blocks further outbound requests by other Balaji processes. A separate dashboard worker observes the preference when it next uses the server; idle connections close within the configured implementation interval.

The executable path must be absolute. Use `--arg=VALUE` for flags. The registration fingerprint covers the exact executable and every existing absolute file argument, such as the example script. A changed executable, file, argument vector or registration revision requires a new approval. Imported dependencies and relative paths remain within the approved process's OS trust boundary. Balaji launches only the executable that the operator registers. Package download or installation is the operator's separate action.

### Streamable HTTP

```bash
balaji online
balaji mcp add service --remote https://your-approved-host.example/mcp
balaji mcp connect service
balaji mcp tools service
balaji offline
```

Use a real endpoint you are authorized to contact. The remote transport requires HTTPS, an exact endpoint, TLS certificate verification, a bearer credential stored in an approved OS keyring backend and a per-tool `ask` grant. The hidden credential prompt requires a TTY. Redirects, ambient proxies, URL credentials and requests to other destinations are blocked. The remote integration tests use a local HTTPS fixture and synthetic token. `offline` and `restricted` block remote MCP before credential lookup or connection. Local stdio works in either mode. The application policy cannot restrict networking performed independently by approved native code or external subprocesses.

### Serve Balaji capabilities

```bash
balaji mcp serve
balaji mcp serve --allow-tool list_tasks --allow-tool create_task
balaji mcp serve --allow-tool search_memory --allow-tool search_documents
```

Use the chosen command as the stdio launch command of an MCP client. Stdio is a protocol stream and is normally launched by a client. The default exports current time and system status. Explicit flags enable task management, private memory retrieval or approved indexed-document search using the existing implementations. Central permission restrictions still apply. A write produces a pending approval with an operator command, such as `balaji mcp approve TOKEN`. Review the exact destination and arguments and confirm locally. The original request reports a pending result; use the exported read capability to observe the confirmed state afterward. The export server supports only its selected native capabilities and cannot forward peer MCP calls or launch the agent loop.

## Scoped permission model

The scope vocabulary includes `time.read`, `tasks.read`, `tasks.write`, `memory.read`, `memory.write`, `documents.read`, `documents.write`, `filesystem.read`, `filesystem.write`, `system.read`, `system.execute`, `network.access`, `browser.read`, `browser.write`, `desktop.control` and `email.send`. External servers receive a server-specific scope and remote tools also require network access. Each grant binds the exact tool ID and definition. Other scopes, tool IDs and unapproved registrations are denied. Builtin read scopes are allowed for the local owner by default. Public MCP exports of private records require deliberate operator selection. Local task and memory mutations retain their explicit approval workflow.

| Mode | Behavior |
| --- | --- |
| `deny` | Persistent denial, including after a definition change |
| `ask` | Confirmation for this exact invocation, expires after ten minutes |
| `once` | Atomically consumes a single preauthorized read invocation and changes to `ask` |
| `session` | First confirmation authorizes eligible reads for that caller and session in the running process |
| `always` | Persistent grant for the exact eligible read definition |

`--seconds` gives an optional absolute grant expiry. Unknown or expired grants deny access. `revoke` and tool disable invalidate pending claims. HIGH and CRITICAL risks, non-read effects, network operations and all unclassified external MCP capabilities require individual confirmation. LOW represents ordinary read operations, MEDIUM reversible changes, HIGH external/sensitive actions and CRITICAL privileged or consequential actions. A model can propose a call but cannot alter the database's settings, grants or registrations through a tool.

## Execution and audit

Lifecycle transitions are `requested → validating → authorizing → approved → executing → verifying → completed`, with `awaiting_approval`, `denied`, `failed`, `timed_out`, `cancelled`, `verification_failed` and `unverified` as applicable. Each invocation gets a unique execution ID. Approval retries claim one durable execution atomically. A restart marks stale in-flight work uncertain/failed, without repeating effects. A result includes status, tool and execution IDs, text and structured output, elapsed milliseconds, verification and a safe error category. `ok` describes the tool/protocol result. Check the separate verification and execution state for evidence of completion.

Tool executions, events and audit data in SQLite record timestamps, session, scope-bound decision, approval and execution state, duration, error and verification. Raw arguments and tool output are excluded from those tables. Approvals and existing conversation storage have their own privacy and persistence behavior. The database is owner-only plaintext. Returned external results are treated as untrusted data and successful external payloads are summarized in durable conversation/approval history. Use `balaji audit list --limit N --tool TOOL_ID --session SESSION`, `balaji audit inspect EXECUTION_ID` and `balaji audit prune`. Configure `audit_retention_days` in the local settings JSON (default 30, range 1–3650). Pruning removes old terminal execution and audit/event rows while preserving tasks, notes, documents and conversations.

Native code uses two bounded worker slots, and MCP uses at most two live connections with one operation per connection. Busy requests get an immediate error. Idle MCP connections release their processes after 60 seconds. Client discovery retries a stale closed connection once within the discovery deadline, and side-effecting calls have no automatic retry. Wire frames, discovered definitions and result sizes are bounded. Platform restrictions, network mode, risk and memory requirements use live checks and the Phase 2 profile reserve. Cooperative native cancellation stops waiting promptly. A synchronous handler ignoring cancellation can continue until it returns, holding its bounded slot. External writes interrupted after dispatch are uncertain; check observable state before trying again.

## Dashboards and API

`balaji web` opens the packaged dashboard. Open **Tools & activity** to inspect definitions, enable/disable, set/revoke permissions, connect/disconnect approved MCP servers, run tools, cancel active executions and review metadata-only history. Existing chat, voice, document upload and approvals remain accessible. The React/Vite client provides the same management functions in its sidebar and retains its chat interface. To run React, start the backend then use `npm --prefix frontend run dev`. `npm --prefix frontend run build` generates its independent production build. Both Vite development and preview proxies preserve the browser host for same-origin authorization. The legacy stateless JSON chat endpoint continues to work.

The API uses host/origin validation and host-issued browser authority cookies to bind approvals and active cancellations. Operators approve exact tool arguments on screen. The central backend dispatcher remains authoritative. Management requests are suitable for the single local OS user. A multi-user authenticated API, per-user data separation and operating-system isolation are future work. Keep the server on loopback.

## Troubleshooting and extension points

- Use `balaji doctor`, `balaji mcp list`, and `balaji mcp doctor SERVER` for dependency and connection diagnostics.
- If a registration's fingerprint changed, review the executable/endpoint again with `mcp add`, rediscover the tool and set its permission again.
- If the remote network policy denies a request, inspect the saved network mode and choose online operation only for the authorized service. Secure-keyring or TLS failures require a compatible local credential store and trusted certificate.
- Malformed schemas or wire messages, unsupported schema references/patterns, duplicate IDs and oversized responses fail closed. JSON object schemas with explicitly declared argument names are supported. Resource/prompt templates, complex OAuth flows and HTTP endpoints without TLS/bearer auth remain outside this implementation.
- A tool that returns `unverified` or `unknown` needs independent evidence before another side-effecting invocation. Inspect the execution and actual state.

Future Linux capabilities can be provided by `CapabilityProvider.tools()` and `register_provider()` using the SDK, with the following provider types and scopes.

| Extension | Registration / integration point |
| --- | --- |
| AT-SPI desktop accessibility | `accessibility` tools, `desktop.control`, observed accessibility-tree state |
| X11 / Wayland and application launch | `platform` tools with platform filters and system/desktop scopes |
| Playwright / CDP | `browser` tools, `browser.read`/`browser.write`, network scope when needed |
| Region-based vision | `vision` provider with declared memory cost and screenshot permissions |
| Global keyboard shortcuts, overlay, tray | Local entry points invoking the dispatcher and observing lifecycle events |
| Background services and wake-word activation | Caller/session-bound entry points sharing the same permissions and resource budget |
| Emergency stop | Active execution IDs and caller-bound cancellation hooks, transport close, cooperative native tokens |

These interfaces establish contracts for later phases. See [architecture diagrams](architecture.md), [security limitations](../SECURITY.md), and [measured benchmarks](benchmark-results.md).
