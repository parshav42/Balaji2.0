# Performance on the target laptop

The laptop exposes 3,873,783,808 bytes of RAM, about 3.61 GiB, with four physical cores. The 384 MiB OS reserve remained in force. No unrelated process was stopped and swap settings were unchanged.

| Observation | Measurement |
|---|---:|
| Available RAM at isolated benchmark admission | 1,795,948,544 B |
| Swap used then | 3,697,659,904 B |
| Qwen3 0.6B first content / full eight-token response | 1.527 / 1.692 s |
| Model load / decode rate | 1.319 s / 48.74 tokens per second |
| Client cancellation / next first content | 1.00 ms / 1.531 s |
| Separate client / runner RSS maxima | 51,822,592 / 710,709,248 B |
| Simultaneous aggregate PSS peak, separate interruption run | 769,507,328 B |
| Runner PSS peak during that run | 706,894,848 B |

[Benchmark](local-acceptance/live-final.log) and [interruption trial](local-acceptance/provider-final.log) ran in loopback-only network namespaces using the existing weights. PSS summed the Python client, owned server and descendants at roughly 80 ms intervals, apportioning shared pages. Separate RSS maxima must not be added. Sampling can miss brief peaks. The runner was named llama-server, previously missed by the benchmark. Client cancellation does not prove server computation stopped immediately.

During simultaneous package installation, the browser was refused under memory pressure and the stdio connection assertion failed. Both passed on isolated [retry](local-acceptance/retry.log). The connection failure has no conclusive trace attributing it to memory. A bounded 250 ms wait handles short contention for two native workers without adding workers. Extended mixed load, human speech peak PSS and long-term leak testing remain open.
