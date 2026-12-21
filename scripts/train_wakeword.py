"""Train Balaji's small local wake classifier from labeled user recordings."""

import argparse
import csv
from pathlib import Path

from balaji.wake_model import read_wav, train


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path, help="CSV: path,label (positive or negative)")
    parser.add_argument("output", type=Path, help="New .npz output model")
    args = parser.parse_args()
    if args.output.suffix != ".npz":
        raise ValueError("Choose an .npz model file")
    samples, labels = [], []
    with args.manifest.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["label"] not in {"positive", "negative"}:
                raise ValueError("Use positive or negative labels")
            samples.append(read_wav(args.manifest.parent / row["path"]))
            labels.append(int(row["label"] == "positive"))
            if len(samples) > 4000:
                raise ValueError("Use at most 4000 clips per low-resource training run")
    if labels.count(1) < 2 or labels.count(0) < 2:
        raise ValueError("Both classes need multiple examples")
    train(samples, labels, args.output)
    print(f"Trained {args.output}. Evaluate on separately held-out real speech before enabling it.")


if __name__ == "__main__":
    main()
