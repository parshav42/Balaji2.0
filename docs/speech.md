# Optional local voice

Balaji retains the Linux push-to-talk and dashboard voice pipeline and supports configurable local speech, hands-free wake detection and custom wake-model training. The hands-free setup below requires a trained model and suitable speech weights.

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

For one-turn-at-a-time physical microphone testing with the full desktop capture, VAD, Whisper, routing and speech pipeline, run `balaji voice --debug` in a graphical-session terminal. Press Enter before each command and `q` to quit. Diagnostics print the selected input, live audio levels, transcription, confidence gate, tool arguments, execution result and spoken answer. Debug mode does not save raw audio; temporary capture files are removed after the turn. Explicit application launches and local time/system reads use deterministic routing without model planning. Existing application permissions and approval prompts still apply.

## Phase 6 hands-free mode

Install optional voice and wake extras with `pip install '.[voice,wake]'`. Configure an existing multilingual whisper.cpp model with `BALAJI_WHISPER_MODEL`. Select `balaji voice-config --language en` (or `hi`, `mr`, `auto` with multilingual weights), `--microphone DEVICE`, `--voice VOICE_NAME`, and `--speed 1.0`. `balaji voice --listen-only` remains a direct microphone diagnostic. Use `balaji voice-config --wake-model /absolute/path/hey_balaji.onnx --phrase 'Hey Balaji' --wake on` only after training and evaluating the model. Then use `balaji voice --hands-free`. The capture loop uses bounded PCM16 16 kHz frames, adaptive amplitude-based VAD and silence cutoff. An opted-in headset mode `--barge-in-headset on` listens for the wake phrase during speech to stop playback and listen again. By default microphone capture pauses during TTS to prevent self-triggering. Manual cancellation remains available.

### Training and evaluation

Balaji has no bundled pretrained custom wake word. Train your own openWakeWord ONNX model using the upstream [custom model training workflow](https://github.com/dscripka/openWakeWord#training-new-models). Pin the upstream source revision and training environment, set the target phrase to `hey balaji` in the published training configuration, generate or record positive examples, and supply separate negative speech/background-noise examples. Include near-miss phrases such as “hey Bali” and ordinary conversation. Use speaker-disjoint training and held-out evaluation recordings, with varied microphone distance and room noise. Follow the upstream training configuration and CLI for augmentation, feature extraction, training and ONNX export; retain the feature models required by inference. Review model and data licenses before distribution. Install the resulting ONNX model in a private local directory. OpenWakeWord feature model files must also be installed according to its upstream offline setup instructions before enabling wake detection. No model is downloaded during activation.

Create a CSV with `path,label` columns (`positive` or `negative`, paths relative to the CSV) for held-out PCM16 mono 16 kHz WAV files. Run `python scripts/evaluate_wakeword.py /path/to/hey_balaji.onnx /path/to/heldout.csv --threshold 0.6`. The script reports false activations per negative clip and missed positives. Also test continuous background hours for false accepts per hour and record actual microphone results. The current machine has the English Whisper weights; multilingual weights, custom wake data/model, a Piper voice and physical-device acceptance remain user/environment-specific.

### Python 3.12 compatible local wake training

The upstream openWakeWord 0.6.0 Linux wheel declares `tflite-runtime`, which did not resolve on the tested Python 3.12 host. The `wake` extra installs openWakeWord on Python 3.11 and NumPy for the independent lightweight log-mel linear classifier on both supported Python versions. Record positive and negative examples with 16 kHz mono PCM16 audio, each around 1.6 seconds with the phrase near the end, including varied positions and noise. Use hundreds of balanced clips from separate recording sessions where practical. Then run:

```bash
python scripts/train_wakeword.py training.csv hey_balaji.npz
python scripts/evaluate_wakeword.py hey_balaji.npz heldout.csv --threshold 0.6
balaji voice-config --wake-model /absolute/path/hey_balaji.npz --wake on
```

This deterministic training workflow uses only local recordings and small fixed log-mel features. Its accuracy depends on the training and evaluation recordings. Do not rely on a classifier until measured false activation and missed activation rates meet your needs.
