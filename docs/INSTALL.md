# Balaji AI · 0.1.0a4 installation

Use an empty directory and a fresh environment. The commands below assume the candidate has been approved and uploaded to TestPyPI. Before upload, copy the preview wheel into that directory and skip the download command. Compare its digest with the separately supplied SHA256SUMS. Only the pinned Balaji wheel comes from TestPyPI. Dependencies come from the regular Python index.

## Linux x86-64 · Bash

Use Python 3.11 or 3.12 with venv. On Ubuntu 24.04 the following packages supply common desktop and audio prerequisites. Review before installing.

```bash
sudo apt install python3-venv alsa-utils ffmpeg libxcb-cursor0
python3 -m venv .venv
source .venv/bin/activate
python -m pip --isolated download --index-url https://test.pypi.org/simple/ --no-deps --only-binary=:all: balaji-ai==0.1.0a4
sha256sum balaji_ai-0.1.0a4-py3-none-any.whl
python -m pip --isolated install --index-url https://pypi.org/simple/ ./balaji_ai-0.1.0a4-py3-none-any.whl
python -m pip check
balaji --version
balaji setup --desktop
balaji doctor
```

Review model downloads, choose English, leave the wake path empty and decline login startup for the first test. Use a headset for echo isolation. On Wayland the orb requires XWayland and the Qt xcb plugin. With a working DISPLAY, use `QT_QPA_PLATFORM=xcb balaji start` if auto-selection fails. Native Wayland can fall back to tray notifications. For Windows use [the PowerShell guide](WINDOWS_TEST.md).

## Follow-up listening and grants

Stop a running instance with `balaji stop` before changing voice settings. Run the following in the activated environment. Follow-up listening is opt-in after activation. The inactivity window is 5–300 seconds, default 30.

```bash
balaji voice-config --language en --continuous on --timeout 30 --wake off --barge-in-headset off
balaji permissions set builtin__list_tasks always
balaji permissions list
balaji start
balaji activate
```

Say “What time is it?” then wait for speech to finish. Say “List my tasks” without reactivating. Watch the orb through the gap. Say “Go to sleep” to dismiss or “Stop listening” to pause until manual resume. The terminal's one-shot voice command is separate.

The example explicitly remembers a local read that normally runs automatically. To test prompting, set it to `ask`, request tasks, choose **Always allow** for that read and repeat after restart. Use **Allow this session** for a temporary decision. Revoke denies subsequent calls. Reset to ask to prompt again.

```bash
balaji permissions revoke builtin__list_tasks
balaji permissions set builtin__list_tasks ask
balaji stop
balaji voice-config --continuous off --wake off --barge-in-headset off
balaji test-report > balaji-report.json
```

Exact installed application launches normally need no grant. Verify the actual window separately. A misheard command can launch an app. Use a disposable account with trusted desktop entries. Keep writes, sensitive operations and external access individually approved. See [permission policy](PERMISSION_POLICY.md) and [wake evaluation](WAKE_WORD_EVALUATION.md).

The report includes version, Python major/minor, OS family, module availability and selected listening flags. It does not probe the microphone or prove acceptance. Review before sharing. Never send doctor output, configuration, recordings, databases or debug logs.
