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
  Agent --> Router[Deterministic local intents]
  Router --> Approval
  Agent --> Inference[Provider-neutral inference turn]
  API --> Inference
  Inference --> Context[Context budget and fallback]
  Inference --> Gate[Resource admission and heavy-work lock]
  Gate --> Hardware
  Inference --> Provider[Ollama provider and cancellable transport]
  Agent --> Approval[Existing approval and tool dispatch]
  Approval --> Database[(SQLite)]
  Agent --> RAG[Local retrieval]
  RAG --> Database
  Provider --> Runtime
  RAG --> Inference
  Setup --> Installer[Approved upstream archive and model downloads]
```

The package is a modular monolith. Hardware detection and the model catalog have no inference dependency. Setup owns configuration and explicit consent. Runtime discovery/provisioning and foreground lifecycle are separate from the provider-neutral inference service. Phase 2 routes terminal, web, voice and React chat through one provider abstraction and a cancellable loopback transport. The host's already running Ollama service is reused when available. Otherwise the approved foreground server is started and reaped by Balaji.

The agent, tool allowlist, SQL schema, upload API and local speech pipeline were retained from the working main branch. The selected React branch's stateless chat API is also supported. The two chat paths share local inference policy, resource estimates, cancellation and the authorization-bound fallback setting. Agent tool rounds retain their chosen model and complete tool-call history. Local read intents skip language model generation. The packaged HTML dashboard is independent of a Node runtime.

Future phases replace direct agent tool dispatch with MCP and add scoped permissions, persistent execution state, structured memory and broader background scheduling. See the [phase plan](implementation-plan.md).

Phase 2 decisions and limitations are documented in [inference engine](inference-engine.md) and [resource management](resource-management.md).
