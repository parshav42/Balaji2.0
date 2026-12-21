# Phase 13 resource measurements

The [host snapshot](phase13-evidence/hardware.log) shows 3,873,783,808 bytes of physical RAM, four physical cores and eight logical cores. Swap was almost full. No unrelated app was stopped. No system memory or desktop settings were changed.

| Component | Observed bytes | Scope |
|---|---:|---|
| Core | 49,274,880 | Retained [Phase 12 mixed peak](phase12-evidence/stress.log) |
| Qt idle | 120,008,704 | XWayland controller immediately before activation |
| Whisper | 182,091,776 | Highest desktop fixture decode RSS |
| Piper and playback children | 244,944,896 | Technical speech and interrupt/recovery harness child peak |
| XWayland turn | 367,882,240 | Controller and children sampled together during a clock turn |
| Offscreen voice sequence | 585,064,448 | Multiple local tool turns including PDF and spreadsheet requests |
| Chromium tree | 638,480,384 | Browser exercise including 572,653,568 B child peak |
| Ollama server | 33,906,688 | Isolated server process peak before generation |
| Ollama startup children | 81,641,472 | All descendants during discovery. No admitted generation |
| Ollama test tree | 169,517,056 | Including the client and harness |
| Loaded runner | Unavailable | Admission refused before loading |
| Wake listener | Disabled | No measurement |

Peaks are sampled RSS sums with potential shared-page double counting. Independent runs cannot be added together. The largest measured process tree was the [Chromium fixture](phase13-evidence/browser.log). The [XWayland fixture](phase13-evidence/orb-xcb.log) completed a manual clock turn in 3.287 seconds including dismissal, using file-backed input and output. [Offscreen evidence](phase13-evidence/orb-offscreen.log) includes synthetic approvals. The technical phrase took 1.078 s through file playback. Median warm synthesis was 69 ms across the batch generator. The batch holds one voice in memory, unlike normal per-turn Piper operation. No persistent TTS server was added.

## Execution order and admission

Capture closes its process before decoding. The raw buffer is released after WAV creation. Whisper exits before routing. Deterministic tools bypass generation. Existing shared workload exclusion protects recognition, inference and synthesis. Replies use a separate Piper process which exits before playback. The browser retains a session until close or its existing idle cleanup. No forced cleanup of user applications or external model sessions occurs.

For a new 4 GB profile request the planner budgets the full conversation, schemas, evidence and output first. It now reduces a larger selected context to 1,024 only when all selected content and reserved output fit. This saves 128 MiB in the estimator versus 2,048. Shared resident allocation and retention are preserved. Existing admission can select 512 for constrained requests. Output remains bounded at up to 128 tokens. A new request on this profile uses at most four CPU threads. The [Ollama API](https://github.com/ollama/ollama/blob/main/api/types.go) exposes num_thread. The owned runtime keeps one loaded model, parallelism one and a queue of one, consistent with [Ollama resource controls](https://docs.ollama.com/faq). Qwen3 thinking is off and new 4 GB loads use zero keep-alive. No new throughput improvement is claimed.

[Live probe](phase13-evidence/live.log) identified installed Qwen3 0.6B GGUF Q4_K_M. The two attempts had about 1.01 GiB available and 4,004,110,336 swap bytes in use. The smallest 512-token estimate including the 384 MiB OS reserve is about 1,277 MiB. Generation was refused. The isolated server restarted and a local clock request continued working. The earlier 2.378 s first token and 48.43 tokens/s remain historical only. Actual model cancellation, loaded runner RSS, generation recovery and planning await safe admission. No network fallback was used.
