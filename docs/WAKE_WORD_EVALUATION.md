# Wake-word training and evaluation

## Configuration and safe defaults

Wake detection is opt-in. The default configuration has no model paths and `wake_enabled = false`. Configure a separate `.npz` or `.onnx` model path for each phrase in desktop Settings. **Hey Balaji** is the recommended primary phrase; **Balaji** and **Suno** are optional because they can occur in ordinary conversation. Existing `wake_model` and `wake_phrase` settings remain valid for one model.

Each configured model is local and is scored independently. The standby path uses the wake detector only; it does not run Whisper or Ollama. A model file existing on disk is not evidence that it is reliable.

## Build models from labeled recordings

Record speaker-disjoint training and held-out sets in varied English and Indian-accented speech, microphone distances and rooms. For every phrase, include positive clips and negative clips with near-misses, ordinary conversation, TV/background speech, silence and environmental noise. Do not use the same speaker/session in training and evaluation. Keep labels and source provenance; do not retain raw microphone audio unless the user explicitly chooses to keep the training dataset.

Use the existing local linear classifier workflow once per phrase:

```bash
python scripts/train_wakeword.py hey-balaji-training.csv hey-balaji.npz
python scripts/evaluate_wakeword.py hey-balaji.npz hey-balaji-heldout.csv --phrase "Hey Balaji" --threshold 0.6

python scripts/train_wakeword.py balaji-training.csv balaji.npz
python scripts/evaluate_wakeword.py balaji.npz balaji-heldout.csv --phrase "Balaji" --threshold 0.6

python scripts/train_wakeword.py suno-training.csv suno.npz
python scripts/evaluate_wakeword.py suno.npz suno-heldout.csv --phrase "Suno" --threshold 0.6
```

Each CSV has `path,label` columns (`positive` or `negative`) with paths relative to that CSV. The evaluator reports false-activation negative clips and missed positive clips, plus each rate and the phrase name. Also measure long continuous negative recordings and record false activations per hour; clip-level rates alone are not sufficient for enabling standby.

## Configure the evaluated subset

Run the scripts above from the extracted source archive with the installed environment active. Use 16 kHz mono PCM16 WAV clips. Supply at least two positives and two negatives per training file. The evaluator examines up to 600 seconds per clip. Include the other wake phrases as hard negatives. The NPZ path uses the base install. ONNX needs openWakeWord and its supporting assets, and the wake extra only requests it on Python 3.11 here.

Stop any active desktop instance first. Leave wake off during evaluation. Only after all three pass your held-out and long background tests, use the following command. Omit each failing or untested pair. The map replaces all previous models, clears the legacy path and disables wake and headset interruption.

```bash
balaji voice-config --wake off --barge-in-headset off
balaji voice-config --wake-map "Hey Balaji" hey-balaji.npz --wake-map "Balaji" balaji.npz --wake-map "Suno" suno.npz
balaji test-report
```

File checks do not measure accuracy. Test the combined set for cross-triggers. Record per-phrase sample counts, misses, false positive clips and false activations per hour. Only after manual validation of every configured phrase and microphone consent, run `balaji voice-config --wake on` then `balaji start`. To disable, run `balaji stop` then `balaji voice-config --wake off --barge-in-headset off`. No accuracy threshold has been approved for this release.

## Results for this checkout

- The synthetic classifier unit test passed; it compares generated sine-wave samples and is not speech accuracy evidence.
- The new independent-model detector test passed using deterministic fake scores. It verifies phrase separation and the two-consecutive-score trigger only.
- No representative user-recorded positive/negative dataset, trained phrase models, held-out human speech result, false-activation rate, or missed-activation rate is present in this checkout. Those measurements are **not available**.
- Wake remains disabled by default. Do not describe TV, background conversation, noise, or synthesized-speech rejection as verified.

Model reliability is environment-dependent. Keep manual activation and keyboard shortcuts available, and leave an unreliable phrase unconfigured.
