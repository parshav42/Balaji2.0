# Permission policy

All agent-accessible operations pass through the existing centralized MCP dispatcher and its SQLite-backed permission state. There is no separate voice or desktop bypass.

## Automatic low-risk operations

The built-in local time, local system/resource status, memory/document reads already use low-risk policies. Opening an ordinary installed application is now classified as a low-risk local operation only after exact resolution against the installed-application catalog (Linux XDG entry or Windows Start Menu/explicit built-in alias). It cannot execute an arbitrary shell command.

The dedicated browser remains offline by default. Network access still requires online mode and an exact approved origin; public websites are not silently enabled through this policy.

## Approval choices and scope

The desktop approval popover offers:

- **Allow once**: authorize only the exact pending action.
- **Allow this session**: persist a session-mode grant for this exact local built-in read capability.
- **Always allow (safe reads)**: persist an always-mode grant for this exact local built-in read capability in `mcp_permissions`.
- **Deny**: reject the exact pending action.

The dispatcher validates the exact tool, arguments, fingerprint, destination, policy revision and expiry again before execution. Persistent/session grants are accepted only for local built-in, low-risk, read-only, non-network capabilities. Selecting a persistent option for a write, external tool, high-risk action or network capability is rejected and does not execute it. These choices do not create resource-wide or arbitrary-command grants.

SQLite is created with owner-only permissions on POSIX and stored in Balaji's private data directory. Revocation changes the permission revision immediately and invalidates outstanding pending approvals. Existing `balaji permissions set/list/revoke` management remains available; writes and sensitive operations remain individually confirmed.

## Sensitive actions

Sending messages, deleting files, financial transactions, software installation, sharing private data, security changes and desktop mutations remain confirmation-gated by capability risk and side-effect metadata. A persistent grant cannot override those requirements. The approval dialog's “Always allow” wording explicitly limits persistent grants to safe reads.

## Validation

Focused tests verified that an always-grant is reused by a new caller/session, revocation blocks a later call, and selecting “always” for task creation is denied without creating a task. This test does not constitute a complete audit of every third-party provider or resource-specific scope.
