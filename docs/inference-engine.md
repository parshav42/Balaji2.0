# Phase 2 inference engine

Balaji's application code calls the provider-neutral inference service in `src/balaji/inference.py`. A `Turn` retains the chosen model, cancellation token, fallback allowance and output/action boundary across all model calls in an agent turn. The protocol and typed requests/results are in `inference_types.py`. The Ollama adapter implements health, installed and resident model discovery, streaming generation, aggregated non-streaming generation and local embedding. The original Ollama functions delegate to the service for compatibility.

## Request lifecycle

1. The terminal, packaged dashboard, React JSON endpoint and voice path use the same inference service. Unambiguous local reads run through the intent router and existing tools.
2. A generation acquires the shared heavy-work slot, obtains the current local model inventory and resident-model information, then refreshes the hardware resource snapshot.
3. The resource manager admits a compatible installed model and context size. The context budget includes system instructions, tool schemas, current request, prior conversation, tool calls/results and response tokens. Retrieved excerpts compete for the remaining budget ahead of older history. When necessary, a passage retains its citation and a shortened prefix.
4. Ollama streams NDJSON through a direct loopback HTTP socket. The adapter validates each frame, accumulates complete assistant messages and retains structured tool calls. Thinking fields can provide model context during tool rounds but are never rendered to the user.
5. A completed tool call passes the existing approval and argument validation boundary. Duplicate mutation arguments within a turn reuse the previous result. A follow-up model call uses the same turn, with fallback disabled after any model output or action.
6. The agent commits a completed conversation turn and, where needed, its pending web approval in one SQLite transaction. Cancellation, malformed responses, incomplete streams and token-limit endings leave incomplete answers outside completed history. Explicitly approved actions that already ran remain in task or memory storage.

The React client still receives a JSON `reply` field. Its Stop action aborts the request and removes the abandoned turn from its in-memory conversation. The packaged dashboard uses the existing SSE token/tool/done/error events plus optional model notices. Terminal chat streams text and supports keyboard approval. Voice speaks a reply only after completion.

## Model preference and fallback

The configured model is preferred. Catalog models must match their reviewed manifest digest. A fallback requires prior user authorization and a smaller, installed, digest-verified catalog model. Authorize or revoke fallback using:

```bash
balaji models list
balaji models fallback qwen3:0.6b
balaji models fallback --clear
```

The list can also be inspected with `balaji models fallback`. An authorization does not download weights. At most one alternative may be attempted when the selected model is absent, cannot fit, or returns a recognized compatibility/memory failure before producing any model output or tool call. A visible notice identifies the alternative and original preference. The saved preference remains unchanged. Other failures and cancellation return directly to the user.

## Cancellation and deadlines

Press Ctrl+C during terminal generation to return to the prompt, or use Stop generation in the packaged dashboard or React client. The browser response watches the ASGI disconnect independently of the inference worker, including before the first token. The cancellation token interrupts the blocked socket with shutdown, closes the response, discards late fragments and releases the work slot. The next question is eligible immediately.

| Deadline | Default per model request |
| --- | --- |
| TCP connection | 3 seconds |
| First meaningful model event | 90 seconds |
| Idle after progress | 30 seconds |
| Total | 180 seconds |
| Model discovery | 3-second first response, 5-second total |

A deadline watcher covers stalled or trickling frames. Individual frames, aggregate response bytes and the number of tool calls per generation are bounded. Discovery and connection time are separate from model request deadlines, and the bounded agent can perform up to five model rounds. A disconnected client can confirm transport cleanup and release of Balaji resources. An independently running Ollama daemon's computation and scheduler are outside this guarantee. Balaji does not issue global model-stop commands or terminate a shared daemon.

## Recovery

| Error code | Meaning and recovery |
| --- | --- |
| service_unavailable | Start local Ollama or revisit setup. Local read commands remain available. |
| model_unavailable | Select a verified installed model or revisit setup. |
| insufficient_resources | Close applications, choose a smaller installed model or use local commands. |
| incompatible_model | Select a compatible local model. |
| context_overflow | Shorten the request or select a larger supported context. |
| invalid_response | The stream, protocol or answer was incomplete or malformed. Retry with a shorter request. |
| timeout | The connection or generation exceeded its deadline. Retry with a shorter request. |
| busy | Another Balaji generation or heavyweight workload is active. Retry once it finishes. |
| cancelled | The request was interrupted. The interactive prompt remains available. |

All inference requests use a literal loopback host and HTTP transport without environment proxies, redirects, telemetry or automatic model downloads. An existing shared Ollama daemon must be configured to disable cloud features. Official protocol and residency references are [Ollama streaming](https://docs.ollama.com/capabilities/streaming) and [Ollama local FAQ](https://docs.ollama.com/faq).

Live model correctness and actual runner cancellation remain separate hardware-dependent checks. Use the [benchmark instructions](benchmark-results.md).
