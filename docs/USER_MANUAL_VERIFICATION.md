# Phase 11 user manual verification

## Installed locally and supported startup

The approved Piper voice en_US-ljspeech-medium and multilingual Whisper tiny model are installed in the existing application data voice directory and the whisper.cpp models directory respectively (actual default path ~/whisper.cpp/models/ggml-tiny.bin). Piper checksummed both upstream files and user confirmed clear playback. No package or privileged OS installation occurred. To view readiness:

```bash
source .venv/bin/activate
balaji doctor --json
balaji voice-models list
balaji voice --say "Balaji audio diagnostic"
balaji start
balaji activate
balaji stop-task
balaji stop
```

The Wayland session uses XWayland Qt when its cursor library is present in application-local runtime/xcb/lib or system; real scratch-editor focus retained. Pure native Wayland falls back to notifications rather than an activating orb. The extracted wl-copy and wl-paste are under runtime/clipboard/bin and tested. Re-provision on another Ubuntu-derived host without sudo by downloading authenticated distro packages with `apt-get download libxcb-cursor0 wl-clipboard` in a temporary directory, extracting using `dpkg-deb -x PACKAGE.deb DIRECTORY`, and copying the architecture-matching libxcb-cursor.so.0.0.0 to the application data runtime/xcb/lib/libxcb-cursor.so.0, plus executable wl-copy/wl-paste into runtime/clipboard/bin. Confirm paths using `balaji config` and health with doctor. Alternatively install the distro packages explicitly as administrator if desired. XWayland needs DISPLAY and compositor XWayland support; no login/session change is required. For native Wayland fallback set desktop_backend to wayland in settings.

## Wake and mandatory spoken acceptance

Physical calibration remains postponed. Do not enable the synthetic candidate — development-only held-out FPR 75%, misses 12.5%. Keep wake disabled pending independent evaluation. Push-to-talk remains available.

- [ ] Start assistant, open a scratch editor, keep caret focused, say Hey Balaji, display 54px orb only, speak current time, verify answer and focus retained, then dismissal.
- [ ] Activate again, request actual app launch and verify target application appears. Request file generation in an approved scratch path, verify valid parser content. Request relative reminder, approve, wait actual two minutes and observe notification. Start long operation, cancel by chord and verify no more actions. Continue normal use.
- [ ] English real human STT and supported Hindi/Marathi labeled recordings, compare WER and latency. Tiny multilingual synthetic test was inaccurate; try representative human speech first. Any larger reviewed Whisper download requires explicit consent and available-memory verification.
- [ ] Physical headset wake barge-in and self-trigger test after valid wake model. Device and output failure/recovery on real devices, mute/unmute, repeated physical activation, soak and actual total idle wake memory.

## Desktop/global shortcuts and platform

Pantheon GlobalShortcuts portal unavailable. Configure two custom shortcuts in the desktop Keyboard/Shortcuts settings pointing to the full .venv/bin/balaji executable with activate and stop-task arguments. Use Ctrl+Alt+Space and Ctrl+Alt+X if available. Verify both actual key chords and conflict handling. Test independent active external application focus, two monitors and DPI, drag and remembered position, fullscreen geometry, tray actions, default dashboard browser opening and native X11 login separately. Native compositor window switching has no approved working route currently. No coordinate injection or security bypass.

## Sensitive index remediation

```bash
balaji index sensitive
balaji index quarantine
```

The first command prints detected index IDs only. The second previews the IDs and requests explicit approval before deleting derived index records, retaining source files. It is not a secure erasure mechanism for prior disk blocks or backups. Configure sensitive_content_terms in the local settings JSON with literal additional markers; screening is conservative, may reject legitimate technical text and does not detect every secret. Existing history and notes are filtered during read; decide separately whether to clean historical private records under user control.

## Remaining provider and extended tests

Configure authorized sandbox email/calendar/messaging/GitHub peers and secure credential storage; no production sends, changes or external modifications during acceptance. Test verified draft IDs, permission expiry/revoke and real hostile TLS/MCP responses. Test long context and mid-generation crashes, complete aggregate model and wake RSS/CPU, extended soak and stress. Test systemd login and tray, missed jobs after login, real scheduled workflow with confirmed gates.

The actual disconnected local Ollama namespace verified generation with official reviewed manifest and existing verified blob hashes; keep resource admission checks. If available RAM is too low, wait for ordinary idle workload; do not bypass the 384 MiB reserve. No requirement is considered passed merely because code exists.

