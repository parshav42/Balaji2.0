# Balaji V1 product scope

V1 targets a 4 GB Linux laptop. Its interface is the 54 logical pixel transparent, animated orb. Manual activation and push-to-talk remain the primary paths. Activation must preserve the active app's focus where supported, avoid opening a full window, dashboard or terminal, speak the observed result in English, then dismiss. A compact approval may appear for actions requiring consent.

## English acceptance

- English speech recognition uses explicit English decoding by default. English Piper supplies speech. English conversation and commands must handle Indian English accents, local place names, numbers, dates, application names and technical vocabulary.
- Low-confidence audio must prompt a repeat before dispatch. Ambiguous targets must be clarified. Neither recognition confidence nor the model grants permission. A proposed action still passes through the dispatcher. Review the displayed arguments even for high-confidence transcripts.
- File operations stay inside approved roots. External operations require explicitly configured providers and human approval. Offline mode has no cloud fallback. The OS memory reserve stays at 384 MiB on this profile.
- An installed custom wake candidate is not a release substitute for manual activation. The development candidate remains disabled after 75% false activations and 12.5% misses. Physical calibration stays postponed.
- Preserve existing multilingual settings, code and weights for future opt-in work. The English default does not overwrite an explicit previous user selection. Hindi P06-10 and Marathi P06-11 are deferred from V1. Other languages have no V1 support commitment.

## Counting

The original 305 requirements and all historical outcomes remain in the archived audit. Only the two language-specific IDs leave the V1 denominator. Wake, desktop, external and human verification gaps remain visible. The 15 manual-activation scenarios are a separate acceptance checklist and do not add duplicate rows to the score. Indian English human acceptance is still mandatory. A US Piper voice reading Indian place names does not satisfy it.

See the [English matrix](V1_ENGLISH_ACCEPTANCE_MATRIX.md), [speech evaluation](PHASE13_ENGLISH_SPEECH_REPORT.md) and [manual procedures](USER_MANUAL_VERIFICATION.md).
