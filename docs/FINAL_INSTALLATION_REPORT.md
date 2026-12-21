# Local English installation

The local build is version 0.1.0 on Python 3.12, Linux x86-64. Use the separate dist/local-english directory. The older files directly in dist were left intact. The new folder holds a wheel, source archive, 65 dependency wheels, SHA256SUMS, the offline installer, a private virtual environment and a launcher. No model or browser binaries are bundled. Keep the package local. The source archive includes engineering documentation and local paths.

The runtime is installed. From the original checkout, use the following after unmuting the desktop microphone in Sound settings.

```bash
cd /home/parolex/Balaji2.0
export PATH="$PWD/dist/local-english:$PATH"
balaji doctor
balaji activate
```

Say “Open Calculator” when the orb appears. Review the resolved desktop ID and select Allow once. Activate again for each command. Use `balaji stop-task` to cancel and `balaji stop` to quit. For terminal diagnostics stop the desktop first and run `balaji voice --debug`. The launcher adds Piper to PATH and preserves the checkout database if present. Explicit BALAJI_HOME or BALAJI_DB overrides take precedence. The raw wheel defaults to the installed data directory outside the checkout.

To reinstall using the staged wheels run `./dist/local-english/install.sh`. The installer checks SHA256SUMS before installation. This host already has Whisper tiny.en, the English Piper voice, PipeWire, ALSA, the XWayland cursor library, Brave and Ollama. The dedicated browser executable was set to the installed Brave binary. The network preference remains offline, and no origin was added. On another system, run `balaji setup --desktop` and provision local assets separately. A virtual environment is path-specific and should be recreated if moved.

[Installation results](local-acceptance/installation.log) cover Twine, a fresh venv without development paths, local-only pip installation, first-run setup with scripted choices, SQLite, force reinstall, no-route restart and memory recall, xcb startup and quit, uninstall retaining data, reinstall and pip check. [Installer rerun](local-acceptance/install-script.log) passed. For removal, quit the running assistant and use `dist/local-english/runtime/bin/python -m pip uninstall balaji-ai`. This leaves local settings, memory and dependency packages intact. The separate CLI uninstall command removes startup integration and is unnecessary for this configuration.

Same-version reinstall was tested. A clean OS account, cross-version migration with a populated real database and live speech on another host remain unverified.