## Manual activation without a wake word

From the repository root in the graphical login session run the following.

```bash
source .venv/bin/activate
balaji start
balaji status
(sleep 5 && balaji activate) &
```

Use the five seconds to focus a scratch editor. Speak “What is the current time?” after the listening indication. On XWayland check that only the small orb appears, the time is correct and audible, the orb hides, and typing still reaches the editor. Native Wayland may show only a notification. Repeat activation for “Check my available memory” and “Remind me in two minutes to study”. Approve only the expected reminder, then wait for its notification. Use `balaji stop-task` during a long turn and `balaji stop` to quit.

For optional language diagnostics use `balaji voice-config --language hi` or `balaji voice-config --language mr`, followed by `balaji voice --listen-only`. Restore this machine's original setting with `balaji voice-config --language en`. Short synthetic tests failed in both languages. A quantized multilingual Whisper base model would be the next candidate to evaluate on this 4 GB host if authorized, subject to the memory reserve, measured latency and labeled accuracy. No additional weights were installed.

## Phase 12 acceptance checks

Use a scratch account for external acceptance. Keep the existing English settings and wake configuration unchanged. No test requires publishing Balaji or sending an external message.

| Issue | Procedure and expected observation |
| --- | --- |
| A04 | Deferred. Leave the rejected candidate disabled. Future acceptance needs a separate decision, speaker-disjoint samples and room negatives. Record false accepts per hour and missed activations before considering activation. |
| A10, A25 | Use a sandbox-only provider with permission to create drafts. Run the peer checks below. Select only its documented draft operation using a test mailbox. Verify the returned ID in Drafts and no entry in Sent. For calendar, messaging and GitHub compare a known sandbox object ID on a read. Deny any send, publish or production change. |
| A26 | Use an unlocked OS keyring and trusted sandbox HTTPS peer. After registration restart Balaji, repeat discovery, revoke the exact tool and verify denial. Check audit output for absence of tokens. Stop if secure credential storage is unavailable. |
| A28 | Approve only the sandbox origin. Sign in manually in the dedicated profile. Complete any CAPTCHA yourself. Close and reopen the browser, confirm the expected account and sign out. Verify an unapproved origin is still refused. |
| A30 | With headphones run the listen-only command in a quiet room and then ordinary background noise. Compare each sentence to a written reference. Switch away from the microphone, check for a visible capture error and restore it. Verify the next manual turn works. Wake interruption remains deferred. |
| A31 | In a fresh Linux account with the reviewed wheel, use the installation commands below. Record missing devices and dependencies. Verify English playback and manual activation after provisioning approved assets. |
| A36 | Use the delayed activation command above in a focused scratch editor. Repeat the twelve scenarios listed in REGRESSION_AUDIT_REPORT.md using manual activation. Record focus, result, approval, speech and dismissal separately. Wake-dependent acceptance stays pending. |

Run these commands from the activated repository environment only after a sandbox URL and specific tool ID have been supplied. Do not put credentials in either variable. The registration prompt controls consent.

```bash
balaji mcp add acceptance --remote "${SANDBOX_URL:?Set the approved HTTPS sandbox URL}"
balaji mcp doctor acceptance
balaji mcp tools acceptance
balaji permissions set "${SANDBOX_TOOL:?Set the discovered sandbox tool ID}" ask
balaji tools run --help
balaji audit list --limit 10
balaji permissions revoke "$SANDBOX_TOOL"
balaji mcp remove acceptance
```

Run the authorized sandbox test after discovery and before revocation. Provider-specific arguments depend on the discovered schema. Use a unique registration name if acceptance already exists.

```bash
python3 -m venv "$HOME/balaji-acceptance"
source "$HOME/balaji-acceptance/bin/activate"
python -m pip install "${WHEEL:?Set the absolute path to the reviewed wheel}[full]"
python -m pip check
balaji --version
balaji doctor --json
balaji voice --listen-only --seconds 5
```

For desktop acceptance inspect `balaji status`, `balaji schedule list` and `balaji schedule history` before logout and after login. Confirm one daemon and one occurrence, test both custom shortcuts, verify an approved folder in the file manager, and repeat an orb drag on each physical monitor. The offscreen scaling checks do not establish physical compositor behavior.
