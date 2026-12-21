"""Short-lived CPU recognizer for installations without a separate whisper-cli."""

import argparse
import json
from pathlib import Path


def main() -> None:
    import _pywhispercpp as api  # type: ignore[import-not-found]
    from pywhispercpp.model import Model

    parser = argparse.ArgumentParser()
    parser.add_argument("-m", type=Path, required=True)
    parser.add_argument("-f", type=Path, required=True)
    parser.add_argument("-of", required=True)
    parser.add_argument("-l", required=True)
    parser.add_argument("--prompt")
    args = parser.parse_args()
    # Never give the binding a model alias that could trigger an implicit download.
    if not args.m.is_file() or not args.f.is_file():
        parser.error("Expected local Whisper model and audio files")
    params = {"initial_prompt": args.prompt} if args.prompt else {}
    model = Model(
        str(args.m.resolve(strict=True)),
        language=args.l,
        n_threads=2,
        print_progress=False,
        print_realtime=False,
        **params,
    )
    segments = model.transcribe(str(args.f))
    ctx = model._ctx  # type: ignore[attr-defined]  # Pinned binding exposes native token scores here.
    result = []
    for i, segment in enumerate(segments):
        tokens = []
        for j in range(api.whisper_full_n_tokens(ctx, i)):
            if api.whisper_full_get_token_id(ctx, i, j) >= api.whisper_token_eot(ctx):
                continue
            token = api.whisper_full_get_token_text(ctx, i, j)
            tokens.append({"text": token, "p": api.whisper_full_get_token_p(ctx, i, j)})
        result.append({"text": segment.text, "tokens": tokens})
    Path(args.of + ".json").write_text(json.dumps({"transcription": result}), encoding="utf-8")
    Path(args.of + ".txt").write_text(" ".join(s.text for s in segments), encoding="utf-8")


if __name__ == "__main__":
    main()
