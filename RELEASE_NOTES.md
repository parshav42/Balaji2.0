# BALAJI AI 0.1.0a5 · Experimental TestPyPI preview

This experimental candidate adds consented consecutive turns, scoped permission choices, independent wake models and Windows supervision. See [installation](docs/INSTALL.md), [Windows acceptance](docs/WINDOWS_TEST.md) and [wake evaluation](docs/WAKE_WORD_EVALUATION.md).

Linux XWayland reported an exposed orb between turns. Synthesized audio replay passed two commands and dismissal. The real microphone trial did not verify both intended commands. Windows x64 dependencies resolved for Python 3.11 and 3.12 on Linux. Windows execution and real wake accuracy remain unverified.

## Included

- One Python package for the CLI, dashboard, React chat, desktop, speech engines, documents, browser integration and MCP. Guided setup provisions local models separately.

- Manual English push-to-talk with a small floating orb, optional spoken replies and terminal diagnostics.
- Exact installed app launches without routine prompts, sensitive action approvals and window checks where desktop accessibility is available.
- Local memory, tasks, reminders, scoped document search, text and Office file generation and PDF merging.
- Optional local Ollama inference, dedicated browser automation, permission controls and cancellation.

## Known limitations

- Speech recognition is inconsistent. Expect retries, especially for short application names. Deny any incorrect proposal.
- Wake-word activation is disabled by default. No wake model is included.
- Wayland support is incomplete. Orb display, global shortcuts, focus and window observation depend on the compositor. XWayland may be needed.
- A 4 GB machine may refuse resource-intensive work under memory pressure. Model output and multistep plans can be inaccurate.
- The local database is plaintext. Debug output can expose private information. Use synthetic data and avoid sensitive workflows.

This prerelease includes a wheel, source archive and SHA-256 checksums. No models, audio samples or third-party binaries are bundled. See [security guidance](SECURITY.md) and [licensing](docs/third-party-licenses.md). Report reproducible problems with sanitized steps, your operating system and the version shown by `balaji --version`.
