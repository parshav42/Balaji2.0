# Phase 13 English speech evaluation

**Default retained** — installed Whisper tiny.en with explicit English decoding, plus en_US-ljspeech-medium Piper. No weights downloaded or replaced. The Q5_1 comparison was generated locally using whisper-quantize on a copy of existing English weights.

## Corpus and scoring

The [56 WAV files and references](phase13-evidence/english-synthetic.zip) are synthetic. A single US Piper voice produced everyday questions, short commands, apps, dates, numbers, place names, programming terms, filenames, ambiguity and longer questions. Nine clips have seeded additive Gaussian noise with standard deviation 180 PCM units. The [tab-separated labels](phase13-evidence/commands.tsv) align with filenames starting at zero. No authorized Indian English human corpus or local Indian English voice was available. Indian vocabulary spoken by a US synthesizer cannot establish accent support.

The same clips were decoded sequentially. WER and CER use corpus-level Levenshtein edits divided by 304 reference words and 1,312 reference characters respectively. Normalization lowercases and extracts runs of ASCII letters or digits. CER joins those runs without spaces. Number words and digits remain distinct. Exact match requires the same normalized word sequence. Latency includes CLI startup and model loading, excludes microphone wait and synthesis, and was sampled with RSS about every 12 ms. No statistical significance claim is made.

| Configuration | Exact | WER | CER | Median / p95 | Peak RSS |
|---|---|---|---|---|---|
| [tiny.en, direct](phase13-evidence/tiny.jsonl) | 44/56 | 5.59% | 4.12% | 587 / 849 ms | 173.2 MiB |
| [tiny.en Q5_1, direct](phase13-evidence/q5.jsonl) | 46/56 | 5.26% | 4.19% | 734 / 1,099 ms | 131.4 MiB |
| [tiny.en, 200 ms leading and 400 ms trailing silence](phase13-evidence/pad.jsonl) | 45/56 | 5.26% | 4.34% | 655 / 929 ms | 173.3 MiB |
| [tiny.en, desktop VAD and token metadata](phase13-evidence/capture.jsonl) | 45/56 | 5.59% | 4.57% | 606 / 725 ms | 173.7 MiB |

The [nine noisy clips](phase13-evidence/metrics.log) incurred 4/57 word errors after capture and 5/57 with Q5_1 direct. Q5_1 saved about 42 MiB but took longer and made one more noisy word error than the direct original. The difference in overall WER was one edit. Retaining the original favors latency and avoids replacing a working model on limited evidence.

## Other English candidates

The MIT-licensed [ggml-base.en.bin](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-base.en.bin) is 148 MB. [ggml-base.en-q5_1.bin](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-base.en-q5_1.bin) is 59.7 MB, also MIT. The [whisper.cpp model table](https://github.com/ggml-org/whisper.cpp#memory-usage) gives about 388 MB RAM for standard base. Plan approximately 400 MB working space for either trial until the quantized peak is measured, plus the OS reserve. Both may help with difficult names, with unknown local accuracy and latency. Neither is installed as usable English weights. The local for-tests file is a stub. The operator chose current models only, so no additional download was requested or made.

## Failure analysis and safeguards

[The earlier audio](phase13-evidence/prior.log) consistently produced “Wife is the current time” under ordinary decoding, greedy search, added silence, reduced gain and Q5_1. The first lexical token scored 0.461 on the original. The newly synthesized reference decoded correctly. The failure exists before desktop segmentation. Evidence points to a clip-dependent recognition error but cannot separate the voice realization from the recognizer. An [extra padding retry](phase13-evidence/retry-study.log) also increased confidence in an incorrect application command. Automatic retry was therefore omitted.

Capture uses 16 kHz mono PCM16, 80 ms frames, five-frame pre-roll, two-frame onset and ten quiet frames for endpoint detection. After segmentation, quiet audio receives at most 2x gain up to a target peak of 8,192. Loud audio is left alone. This cannot restore input that is already clipped. No aggressive spectral filtering was introduced. The microphone closes before decoding. Unusable confidence metadata or uncertain speech requests a repeat without sending the text to the agent. The gate uses lexical token scores, with more permissive treatment for exact public system/time reads and cancellation. Scores are heuristics, not calibrated probabilities. Review all proposed arguments, especially names and numbers. The initial_gate field records the earlier experiment and accepted records the final policy. See the [routing report](PHASE13_INTELLIGENCE_EVALUATION.md).

## Playback

[Offline Piper and ALSA file output](phase13-evidence/tts.log) exercised Visual Studio Code, Python, PDF, numbers and a date. Synthesis cancellation took 55.08 ms, recovery produced 451,984 PCM bytes, and no children remained. The sink setting was 1.00 before and after. Output reached full scale. No change was made to system gain. The earlier physically audible Piper sample remains valid for that sample only. New pronunciation, loudness comfort, clipping perception and human interruption are pending.

## Human acceptance procedure

Use the graphical login and existing English settings. Verify wake remains off. Run `balaji voice --listen-only --seconds 8` for one reference at a time. Use the numbered reference list above with Indian English speakers in quiet and ordinary room noise. Include natural variations of names, dates, acronyms and filenames. Record speaker/session labels, reference, actual transcript, refusals and latency separately with consent. Keep refusals in the denominator. Repeat the 15 manual scenarios in a scratch workspace with a focused editor and real speakers. Verify every argument before approval, compare actual files and reminder history, listen for distortion, cancel a long turn with `balaji stop-task`, and confirm the next turn succeeds. No wake recording is required.
