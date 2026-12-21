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

python scripts/train_wakeword.py suno-training.csv suno.npz
python scripts/evaluate_wakeword.py suno.npz suno-heldout.csv --phrase "Suno" --threshold 0.6
```

Each CSV has `path,label` columns (`positive` or `negative`) with paths relative to that CSV. The evaluator reports false-activation negative clips and missed positive clips, plus each rate and the phrase name. Evaluate **Balaji** the same way. Also measure long continuous negative recordings and record false activations per hour; clip-level rates alone are not sufficient for enabling standby.

## Results for this checkout

- The synthetic classifier unit test passed; it compares generated sine-wave samples and is not speech accuracy evidence.
- The new independent-model detector test passed using deterministic fake scores. It verifies phrase separation and the two-consecutive-score trigger only.
- No representative user-recorded positive/negative dataset, trained phrase models, held-out human speech result, false-activation rate, or missed-activation rate is present in this checkout. Those measurements are **not available**.
- Wake remains disabled by default. Do not describe TV, background conversation, noise, or synthesized-speech rejection as verified.

Model reliability is environment-dependent. Keep manual activation and keyboard shortcuts available, and leave an unreliable phrase unconfigured.
