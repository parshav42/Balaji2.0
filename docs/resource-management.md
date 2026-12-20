# Phase 2 resource management

The inference engine refreshes physical RAM availability, CPU utilization, swap usage, detected GPU memory and the provider's resident models before each generation or embedding load. Hardware details are available with `balaji doctor --json` and resource status with `balaji status` or `/status`.

## Profiles

The total-RAM bands account for memory reserved by the operating system and integrated graphics. These are conservative admission limits, with smaller limits applied when actual available memory requires them.

| Nominal memory | OS reserve | Maximum context tokens | Maximum response tokens | Maximum retention for newly requested model |
| --- | --- | --- | --- | --- |
| 4 GB | 384 MiB | 2048 | 128 | 0 s |
| 8 GB | 768 MiB | 4096 | 256 | 0 s |
| 16 GB | 1280 MiB | 8192 | 512 | 120 s |
| 32 GB | 2048 MiB | 16384 | 768 | 180 s |
| 64 GB+ | 3072 MiB | 32768 | 1024 | 300 s |

The effective context cap is the smaller of the profile and saved context preference. The planner may halve the context repeatedly down to 512 tokens when necessary, provided the required messages and reply reserve still fit. The response reserve is capped at one-eighth of context (minimum 64 tokens). Missing context budget produces an actionable error instead of truncating protected user instructions or an incomplete tool sequence.

## Admission estimate

The shared estimate is 115% of installed model bytes plus 256 MiB of runtime buffers and 128 KiB per context token. The model estimate uses the installed model size, with catalog sizes used for initial recommendations. The live admission budget uses current available RAM minus the profile's OS reserve and, where detected, available discrete GPU memory. At least 128 MiB of host-side headroom is required above the reserve. Integrated/unknown GPU memory is not credited separately. Swap is displayed as a separate diagnostic and contributes zero to the budget.

Free memory already accounts for other resident processes. A matching model name, manifest digest and reported context length allow credit for part of an existing runner allocation. A changed or unknown context gets no residency credit because it may force a reload. Another application's resident model receives no credit. Retention is bounded for a newly requested model, and a currently resident shared model is requested without an explicit retention override. Balaji never calls a global model unload endpoint.

These estimates vary with model architecture, quantization, device placement, Ollama parallelism, external workloads and cache implementation. They cannot guarantee the shared daemon will use the detected GPU or that another process will not allocate memory after admission. The stricter Phase 2 request-time check takes precedence over the initial setup recommendation. Actual runner RSS and time-to-first-token measurements require the optional live benchmark.

## Heavy-work coordination

One Balaji generation, embedding or speech model workload is admitted at a time on all profiles. Competing requests receive a bounded busy error immediately, so there is no unbounded waiting queue. On Linux and other POSIX systems the application-data-directory file lock also coordinates separate Balaji processes using the same data directory. The process lock is always released on completion, cancellation and error. Other applications and Balaji instances configured with different application directories are outside this lock.

Keyword document search and local SQLite reads remain available without the model slot. Optional embeddings use the same gate; keyword retrieval remains the fallback when embeddings are temporarily unavailable. Speech processes use the gate only while the heavyweight recognition or synthesis subprocess runs.

The context estimator uses approximately one token per three UTF-8 JSON bytes plus message and tool wrapper allowances. Tokenization is model-specific, so estimates are provisional. Required system/current-turn content and complete tool-call/result groups are preserved; older complete groups and optional reference passages are selected within the remaining budget.


## Phase 3 tool resources

Native deterministic tools run with two bounded worker slots and fresh physical-memory checks for declared costs. The profile's OS reserve applies before admission. MCP connections are created lazily, capped at two live peers with one active operation per peer, and close when idle for 60 seconds. Discovery, deadlines and output sizes are bounded. Optional MCP protocol and credential libraries load on demand. Native and MCP execution remains independent of model generation; document embeddings continue to use the existing heavy-work gate when enabled. See [Phase 3 benchmark results](benchmark-results.md).
