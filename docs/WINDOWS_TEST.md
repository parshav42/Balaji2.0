# Windows tester guide · Balaji AI 0.1.0a4

Experimental. Record Windows 10 and 11 separately. Use a disposable standard account, x64 Python 3.11 with the py launcher, a headset, test data and about 10 GB free. Install Ollama for Windows from its publisher for local model tests. Check microphone access for desktop apps. Use a new PowerShell window in an empty folder outside the repository.

## Install

After TestPyPI approval run the download line. Before approval put the supplied wheel here and skip that line. Stop on errors or a SHA-256 mismatch against the supplied checksum. No activation or execution policy change is needed.

```powershell
py -3.11 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
$b = ".\.venv\Scripts\balaji.exe"
$env:BALAJI_HOME = Join-Path $PWD "test-profile"
& $py -m pip --isolated download --index-url https://test.pypi.org/simple/ --no-deps --only-binary=:all: balaji-ai==0.1.0a4
Get-FileHash .\balaji_ai-0.1.0a4-py3-none-any.whl -Algorithm SHA256
& $py -m pip --isolated install --index-url https://pypi.org/simple/ .\balaji_ai-0.1.0a4-py3-none-any.whl
& $py -m pip check
& $b --version
& $b setup --desktop
& $b doctor
& $b voice-config --language en --continuous on --timeout 30 --wake off --barge-in-headset off
& $b permissions set builtin__list_tasks always
& $b permissions list
& $b start
& $b activate
```

Review downloads, choose English and leave the wake model blank. Decline login integration initially. Accept audio tests only in private. Keep this window open. If necessary select exact device labels from setup with `& $b voice-config --microphone "INPUT" --speaker "OUTPUT"` while stopped.

## Acceptance record

Mark each item **pass / fail / blocked / untested**, with OS version, Python version, steps and sanitized expected versus actual results. Stop testing on an unapproved action or unexpected recording.

- [ ] Fresh install reports 0.1.0a4, pip check succeeds, setup finds devices and approved models, doctor runs. Confirm no login task or wake listener by default.
- [ ] Repeat start. Confirm a single tray instance. Activate from CLI, tray and configured shortcut. Check shortcut conflicts, focus, scaling and placement on each display.
- [ ] Say “What time is it?” Wait for the spoken reply. Say “List my tasks” without another activation. Confirm two correct replies, no echo trigger and a visible orb throughout. Try a contextual follow-up separately.
- [ ] Wait 30 seconds after a reply. Check orb and microphone return to idle. Reactivate separately for “Go to sleep”, “That's all”, “Goodbye Balaji” and “Thank you, Balaji”. Try “Stop listening”, manual resume, mute, unmute and pause.
- [ ] Run `& $b stop-task` during capture, generation and playback separately. Verify cancellation, microphone release and successful reactivation. Check unplug/reconnect and denied microphone access.
- [ ] Ask “Open Notepad” twice and “Open Calculator” twice. Check actual windows and zero prompts. Try a unique Start Menu app, an ambiguous name and a missing app. No arbitrary command should execute.
- [ ] Restart and verify remembered task reads. Run `& $b permissions revoke builtin__list_tasks` and confirm denial. Run `& $b permissions set builtin__list_tasks ask`. Try deny, once, session and always on separate requests, resetting to ask between cases. Check session expiry and persistence across restart.
- [ ] Deny a scratch task creation and verify no change. Approve once and repeat to verify a new prompt. Test UI Automation inspection, window switch, click and text in disposable Notepad. Deny mutations first. Confirm stale targets fail safely.
- [ ] Open `& $b dashboard`, check bundled chat, offline time/tasks and Ollama inference after disconnecting network. Inspect scoped document creation and denied out-of-scope access with scratch files. Test browser origin denial and an explicitly approved test origin. Record missing browser components.
- [ ] Check sleep/resume, low-memory refusal and recovery, idle CPU/RAM over eight hours, temporary audio cleanup and absence of background capture with wake off. Leave unvalidated wake models disabled.
- [ ] Optional in a disposable account with default data paths only. Test `& $b autostart enable`, sign out/in, verify a single limited user task, then `& $b autostart disable`. Separately test `& $b desktop-service install`, login, child crash recovery, normal exit and `& $b desktop-service remove`. Do not enable both together.
- [ ] Test clean shutdown, repeated install and upgrade from a previous disposable alpha if available. Verify preferences survive, startup entries are removed and uninstall leaves user data under your control.

## Report and cleanup

```powershell
& $b test-report | Set-Content -Encoding utf8 .\balaji-report.json
& $b stop
& $b voice-config --continuous off --wake off
& $py -m pip uninstall balaji-ai
```

Review the report before sharing it with the checklist. It contains environment and configuration flags only. Exclude usernames, paths, screenshots, logs, audio, transcripts, permissions, database and model files. Remove the disposable profile locally when finished. The temporary BALAJI_HOME applies only to this shell and its children.
