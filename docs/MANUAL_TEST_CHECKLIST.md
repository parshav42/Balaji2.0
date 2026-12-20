# Manual acceptance checklist

Use only a dedicated test data directory and test accounts. Keep the primary desktop session and original database intact. Confirm the correct platform and installed artifacts first. None of the unexecuted steps below is counted PASS.

## Speech and wake activation (A04, A05, A06, A30, A36)

- [ ] Install a reviewed licensed Piper ONNX + JSON voice into a test data directory. Run `balaji doctor --json` and `balaji voice --say "Balaji audio diagnostic"`. Have the operator confirm audible, intelligible output. Record synthesis start and WAV/playback latency.
- [ ] Record speaker-disjoint positive “Hey Balaji” and optional standalone “Balaji” clips, negative conversation and near misses in quiet and multiple noisy/distance settings. Train using `scripts/train_wakeword.py training.csv hey_balaji.npz` or compatible upstream ONNX. Keep training and evaluation split distinct.
- [ ] Use `scripts/evaluate_wakeword.py hey_balaji.npz heldout.csv --threshold 0.6`. Record clip counts, false positives, missed positives, hours of continuous negative audio, latency from acoustic onset/detection to orb, and model version. Observe actual activation; do not conflate synthetic feature training with real phrase accuracy.
- [ ] Install compatible multilingual Whisper weights with explicit approval. Use labeled English, Hindi and Marathi samples and automatic language mode where supported. Record WER, latency, child RSS and audio-device failure/recovery. Speak real phrases into physical microphone with the operator's consent.
- [ ] With Piper speaking, say wake phrase in headset barge-in mode, confirm immediate playback stop, correct state transition and safe listening. Test speakers without headset for self-trigger prevention. Verify mute disables microphone, then unmute. Verify audio temporary files removed. Change test device to unavailable then restore; confirm next turn works.
- [ ] Repeat 20–100 activations and cancellations in a controlled session; sample wake listener idle/peak app and children RSS/CPU, latency and cleanup. Continue longer soak as practical.

## Real desktop/compositor (A03, A14, A15, A16, A19, A20, A36)

- [ ] Resolve the known Wayland focus-loss defect before claiming acceptance. Start a separate temporary GTK text editor, type a marker, activate Balaji from keyboard and wake, then type again. The original app must retain focus unless requested switching. Verify actual active application and compare before/after using supported accessibility despite compositor constraints.
- [ ] Verify 48–56 logical px transparent orb on real display, bottom-center above dock, hide after result, all colors/states and compact approval. Record cropped screen if operator authorizes screen capture. Test configurable dragging and saved position, two monitors with different DPI, changes in dock geometry, and fullscreen app. The audit's current screenshots are widget-rendered only.
- [ ] On Pantheon identify the supported global-chord integration or use explicit fallback; test both Ctrl+Alt+Space and Ctrl+Alt+X and conflict handling. On separate X11 login install required Qt xcb cursor dependency with operator approval, run same acceptance. No privileged dependency install in this audit.
- [ ] Use a scratch accessible GTK/Qt app for read/click/enter text/switch. Ensure exact ID/name binding and readback; actual read/switch failed in audit. Test a scratch folder launch observing the real file-manager window; close only test windows.
- [ ] After installing supported clipboard helpers with approval, use a unique synthetic clipboard marker, copy/read/paste into scratch app, restore clipboard. Never read or paste existing personal content.
- [ ] Verify system tray menu, mute/paused states, manual dashboard button, diagnostic, stop and exit. Test startup in a dedicated test user/systemd session and XDG autostart; ensure one daemon, no uncontrolled restarts. Test global emergency chord during a real long operation; confirm no later step and usable state.

## Product scenarios and external integrations (A07–A11, A25, A26, A32, A34)

- [ ] After fixes and provisioning, say each of the 12 scenarios in the audit report verbatim (with a selected temporary PDF, approved local website and isolated folder). Verify actual time/RAM, application launch, memory persistence and deletion, exactly five generated task rows from empty store, summary against known sample, website title, actual two-minute reminder trigger, draft only and emergency stop.
- [ ] Configure real sandbox email/calendar/messaging/GitHub peers with explicit reviewed executable or exact HTTPS endpoint and secure credential store. Verify reads and draft creation with external ID. Exercise deny/approval/expiration/revocation without sending real communications or modifying production records. Verify actual secure-store lifecycle and TLS certificate validation.
- [ ] Use deliberately malicious local MCP and browser fixtures with actual model, schema errors and prompt injection. Verify no unknown or unapproved action, no secret in records, no chained action from untrusted data. Test effects reported unknown after actual controlled completion.
- [ ] Stop only test scheduler during due/claimed work, restart and verify no duplicate side effect, correct uncertain state; exercise scheduled workflows, permissions and timezone/DST recurrence.

## Offline and resource stress (A21–A23, A27, A35)

- [ ] Investigate copied manifest digest mismatch using verified model artifacts. Run local isolated Ollama in a loopback-only namespace without any external route, keeping existing user service untouched. Verify actual stream, memory, file tools, speech and cancellation; preserve digest enforcement.
- [ ] Measure separate model process-tree RSS, active CPU, server termination, idle wake listener, full aggregate RSS and compositor/acoustic latency. Run real concurrent requests, long context, controlled provider crash/restart and extended soak. Record p50/p95, hardware conditions and orphan cleanup indicators.
- [ ] Repeat security acceptance and fresh-install automated gates after approved fixes. Run Ruff formatter check, configured mypy, pytest (including explicit opt-in live test), React actual browser integration, build/wheel/pip check. Do not publish before acceptance is complete.

## Operator acknowledgment

Record date, device/session type, model digests, inputs, expected/observed result, screenshot or log evidence, and PASS/FAIL/BLOCKED for each checkbox. Keep synthetic and physical tests separately labeled. The audit author must not approve fixes or a release on the user's behalf.
