"""Small local wake classifier using fixed log-mel features and a linear model.

Training requires user-labeled audio. NumPy is loaded only when this backend runs.
"""

from __future__ import annotations

import math
import wave
from collections import deque
from pathlib import Path

WINDOW = 25600  # 1.6 seconds at 16 kHz
DIMENSIONS = 32 * 24


def features(samples):
    import numpy as np

    samples = np.asarray(samples, dtype=np.float32)[-WINDOW:] / 32768
    samples = np.pad(samples, (WINDOW - len(samples), 0))
    frames = np.lib.stride_tricks.sliding_window_view(samples, 400)[::160]
    spectrum = np.abs(np.fft.rfft(frames * np.hanning(400), n=512, axis=1)) ** 2
    freqs = np.fft.rfftfreq(512, 1 / 16000)
    mel = 2595 * np.log10(1 + freqs / 700)
    bands = np.linspace(2595 * math.log10(1 + 80 / 700), 2595 * math.log10(1 + 7600 / 700), 26)
    filters = np.maximum(
        0,
        np.minimum(
            (mel[:, None] - bands[:-2]) / (bands[1:-1] - bands[:-2]),
            (bands[2:] - mel[:, None]) / (bands[2:] - bands[1:-1]),
        ),
    )
    values = np.log1p(spectrum @ filters)
    pooled = np.asarray([chunk.mean(axis=0) for chunk in np.array_split(values, 32)])
    return ((pooled - pooled.mean()) / max(0.1, pooled.std())).reshape(-1).astype(np.float32)


def read_wav(path: Path):
    import numpy as np

    with wave.open(str(path), "rb") as audio:
        if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (
            16000,
            1,
            2,
        ) or audio.getnframes() > WINDOW * 3:
            raise ValueError("Use short 16 kHz mono PCM16 wake clips")
        return np.frombuffer(audio.readframes(audio.getnframes()), dtype=np.int16)


def train(samples, labels, path: Path) -> None:
    import numpy as np

    x = np.stack([features(sample) for sample in samples])
    y = np.asarray(labels, dtype=np.float32)
    if len(y) < 4 or not np.any(y == 0) or not np.any(y == 1):
        raise ValueError("Supply at least two positive and two negative examples")
    if len(x) != len(y):
        raise ValueError("Label count mismatch")
    weights = np.zeros(DIMENSIONS, dtype=np.float32)
    bias = 0.0
    # Full-batch regularized logistic regression; deterministic, no extra ML runtime.
    for _ in range(300):
        score = np.clip(x @ weights + bias, -30, 30)
        probability = 1 / (1 + np.exp(-score))
        error = probability - y
        weights -= 0.05 * (x.T @ error / len(y) + 0.01 * weights)
        bias -= 0.05 * float(error.mean())
    with path.open("xb") as handle:
        np.savez_compressed(handle, weights=weights, bias=np.asarray(bias, dtype=np.float32), version=np.asarray(1))


class LinearWake:
    def __init__(self, path: Path):
        import numpy as np

        if path.stat().st_size > 1024 * 1024:
            raise ValueError("Wake model exceeds size limit")
        with np.load(path, allow_pickle=False) as model:
            self.weights = model["weights"].astype(np.float32)
            self.bias = float(model["bias"])
            if (
                self.weights.shape != (DIMENSIONS,)
                or not np.isfinite(self.weights).all()
                or not math.isfinite(self.bias)
            ):
                raise ValueError("Invalid local wake classifier")
        self.frames: deque[bytes] = deque(maxlen=20)

    def reset(self) -> None:
        self.frames.clear()

    def predict(self, samples) -> dict:
        import numpy as np

        self.frames.append(samples.tobytes())
        if len(self.frames) < 10:
            return {"wake": 0.0}
        features_value = features(np.frombuffer(b"".join(self.frames), dtype=np.int16))
        score = float(np.clip(features_value @ self.weights + self.bias, -30, 30))
        return {"wake": 1 / (1 + math.exp(-score))}
