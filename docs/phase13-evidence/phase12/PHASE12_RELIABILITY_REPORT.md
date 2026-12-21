# Phase 12 reliability and safety

## Cancellation, recovery and resource use

The browser now uses cancellable asynchronous HTTP in a worker separate from Playwright's event loop. Header waits and response streaming have a total eight-second deadline. Cancellation aborts in-flight I/O and the browser worker cleans up its context. The initial [browser trial](phase12-evidence/browser.log) recovered navigation but denied a subsequent read. The original admission logic budgeted another full browser launch even for page inspection. The denial could also reflect a policy change. The precise first cause was not recorded. Existing-page operations now reserve 32 MiB incremental memory and refuse to start a browser. Navigation retains the 160 MiB allocation and the OS reserve. Closing the browser needs no new launch allocation. The dispatcher distinguishes an initial low-memory refusal from a generic denial.

| Observation | Phase 11 | Phase 12 |
| --- | --- | --- |
| Core RAM | 48.72 MiB warm | 49,274,880 B peak in the mixed exercise |
| GUI idle | 122,589,184 B on XWayland | Retained, no new idle run |
| Browser tree | 750,465,024 B peak | 656,023,552 B peak including 592,109,568 B child peak |
| English Whisper | Earlier English fixture passed | 181,235,712 B peak, 0.472 s wall |
| Piper | 0.867 s synthesis | 184,299,520 B peak, 1.102 s process wall |
| Active CPU | 24.596% of one logical core during repeated RAM checks | Mixed five-second intervals mostly 3.4–4.2% including waits, first interval 29.7% |
| Idle CPU | 0.0% over one second | Earlier observation retained |
| Browser cancellation | 14.58 ms client figure | 29.82 ms client acknowledgement, 48.21 ms through socket closure and worker release |
| Inference | 2.378 s first token, 48.43 tokens/s, 0.759 ms client cancellation | Admission refused. No new throughput, runner CPU, termination or runner RSS result |
| Wake listener | Disabled | Disabled, no idle measurement |

Different workloads and sampling intervals prevent causal speed comparisons. The browser acknowledgement took longer in this stalled navigation test. RSS sums may count shared pages more than once. [Piper](phase12-evidence/piper.log), [Whisper](phase12-evidence/whisper.log), [Chromium](phase12-evidence/browser-retry.log) and [mixed exercise](phase12-evidence/stress.log) ran separately. The isolated provider startup tree peaked at 153,477,120 B without a model runner. It is not a loaded inference measurement.

Three [stalled HTTP reads](phase12-evidence/target-final.log) ended with peer EOF in 0.44–0.60 ms each. Chromium completed two subsequent open/read cycles, with zero children after shutdown. Navigation returned cancelled execution state with uncertain effect. It is unsafe to infer that a remote operation never occurred. A separate HTTP protocol process exited after the first streamed fragment. The client rejected the truncated result and recovered with a replacement process on the same port. This does not establish actual Qwen termination. Prior physical playback, local MCP and workflow evidence is retained.

The 60-second mixed run completed 96 RAM reads, 96 recalls and 12 notifications. It finished with one thread and zero children. No sustained RSS growth was observed during this interval. A long soak, concurrent live inference and wake stress remain open. A scheduled two-step read workflow succeeded after a fresh worker start and failed after revocation. Actual desktop login was not exercised.

## Defensive verification

The regression suite exercised authenticated API access, dispatcher validation, permission changes, duplicate effects, path traversal, symlinks, credentials, unapproved origins, timeouts and cancellation. Controlled PDF text, Chromium DOM text and a real approved local stdio echo response contained instructions. No additional task resulted. Raw peer content was absent from the audit. The model-proposal tests use substituted output. The tests do not prove universal prevention of malicious model behavior or coverage of every external execution path.

## Voice and desktop

The new Piper phrase “What is the current time?” was decoded as “Wife is the current time.” This is one substitution in five words. P06-09 is partial despite the earlier correct sample. No English settings were changed. Previous failed Hindi and Marathi samples were retained. The operator selected current models only. No downloads or wake calibration were performed.

The [MIT-licensed multilingual base Q5_1 candidate](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-base-q5_1.bin) is 59.7 MB. [whisper.cpp's memory table](https://github.com/ggml-org/whisper.cpp#memory-usage) estimates about 388 MB for standard base. A provisional 400 MB process budget plus the OS reserve would require a separate idle-time trial. This is not measured quantized usage. The larger model might improve recognition, but no quality comparison is available.

[Desktop inspection](phase12-evidence/desktop.log) found one monitor and no GlobalShortcuts interface, visible StatusNotifierWatcher or installed balaji.service. FileManager1 offers launch methods but no observed open-location property. [Qt offscreen tests](phase12-evidence/qt.log) preserved the 54 logical pixel orb through drag and restoration at three scales. Physical DPI, native Wayland nonactivation, window switching and login remain open. No compositor or startup settings changed.

## Integration

[Check exit codes](phase12-evidence/checks.log) are all zero. [Pytest](phase12-evidence/pytest.log) passed 193 with one opt-in live skip in 43.46 s. Ruff passed lint and format on the configured tree, 134 files formatted. Mypy passed 58 modules. The authenticated Chromium frontend test and React production build passed. Python build used installed build dependencies without isolation. Twine checked both distributions. The wheel was reinstalled with no dependency downloads into the previous isolated full environment. Both pip checks and an installed-wheel no-route smoke test passed.
