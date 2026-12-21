# Always-on desktop architecture

## Lifecycle

`balaji desktop` runs the existing Qt tray/orb controller. It has no dashboard or terminal window when launched by the platform integration. The authenticated local IPC endpoint and OS-specific per-user lock enforce one desktop instance. The tray provides activation, mute/unmute, pause/resume, settings, stop-current-task, dashboard and exit controls.

Login startup is opt-in (`balaji autostart enable`). Service installation is separate (`balaji desktop-service install`); on Linux the generated user unit can be enabled with `systemctl --user enable --now balaji-desktop.service`. Linux systemd restarts a failed desktop process with backoff. On Windows the login task starts a hidden supervisor, which restarts a desktop child after nonzero exit with a 1–30 second exponential delay; a normal exit is not restarted. The Windows supervisor itself and all physical Windows behavior remain unverified.

## Listening and consent

- Wake listening is disabled by default and requires an explicitly configured local model plus an explicit enable action.
- No Whisper or Ollama inference runs in standby. When wake is enabled, only the configured local wake model receives bounded PCM frames.
- Manual activation remains available by tray, keyboard shortcut where supported, and the orb.
- Follow-up microphone listening requires the user to enable **Allow 30-second follow-up microphone listening after activation** in Settings. It defaults off. The inactivity timeout defaults to 30 seconds and is configurable from 5 to 300 seconds.
- Without that consent, activation retains the previous one-turn capture behavior. With consent, the same desktop conversation/session is reused; each response returns to follow-up listening until dismissal, mute/pause, cancellation, error, or inactivity timeout.
- Raw microphone audio is held in bounded in-memory buffers and temporary transcription files; no raw recordings are retained by default.

## Turn and UI state flow

Activation → capture/VAD → local transcription → shared agent and centralized dispatcher → optional exact approval → local speech → follow-up listening. Wake standby does not invoke the agent.

The 54-pixel orb uses the existing non-activating Qt surface and tray fallback. It remains shown during a consented conversation and returns to hidden standby when that conversation ends. The new follow-up state uses the listening animation. On desktop environments where Qt cannot provide a non-activating surface, the existing platform fallback/limitations apply; the orb is not claimed to work identically on every Wayland compositor.

Voice commands “Go to sleep”, “That's all”, “Goodbye Balaji” and “Thank you, Balaji” end the conversation. “Stop listening” pauses microphone capture and requires manual resume. Task cancellation is separate from mute and service exit. Keyboard cancellation remains available.

## Multiple wake phrases

Settings accepts independent local model paths for **Hey Balaji**, **Balaji**, and **Suno**. The latter two remain optional; no model is configured or enabled by default. Existing `wake_model`/`wake_phrase` settings remain supported. Each phrase is independently scored by the lightweight local detector. Do not configure a phrase model until its own held-out evaluation is acceptable; see [wake-word evaluation](./WAKE_WORD_EVALUATION.md).

## Resource boundaries

The shared resource manager continues to reserve 384 MiB for the operating system and denies optional heavyweight work when headroom is insufficient. VAD and wake inference are bounded; heavyweight transcription and local generation occur sequentially after activation. Context/model sizing remains governed by existing settings and resource admission. No 8-hour standby measurement has been performed for the new multi-model configuration.

## Verification limits

This checkout has Linux-side unit/integration coverage and simulated Windows adapter tests. No physical Windows 10/11 acceptance is claimed. Real wake accuracy, TV/background rejection, echo cancellation, full compositor/tray/shortcut behavior, and eight-hour standby stability require representative devices and consented held-out audio.
