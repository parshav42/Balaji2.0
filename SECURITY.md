# Security policy

Balaji AI is an experimental alpha. Report suspected vulnerabilities privately to the repository maintainer using GitHub's private vulnerability reporting if enabled. Include the version, affected operation and reproduction steps with synthetic data. Avoid placing personal records, tokens or credentials in issue reports.

Debug mode can display complete speech transcripts, tool arguments and results. Keep terminal output, SQLite files, model assets and screenshots private. Do not attach raw diagnostic output to public issues. Use synthetic examples. Desktop launch confirmation authorizes the installed application, which runs with your user permissions. Review the target each time.

## Current security boundary

- Application inference only uses loopback HTTP. Proxies and redirects are disabled for local requests. Reviewed models are checked against their manifest digests before inference, and remote/zero-size models are excluded from discovery.
- First-run public release downloads and model pulls explicitly require consent; restricted mode disables those setup operations. Linux runtime archives require SHA-256 verification and are extracted using the standard library's data filter into a user-owned directory. Balaji starts its own Ollama with cloud features disabled.
- Existing Ollama daemons have independent configuration. Configure them for local-only operation. Local HTTP restriction cannot sandbox an independently running program.
- Inference cancellation closes the active loopback transport. Raw provider errors are classified before returning user-facing details. Automatic fallback is restricted to explicitly authorized, smaller, installed catalog models.
- The central dispatcher validates arguments, exact tool definitions, permission revisions, network and resource policies. Native and MCP tool calls share the lifecycle and metadata-only audit boundary. Scoped grants default to denial for unknown tools, external tools and extensions. Task/memory changes and external actions require confirmation. Approval claims and private MCP dispatch tokens are atomic and single-use.
- Remote MCP requires explicit registration approval, online mode, verified TLS, an exact endpoint and a bearer token from an approved OS credential backend. External content is treated as untrusted, tool schema annotations are removed before model proposals, and external results are summarized before entering durable conversation context. Public MCP stdio defaults to time and system information; private exports require explicit selection.
- Local MCP launches reviewed executable argument vectors with a limited environment and bounded protocol sizes. These processes run as the OS user and can independently access OS resources and the network. Tool definitions and native SDK extensions are trusted executable code. Application policy is not an operating-system sandbox. The private stdio transport checks a connection-specific signature and durable one-use authorized dispatch binding.
- Native handlers use cooperative cancellation. Uncooperative synchronous code can keep its worker until return; external effects interrupted after sending can be uncertain. Balaji records the result and avoids repeating it automatically. Audits retain safe metadata and exclude raw inputs and results; pending approvals and existing local data use plaintext SQLite.
- SQLite and settings files are owner-only on POSIX. The database is plaintext and may contain private conversations or documents. Existing SQLite schemas are retained.
- Dashboard is bound to localhost by the CLI. Host/origin checks protect common browser-origin attacks. Approvals and active cancellations are bound to a host-issued browser authority. Protected API requests require an owner-only token or browser authentication by default. Multi-user authentication and stronger local isolation remain planned work.

Security defects blocking operation should be fixed before adding high-impact integrations. No secret values should enter prompts or retrieval indexes.


## Native capabilities and desktop authentication

Filesystem roots and index roots are explicitly approved. File access uses descriptor-relative traversal with `O_NOFOLLOW`, rejects protected paths and hard-linked files, and creates files exclusively. Browser requests use a dedicated profile and exact approved origins with bounded responses and redirect denial. Native adapters use fixed argument vectors and semantic accessibility rather than LLM-generated shell commands. Application launch and OS GUI operations retain the launching user's OS privileges.

The local API token is randomly generated in a 0600 owner-only regular file. Browser authentication uses a strict same-site HttpOnly cookie and origin validation. The explicit development setting `BALAJI_API_DEV=1` is limited to controlled local fixtures. The desktop Unix socket is private and checks peer UID. Scheduler workflows use the same dispatcher; interrupted occurrences are recorded uncertain and not automatically replayed. The application permission layer does not provide an operating-system sandbox.


## Phase 11 document screening

Authenticated multipart documents are bounded before spooling and passed through the same permission dispatcher using a transient one-use document selection. Approved file bytes do not enter the persisted approval arguments. Central sensitive-content screening checks extracted pages before any embeddings or indexing. Legacy retrieval and memory/history access filter detected credential markers. Local settings can add literal `sensitive_content_terms`. Detection is conservative, can reject legitimate technical content, and cannot identify every possible secret. Use `balaji index sensitive` to inspect derived index identifiers and the explicit approved `balaji index quarantine` action to remove flagged derived records only. It does not delete original files or securely erase historical disk blocks or backups. A real synthetic upload/denial regression was verified. The dashboard launcher opens a bare local URL rather than putting the owner token in browser-launch arguments.
