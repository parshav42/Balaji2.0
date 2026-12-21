"""Evaluate a user-trained ONNX or NPZ model on labeled held-out 16 kHz PCM WAV clips."""

from __future__ import annotations

import argparse
import csv
import json
import wave
from pathlib import Path

from balaji.voice_session import FRAME_BYTES, FRAME_SAMPLES, WakeDetector


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("model")
    parser.add_argument("manifest", type=Path, help="CSV with columns path,label (positive or negative)")
    parser.add_argument("--phrase", choices=["Hey Balaji", "Balaji", "Suno"], default="Hey Balaji")
    parser.add_argument("--threshold", type=float, default=0.6)
    args = parser.parse_args()
    counts = {"positive": 0, "negative": 0, "missed": 0, "false_activations": 0}
    detector = WakeDetector(args.model, args.threshold, args.phrase)
    with args.manifest.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            label = row["label"]
            if label not in {"positive", "negative"}:
                raise ValueError("Use positive or negative labels")
            detector.reset()
            detected = False
            with wave.open(str(args.manifest.parent / row["path"]), "rb") as audio:
                if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (16000, 1, 2):
                    raise ValueError("Use 16 kHz, mono, PCM16 WAV")
                for _ in range(7500):
                    frame = audio.readframes(FRAME_SAMPLES)
                    if len(frame) != FRAME_BYTES:
                        break
                    detected |= detector.detected(frame)
            counts[label] += 1
            counts["missed"] += int(label == "positive" and not detected)
            counts["false_activations"] += int(label == "negative" and detected)
    if not counts["positive"] or not counts["negative"]:
        raise ValueError("Both classes must be represented in evaluation")
    print(
        json.dumps(
            {
                **counts,
                "phrase": args.phrase,
                "missed_clip_rate": counts["missed"] / counts["positive"],
                "false_activation_clip_rate": counts["false_activations"] / counts["negative"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
