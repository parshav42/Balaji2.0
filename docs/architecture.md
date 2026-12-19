# Balaji AI architecture

```mermaid
flowchart TD
  CLI[Balaji CLI] --> Setup[Guided setup and diagnostics]
  Setup --> Hardware[Hardware and model catalog]
  Setup --> Settings[(Private settings)]
  Setup --> Runtime[Local Ollama lifecycle]
  CLI --> Terminal[Terminal chat and voice]
  CLI --> API[Local FastAPI dashboard]
  React[React client] --> API
  Terminal --> Agent[Bounded agent]
  API --> Agent
  Agent --> Inference[Loopback Ollama client]
  Agent --> Approval[Existing approval and tool dispatch]
  Approval --> Database[(SQLite)]
  Agent --> RAG[Local retrieval]
  RAG --> Database
  Inference --> Runtime
  Setup --> Installer[Approved upstream archive and model downloads]
```

The package is a modular monolith. Hardware detection and the model catalog have no inference dependency. Setup owns configuration and explicit consent. Runtime discovery and lifecycle are separate from the existing inference client. The host's already running Ollama service is reused when available. Otherwise the approved foreground server is started and reaped by Balaji.

The agent, tool allowlist, SQL schema, upload API and local speech pipeline were retained from the working main branch. The selected React branch's stateless chat API is also supported. The two chat paths share local Ollama settings. The packaged HTML dashboard is independent of a Node runtime.

Future phases replace direct agent tool dispatch with MCP and add scoped permissions, persistent execution state, structured memory and resource-aware scheduling. See the [phase plan](implementation-plan.md).
