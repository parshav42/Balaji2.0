# Balaji AI architecture

```mermaid
flowchart TD
  Tray[Manual activation] --> Capture[Orb and bounded microphone capture]
  Wake[Optional independently evaluated wake models] --> Capture
  Capture --> STT[Local Whisper]
  STT --> Agent
  Agent --> Reply[Piper reply]
  Reply --> Consent{Follow-up consent and active session?}
  Consent -->|Yes| Capture
  Consent -->|No or timeout| Idle[Hidden orb and idle]
  Idle -. only when enabled .-> Wake
  Capture --> OS[Linux or experimental Windows adapter]
  OS --> Audio[Audio devices and desktop integration]
  CLI[CLI and terminal] --> Agent[Bounded agent]
  React[React dashboard] --> API[Loopback FastAPI]
  Web[Packaged dashboard and voice] --> API
  API --> Agent
  PublicMCP[Balaji public stdio MCP server] --> Dispatch
  Agent --> Intents[Deterministic intents]
  Intents --> Dispatch[Capability selection and authorization]
  Agent --> Inference[Provider-neutral local inference]
  Inference --> Context[Context budgeting and fallback]
  Inference --> Gate[Phase 2 resource admission]
  Gate --> Hardware[Physical resource profile]
  Inference --> Ollama[Loopback Ollama]
  Agent --> Dispatch
  Dispatch --> Registry[Native and discovered MCP registry]
  Dispatch --> Permissions[Scoped grants and one-use approvals]
  Permissions --> DB[(SQLite)]
  Dispatch --> Execution[Execution state machine and cancellation]
  Gate --> Execution
  Execution --> Native[Native sync and async handlers]
  Execution --> Client[Official MCP ClientSession]
  Client --> Stdio[Approved local stdio process]
  Client --> HTTPS[Approved Streamable HTTPS endpoint]
  Native --> DB
  Native --> RAG[Approved local document retrieval]
  RAG --> DB
  RAG --> Inference
  Execution --> Verify[Output validation and observable verification]
  Verify --> DB
  Execution --> Audit[Metadata-only events and audit history]
  Audit --> DB
  API --> Audit
  CLI --> Audit
  Registry -. future SDK providers .-> Linux[AT-SPI / X11 / Wayland / browser / vision]
```

Balaji is a modular Python monolith with local-first storage and a provider-neutral inference engine. Phase 3 adds one shared inventory (`balaji.mcp.sdk.inventory`) and one execution entry point (`balaji.mcp.dispatcher.invoke`) for registered capabilities. The existing terminal, API, React and voice entry points use those components. The original stateless JSON API remains supported for existing clients. The packaged HTML dashboard runs without Node.

The capability router prioritizes deterministic commands, native tools, and approved direct APIs or MCP services. Provider kinds reserve positions for browser, accessibility, platform and vision adapters. Policy and resource checks determine eligibility before execution. Native date/time, task, memory and document commands operate without Ollama. The bounded model agent selects relevant schemas, validates every proposed invocation, and cannot grant itself permissions.

The permission engine binds decisions to a namespaced tool ID, verified definition fingerprint, permission revision, caller/session, destination and exact argument digest. An atomic SQLite claim consumes an approval before dispatch. Remote tools require operator-approved registration, online mode, secure credentials and individual confirmation. The private first-party MCP transport validates one-use dispatch bindings and connection-specific signatures. Public stdio exports are restricted to the operator's allowlist and central permissions.

## Observe, act and verify

```mermaid
sequenceDiagram
  actor User
  participant Entry as CLI / dashboard / MCP
  participant Router as Capability router
  participant Policy as Permission engine
  participant SQL as SQLite
  participant Exec as Execution lifecycle
  participant Tool as Native handler / MCP client
  User->>Entry: Request capability
  Entry->>Router: Intent or exact tool proposal
  Router->>Exec: REQUESTED → VALIDATING
  Exec->>Policy: AUTHORIZING (schema, scope, resource and network checks)
  alt Confirmation required
    Policy->>SQL: Persist bound approval and execution ID
    Policy-->>User: Exact arguments and destination
    User->>Policy: Approve or deny
    Policy->>SQL: Atomically claim approval
  end
  Policy-->>Exec: APPROVED or DENIED
  Exec->>Tool: EXECUTING (bounded work, cancellation)
  Tool-->>Exec: Observed structured result
  Exec->>Exec: VERIFYING (output schema and evidence)
  Exec->>SQL: Record completed / failed / timed out / cancelled / unverified
  Exec-->>Entry: Result, verification and execution ID
  Entry-->>User: Actual outcome
```

Execution events are persisted in order. CLI tool runs emit JSON progress, and dashboards retrieve live state and audit history. Native mutations verify persisted task/memory records. External MCP success indicates a successful protocol result, with an unverified outcome when independent evidence is unavailable. An interrupted side effect may have completed and is never automatically replayed.

## Linux extensions

The `CapabilityProvider` protocol and `register_provider()` accept trusted SDK definitions without modifying the agent. Future Linux adapters can register scoped tools for AT-SPI accessibility, X11 and Wayland, application launching, browser/CDP or Playwright and optional vision. Tray, overlay, wake word, global shortcuts and background services can use the same dispatch and cancellation APIs as entry points. The provider hierarchy and post-action observation are inspired by the platform-independent concepts in the [reference Vani plan](https://github.com/codeforstartups/enterprise-ai-agentic-projects/blob/development/windows-voice-agent/PLAN.md).

Further reading includes the [Phase 3 developer and operator guide](phase3-tools.md), [Phase 2 inference engine](inference-engine.md), [resource management](resource-management.md), [implementation plan](implementation-plan.md), and [security policy](../SECURITY.md).

## Master desktop architecture

The native PySide6 orb runs a lightweight graphical process hosting the same `agent` and `dispatcher` core used by terminal and web. Voice activation, global shortcuts and a same-UID private Unix socket feed that controller. The orb stays hidden while idle and uses a compact deferred approval interaction. The persistent scheduler claims occurrences in SQLite, runs reviewed declarative workflows through the dispatcher and avoids replay of uncertain work. Browser, document, Linux and memory providers register with the same native inventory. The secondary localhost dashboard requires a private operator token by default. See [master architecture diagram and report](MASTER_IMPLEMENTATION_REPORT.md) and [native desktop instructions](desktop-assistant.md).
