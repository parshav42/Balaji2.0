# BALAJI AI cross-platform architecture

## Status

The shared platform-service boundary and initial Windows adapters are implemented in this working tree. Linux remains the only platform with prior runtime acceptance. Windows is experimental and **not verified**: no Windows host, physical audio devices, desktop session, or Windows CI result was available during this work. Do not interpret adapter unit tests run on Linux as Windows acceptance.

![Static cross-platform architecture diagram](./assets/balaji-cross-platform-architecture.png)

## Runtime shape

```text
CLI / local dashboard / PySide6 orb
                 |
       shared BALAJI AI core
  intent routing, model, tools, grants,
  approvals, cancellation, audit, SQLite
                 |
       platform service contracts
 paths · audio · process · desktop · apps · shortcuts · notifications · services
            /                         \
      Linux adapter                Windows adapter
```

The core selects an adapter using the host OS. Shared policy, model routing, MCP, memory, RAG, scheduling, and document workflows remain in the existing application; OS integration is registered through platform-specific capability modules. Unsupported operating systems receive explicit unsupported capabilities rather than Linux fallbacks.

### Linux adapter

The Linux adapter keeps the existing behavior: XDG paths, ALSA/PulseAudio recording and playback, `arecord`/`aplay`, X11/Wayland shortcuts and AT-SPI tools, `xdg-open`, `notify-send`, systemd user units, and Unix-domain IPC. A shared cross-process lock now uses `flock` on POSIX.

### Windows adapter

Implemented in this change:

- Per-user data paths under `LOCALAPPDATA`, with `BALAJI_HOME` override preserved.
- `sounddevice` device discovery, 16 kHz mono recording, bounded streaming microphone frames, device selection, and WAV playback. The implementation uses the installed PortAudio backend; WASAPI selection and physical device behavior are not yet verified.
- Windows UI Automation tools through `pywinauto`, gated by the existing approval/permission dispatch.
- Start Menu application discovery and exact shortcut/alias launching.
- Global shortcuts through `RegisterHotKey`, with modifier validation and conflict reporting.
- User-scoped local IPC via Qt local sockets and Task Scheduler registration with `/RL LIMITED`.
- Windows-specific platform markers for `sounddevice` and `pywinauto`.
- A same-user file lock using `msvcrt` for shared inference work and scheduling.

Partial or not implemented:

- Clipboard access, native Windows notification toasts, automatic Ollama installation, Task Scheduler crash-restart policy, and a tested Windows overlay lifecycle remain incomplete.
- The orb's multi-monitor/DPI behavior, focus behavior, cancellation under real audio load, and physical microphone/speaker selection require Windows acceptance.
- Setup can detect an existing Ollama executable in common install locations and reports manual installation when missing. It does not execute an unverified installer.
- Windows browser automation is not accepted as verified. Browser discovery and profile behavior require an actual Windows run.

## Audio data flow

The shared voice pipeline consumes mono signed 16-bit PCM at 16 kHz. Linux streams the existing audio utility output. Windows streams `sounddevice.RawInputStream` callback frames into a bounded queue and drops the oldest frame if a consumer falls behind. Fixed-duration recording writes a standard PCM WAV; local WAV-to-Whisper conversion is performed without FFmpeg for supported PCM input. Other audio formats still require FFmpeg. Piper synthesis remains local; Windows playback reads the generated WAV and sends PCM to the selected output device.

Cancellation is connected to the active Windows PortAudio stream/playback stop operation. Physical device behavior, stream stability, and end-to-end voice accuracy are not verified.

## Data and privacy

Settings, SQLite data, logs, models, and voice assets use the platform data directory. Windows defaults to `%LOCALAPPDATA%\\balaji-ai`; Linux retains XDG data paths. Inference still targets local Ollama. Setup downloads require approval and checksum verification where the existing provisioning flow provides it. Remote MCP remains opt-in. The application is not an OS sandbox, and local SQLite data is plaintext.

## Dependency and packaging decisions

There remains one package, `balaji-ai`. Native dependencies are selected with PEP 508 markers: X11/DBus libraries are Linux-only; `sounddevice` and `pywinauto` are Windows-only. No platform-specific source project or mandatory hosted API was added. Windows wheel installation, fresh-environment setup, and installed-package resource discovery still need CI/runtime validation.

## Reference implementation review

The requested [Windows voice-agent repository](https://github.com/codeforstartups/enterprise-ai-agentic-projects/tree/development/windows-voice-agent) was reviewed as an architectural reference. No code was copied: a repository-root license was not available during the review, and its README's default Gemini integration is not suitable for BALAJI AI's offline-first dependency policy.

## Migration matrix

| Existing Linux-specific area | Adapter boundary | Windows state |
|---|---|---|
| XDG paths and config | `FilesystemPaths` | `LOCALAPPDATA` implementation; unit-tested on Linux |
| ALSA/PulseAudio device discovery | `AudioAdapter` | `sounddevice` discovery; runtime unverified |
| `arecord` capture and `select`/pipe stream | `AudioAdapter.microphone` / `record` | bounded callback stream and WAV capture; runtime unverified |
| `aplay` playback | `AudioAdapter.play` | WAV playback through `sounddevice`; runtime unverified |
| AT-SPI/X11/Wayland desktop controls | `DesktopAutomationAdapter` + capability provider | approval-gated UIA implementation; runtime unverified |
| XDG `.desktop` application launch | `ApplicationLauncher` and native tools | Start Menu shortcuts and allowlisted aliases; runtime unverified |
| X11/Wayland global shortcuts | `GlobalShortcuts` | `RegisterHotKey`; parser tested, OS registration unverified |
| `notify-send` / tray notifications | `Notifications` | Qt tray only; background toast notifications incomplete |
| `xdg-open` and subprocess lifecycle | `ProcessManagement` / `ApplicationLauncher` | user-level process launching; runtime unverified |
| systemd and autostart entries | `BackgroundServices` | Task Scheduler, limited run level; crash recovery incomplete |
| `AF_UNIX`, `SO_PEERCRED`, `fcntl` desktop IPC | `desktop_ipc` platform dispatch | user-scoped Qt local socket; subprocess round trip tested on Linux |
| `flock` inference/scheduler locks | shared file lock | `msvcrt` implementation; Windows runtime unverified |
| Linux Ollama archive provisioning | existing provisioner | manual official installer only; no verified Windows installer flow |
