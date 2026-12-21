# Resource measurements and open benchmarks

## Existing measured baseline

The repository's [master implementation measurements](./benchmark-results.md) were measured on Linux x86-64, Python 3.12, with a 3.61 GiB host and an offscreen Qt platform. They report core initial RSS 36.99 MiB, warm native-registry RSS 48.61 MiB, core plus offscreen Qt RSS 84.05 MiB, and deterministic local time median/p95 of 43.967/45.638 ms. These measurements predate the continuous conversation loop and multiple configured wake models; they are not measurements of the new code's standby consumption.

The resource manager retains its 384 MiB OS reserve. An earlier full-suite run was blocked by the resource gate at 352 MiB available; the threshold was not weakened. A later full Linux regression run completed successfully (details below).

## Validation in this change

The final focused permission, voice, app-policy, wake and platform regression selection passed 25 tests in 5.42 seconds. Ruff passed for `src/balaji`, `tests` and `scripts/evaluate_wakeword.py`; mypy passed for all 70 application source files. These are test/linter/type-checker durations, not assistant latency or resource benchmarks.

The final full Linux suite passed **238 tests, with 2 skipped, in 64.52 seconds**. A preceding full-suite attempt exposed an outdated installed-application approval expectation and a transient browser resource-admission denial; the application test was updated to match the requested low-risk policy, the browser test passed in isolation, and the complete rerun passed. The reserve/admission threshold was not changed. During validation after the isolated tests and before the final full-suite rerun, `free -b` reported 860,459,008 bytes available. This memory sample is not a standby or peak-RSS benchmark.

No measured 8-hour idle CPU/RSS, microphone-wake idle consumption, per-model wake inference cost, Whisper peak, Ollama peak, physical orb frame rate, or Windows process memory is available for this change. Do not infer these from the older offscreen/core measurements.

## Reproducible next measurements

With the same isolated user account and configured but not enabled phrase models, capture process RSS/CPU for at least eight idle hours. Repeat with each phrase model independently and with the intended combination. Record initial/steady/peak RSS, CPU time, audio device state, model names/hashes, environment, and false activations per hour. Then separately measure activated transcription and generation while retaining the 384 MiB reserve. Never use user audio in benchmarks without explicit consent.
