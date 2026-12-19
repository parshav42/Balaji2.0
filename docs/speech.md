# Optional local voice

Phase 1 retains the Linux push-to-talk and dashboard voice pipeline. Guided provisioning, wake phrases, multilingual model selection and training are planned for Phase 6.

Use an existing whisper.cpp and FFmpeg installation if available. Build instructions and multilingual model choices are provided by [whisper.cpp](https://github.com/ggml-org/whisper.cpp). The default expects the executable at `~/whisper.cpp/build/bin/whisper-cli` and `ggml-tiny.en.bin` under its models directory.

Install Piper in the same Python environment as Balaji:

```bash
pip install '.[voice]'
```

Use `balaji config` to locate the Balaji application data folder. With your approval to download the voice, download `en_US-ljspeech-medium` into its `voices` subdirectory using Piper's [voice download command](https://github.com/OHF-Voice/piper1-gpl). That model is based on public-domain recordings according to the upstream [training lineage inventory](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md). Keep its model card with the voice files. The matching ONNX and JSON files are required.

Existing speech paths can be overridden with `BALAJI_WHISPER_BIN`, `BALAJI_WHISPER_MODEL`, `BALAJI_VOICE_DIR` and `BALAJI_PIPER_VOICE`. For Linux microphone capture, the default is ALSA; use `BALAJI_AUDIO_BACKEND=pulse` with PipeWire/PulseAudio where appropriate.

After setup, use:

```bash
balaji doctor
balaji voice --say "Hello, I am Balaji."
balaji voice --listen-only --seconds 5
balaji voice
```

`balaji web` includes browser voice conversations with silence detection and approval prompts. Raw recordings are processed in temporary directories and removed after use.
