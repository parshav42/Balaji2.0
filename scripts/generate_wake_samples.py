"""Build reproducible synthetic wake-word training/evaluation clips for development only."""

from __future__ import annotations

import argparse
import csv
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

NEGATIVE_PHRASES = (
    "Hey Bali",
    "Hey buddy",
    "Hello Balaji",
    "Balaji",
    "Hey Valerie",
    "Tell me the time",
    "Good morning",
    "What is my next task",
)


def generate(root: Path) -> None:
    rng = np.random.default_rng(1120)
    root.mkdir(parents=True, exist_ok=False)
    groups = {
        "training": ("en-us+m1", "en-us+m3", "en-gb+f2", "en-gb+m4", "en-in+f3"),
        "heldout": ("en-us+f4", "en-gb+m2", "en-in+m5"),
    }
    with tempfile.TemporaryDirectory(prefix="balaji-synthetic-wake-") as tmp:
        raw = Path(tmp) / "raw.wav"
        converted = Path(tmp) / "converted.wav"
        for split, voices in groups.items():
            folder = root / split
            folder.mkdir()
            records = []
            for voice in voices:
                for phrase in ("Hey Balaji", *NEGATIVE_PHRASES):
                    for _ in range(8 if phrase == "Hey Balaji" else 1):
                        subprocess.run(
                            [
                                "espeak",
                                "-v",
                                voice,
                                "-s",
                                str(rng.integers(145, 195)),
                                "-p",
                                str(rng.integers(35, 66)),
                                "-w",
                                str(raw),
                                phrase,
                            ],
                            check=True,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
                        subprocess.run(
                            ["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-ar", "16000", "-ac", "1", str(converted)],
                            check=True,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
                        with wave.open(str(converted), "rb") as source:
                            pcm = np.frombuffer(source.readframes(source.getnframes()), dtype=np.int16).astype(
                                np.float32
                            )
                        nonzero = np.flatnonzero(np.abs(pcm) > 100)
                        if len(nonzero):
                            pcm = pcm[nonzero[0] : nonzero[-1] + 1]
                        pcm = pcm[-22400:] * rng.uniform(0.5, 1.0)
                        tail = int(rng.integers(800, 2400))
                        pcm = np.pad(pcm, (max(0, 25600 - len(pcm) - tail), tail))[-25600:]
                        pcm += rng.normal(0, rng.uniform(0, 140), len(pcm))
                        path = folder / f"clip-{len(records):04d}.wav"
                        with wave.open(str(path), "wb") as dest:
                            dest.setnchannels(1)
                            dest.setsampwidth(2)
                            dest.setframerate(16000)
                            dest.writeframes(np.clip(pcm, -32768, 32767).astype(np.int16).tobytes())
                        records.append((path.name, "positive" if phrase == "Hey Balaji" else "negative"))
            with (folder / "manifest.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["path", "label"])
                writer.writerows(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    generate(parser.parse_args().output)
