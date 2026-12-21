# BALAJI AI v0.1.0-alpha.2

This second experimental alpha prepares refreshed GitHub/PyPI product documentation and package metadata for the next TestPyPI candidate. The Python package version is `0.1.0a2`. No application runtime behavior changed.

## Try it

Download the wheel and SHA256SUMS. Follow the [installation and voice setup guide](README.md). You can start with text chat, basic offline commands and a scratch directory. For speech, approve the guided `balaji setup` inventory, run `balaji doctor`, then `balaji start` and `balaji activate` and ask for the time.

## Included

- One Python package for the CLI, dashboard, React chat, desktop, speech engines, documents, browser integration and MCP. Guided setup provisions local models separately.

- Manual English push-to-talk with a small floating orb, optional spoken replies and terminal diagnostics.
- Installed application discovery, approval prompts and window checks where desktop accessibility is available.
- Local memory, tasks, reminders, scoped document search, text and Office file generation and PDF merging.
- Optional local Ollama inference, dedicated browser automation, permission controls and cancellation.

## Known limitations

- Speech recognition is inconsistent. Expect retries, especially for short application names. Deny any incorrect proposal.
- Wake-word activation is disabled by default. No wake model is included.
- Wayland support is incomplete. Orb display, global shortcuts, focus and window observation depend on the compositor. XWayland may be needed.
- A 4 GB machine may refuse resource-intensive work under memory pressure. Model output and multistep plans can be inaccurate.
- The local database is plaintext. Debug output can expose private information. Use synthetic data and avoid sensitive workflows.

This prerelease includes a wheel, source archive and SHA-256 checksums. No models, audio samples or third-party binaries are bundled. See [security guidance](SECURITY.md) and [licensing](docs/third-party-licenses.md). Report reproducible problems with sanitized steps, your Linux desktop and the version shown by `balaji --version`.
