# Physical English voice acceptance

The operator clicked Speak in a temporary test helper. It unmuted the default input for a short trial, sent the real desktop activate IPC request and restored mute. The running XWayland controller used its normal 54 px orb, capture, endpoint detection, local Whisper, permission UI, native actions, Piper and ALSA. The operator confirmed audible replies, dismissal and retained focus for all five successful scenarios. This procedure tests manual activation. It does not establish hotkey or wake reliability.

| Target | Live utterances across builds | Successful example, minimum and mean token scores | Independent evidence |
|---|---:|---|---|
| Calculator | 3 | Open calculator, .610 / .686 | io.elementary.calculator showing frame |
| Terminal | 4 | Open terminal, .921 / .960 | io.elementary.terminal showing frame |
| Brave | 9 | Open Brave, .858 / .901 and Open Brave Web Browser, .342 / .786 | Brave Browser showing frame, confirmed spoken response |
| VS Code | 1 | Open Visual Studio Code, .676 / .820 | code showing frame. Already running, fresh process creation not asserted |
| Time | 1 | What is current time, .834 / .912 | verified clock tool returned 2026-12-21 12:01 IST |

Across 18 live utterances there were six independently verified completions, two accepted Brave launches lacking window verification at the time, five repeat requests, three denials and two unresolved names. This is a troubleshooting series with deliberate repetitions and different builds. It is unsuitable for estimating release accuracy. The first four scenarios other than Brave succeeded before the final vocabulary and routing changes. All five have yet to pass together on a frozen wheel.

On 56 archived synthetic WAVs with the hint, 45 normalized strings matched exactly using lowercase letters and digits only. See [per-clip results](local-acceptance/hints.jsonl). These direct decoder results are separate from the earlier VAD experiment. Noise, multiple speakers, continuous listening and acoustic interruption remain open. The development wake model stays disabled.
