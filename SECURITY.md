# Security policy

Balaji AI is in Phase 2 development. Report suspected vulnerabilities privately to the repository maintainer using GitHub's private vulnerability reporting if enabled. Include the version, affected operation and reproduction steps with synthetic data. Avoid placing personal records, tokens or credentials in issue reports.

## Current security boundary

- Application inference only uses loopback HTTP. Proxies and redirects are disabled for local requests. Reviewed models are checked against their manifest digests before inference, and remote/zero-size models are excluded from discovery.
- First-run public release downloads and model pulls explicitly require consent; restricted mode disables those setup operations. Linux runtime archives require SHA-256 verification and are extracted using the standard library's data filter into a user-owned directory. Balaji starts its own Ollama with cloud features disabled.
- Existing Ollama daemons have independent configuration. Configure them for local-only operation. Local HTTP restriction cannot sandbox an independently running program.
- Inference cancellation closes the active loopback transport. Raw provider errors are classified before returning user-facing details. Automatic fallback is restricted to explicitly authorized, smaller, installed catalog models.
- The existing agent has strictly enumerated tools with confirmation for memory/task changes. Local web approval tokens are single-use. The comprehensive MCP permission and audit layer is planned for Phase 3.
- SQLite and settings files are owner-only on POSIX. The database is plaintext and may contain private conversations or documents. Existing SQLite schemas are retained.
- Dashboard is bound to localhost by the CLI. Host/origin checks protect common browser-origin attacks. Authentication and additional local threat protections remain planned work.

Security defects blocking operation should be fixed before adding high-impact integrations. No secret values should enter prompts or retrieval indexes.
