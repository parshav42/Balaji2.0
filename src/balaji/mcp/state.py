"""Local durable policy state, approval claims and metadata-only audit records."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
import time
from uuid import uuid4

import psutil

from balaji import storage

from .types import Caller, Mode, Tool, digest

LOCAL_AUTHORITY = secrets.token_hex(32)
APPROVAL_SECONDS = 600
CALLER_SECONDS = 7 * 86400
UNCERTAIN = "Completion is uncertain. Check the task or memory list (or the authorized server) before trying again."


def local_caller(session: str = "terminal") -> Caller:
    return Caller(LOCAL_AUTHORITY, session)


def browser_caller(cookie: str | None) -> tuple[str, str | None]:
    """Only a host-issued, unexpired random cookie establishes browser authority."""
    now = time.time()
    with storage.connection() as db:
        if cookie and re.fullmatch(r"[A-Za-z0-9_-]{43}", cookie):
            hashed = hashlib.sha256(cookie.encode()).hexdigest()
            if db.execute("SELECT 1 FROM mcp_browser_callers WHERE digest=? AND expires>?", (hashed, now)).fetchone():
                return hashed, None
        raw = secrets.token_urlsafe(32)
        hashed = hashlib.sha256(raw.encode()).hexdigest()
        db.execute("DELETE FROM mcp_browser_callers WHERE expires<=?", (now,))
        db.execute("INSERT INTO mcp_browser_callers(digest,expires) VALUES(?,?)", (hashed, now + CALLER_SECONDS))
        return hashed, raw


def register(server_id: str, configuration: dict, approved: str | None) -> None:
    with storage.connection() as db:
        db.execute(
            """INSERT INTO mcp_servers VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET
                      configuration=excluded.configuration,approved=excluded.approved,revision=excluded.revision""",
            (server_id, json.dumps(configuration), approved, uuid4().hex),
        )
        _invalidate_pending(
            db, "substr(b.tool_id,1,?)=?", (len(server_id) + 2, server_id + "__"), "Server registration changed."
        )


def server(server_id: str) -> dict | None:
    with storage.connection() as db:
        row = db.execute("SELECT * FROM mcp_servers WHERE id=?", (server_id,)).fetchone()
    return (dict(row) | {"configuration": json.loads(row["configuration"])}) if row else None


def servers() -> list[dict]:
    with storage.connection() as db:
        rows = db.execute("SELECT * FROM mcp_servers ORDER BY id").fetchall()
    return [dict(row) | {"configuration": json.loads(row["configuration"])} for row in rows]


def remove(server_id: str) -> bool:
    with storage.connection() as db:
        changed = db.execute("DELETE FROM mcp_servers WHERE id=?", (server_id,)).rowcount
        # A later registration of the same ID must never inherit a prior grant.
        db.execute("DELETE FROM mcp_permissions WHERE substr(tool_id,1,?)=?", (len(server_id) + 2, server_id + "__"))
        db.execute("DELETE FROM tool_preferences WHERE substr(tool_id,1,?)=?", (len(server_id) + 2, server_id + "__"))
        db.execute("DELETE FROM mcp_connection_preferences WHERE server_id=?", (server_id,))
        _invalidate_pending(db, "substr(b.tool_id,1,?)=?", (len(server_id) + 2, server_id + "__"), "Server removed.")
    return bool(changed)


def _invalidate_pending(db: sqlite3.Connection, criterion: str, params: tuple, reason: str) -> None:
    """Terminate pending approvals and their waiting executions in one transaction."""
    rows = db.execute(
        "SELECT a.id,b.execution_id FROM approvals a JOIN mcp_approval_bindings b ON a.id=b.id "
        "WHERE a.status='pending' AND " + criterion,
        params,
    ).fetchall()
    for row in rows:
        changed = db.execute(
            "UPDATE approvals SET status='denied',result=? WHERE id=? AND status='pending'", (reason, row["id"])
        ).rowcount
        if changed and row["execution_id"]:
            timestamp = storage.now()
            settled = db.execute(
                "UPDATE tool_executions SET state='denied',permission_decision='deny',approval_status='denied',"
                "error='approval_invalidated',updated_at=? WHERE id=? AND state='awaiting_approval'",
                (timestamp, row["execution_id"]),
            ).rowcount
            if settled:
                db.execute(
                    "INSERT INTO tool_events(execution_id,state,timestamp) VALUES(?,'denied',?)",
                    (row["execution_id"], timestamp),
                )


def expire_pending() -> None:
    with storage.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        _invalidate_pending(db, "b.expires<=?", (time.time(),), "Approval expired. Request it again.")


def permission(tool_id: str) -> dict | None:
    with storage.connection() as db:
        row = db.execute("SELECT * FROM mcp_permissions WHERE tool_id=?", (tool_id,)).fetchone()
    return dict(row) if row else None


def permissions() -> list[dict]:
    with storage.connection() as db:
        return [dict(row) for row in db.execute("SELECT * FROM mcp_permissions ORDER BY tool_id")]


def set_permission(tool: Tool, mode: Mode, *, expires: float | None = None) -> None:
    with storage.connection() as db:
        db.execute(
            """INSERT INTO mcp_permissions(tool_id,fingerprint,mode,revision,expires) VALUES(?,?,?,?,?) ON CONFLICT(tool_id) DO UPDATE SET
                      fingerprint=excluded.fingerprint,mode=excluded.mode,revision=excluded.revision,expires=excluded.expires""",
            (tool.id, tool.fingerprint, mode, uuid4().hex, expires),
        )
        _invalidate_pending(db, "b.tool_id=?", (tool.id,), "Permission changed. Request approval again.")


def authorize_pending(caller: Caller, pending: dict, tool: Tool, mode: Mode) -> bool:
    """Persist a narrowly scoped low-risk grant while preserving its exact pending action."""
    if (
        mode not in {"session", "always"}
        or tool.server != "builtin"
        or not tool.read
        or tool.risk != "LOW"
        or tool.side_effect != "read"
        or tool.network
        or tool.confirmation_required
    ):
        return False
    binding = pending.get("_binding", pending)
    arguments_json = pending.get("arguments_json", json.dumps(pending["arguments"]))
    revision = uuid4().hex
    with storage.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            """SELECT 1 FROM approvals a JOIN mcp_approval_bindings b ON b.id=a.id
                   WHERE a.id=? AND a.status='pending' AND a.session_id=? AND a.tool_name=?
                   AND a.arguments=? AND b.caller=? AND b.tool_id=? AND b.fingerprint=?
                   AND b.args_digest=? AND b.scope=? AND b.destination=? AND b.policy_revision=?
                   AND b.expires>?""",
            (
                pending["id"],
                caller.session,
                pending["tool_name"],
                arguments_json,
                caller.authority,
                tool.id,
                binding["fingerprint"],
                binding["args_digest"],
                binding["scope"],
                binding["destination"],
                binding["policy_revision"],
                time.time(),
            ),
        ).fetchone()
        if not row:
            return False
        db.execute(
            """INSERT INTO mcp_permissions(tool_id,fingerprint,mode,revision,expires) VALUES(?,?,?,?,NULL)
                   ON CONFLICT(tool_id) DO UPDATE SET fingerprint=excluded.fingerprint,mode=excluded.mode,
                   revision=excluded.revision,expires=NULL""",
            (tool.id, tool.fingerprint, mode, revision),
        )
        db.execute(
            "UPDATE mcp_approval_bindings SET policy_revision=? WHERE id=?",
            (revision, pending["id"]),
        )
        _invalidate_pending(db, "b.tool_id=? AND b.id<>?", (tool.id, pending["id"]), "Permission changed.")
    return True


def revoke(tool_id: str) -> None:
    # Denial survives a schema change, unlike a grant.
    with storage.connection() as db:
        db.execute(
            """INSERT INTO mcp_permissions(tool_id,fingerprint,mode,revision) VALUES(?, '', 'deny', ?) ON CONFLICT(tool_id) DO UPDATE SET
                      mode='deny',revision=excluded.revision,expires=NULL""",
            (tool_id, uuid4().hex),
        )
        _invalidate_pending(db, "b.tool_id=?", (tool_id,), "Permission revoked.")


def consume_once(tool_id: str, revision: str) -> str | None:
    next_revision = uuid4().hex
    with storage.connection() as db:
        changed = db.execute(
            """UPDATE mcp_permissions SET mode='ask',revision=?
                    WHERE tool_id=? AND mode='once' AND revision=?""",
            (next_revision, tool_id, revision),
        ).rowcount
    return next_revision if changed else None


def audit(request_id: str, server_id: str, tool_id: str, reason: str, outcome: str, latency_ms: int) -> None:
    with storage.connection() as db:
        db.execute(
            """INSERT INTO mcp_audit(timestamp,request_id,server_id,tool_id,reason,outcome,latency_ms)
                   VALUES(?,?,?,?,?,?,?)""",
            (storage.now(), request_id, server_id, tool_id, reason, outcome, latency_ms),
        )


def recent_audit(limit: int = 30, *, tool_id: str | None = None, session: str | None = None) -> list[dict]:
    with storage.connection() as db:
        return [
            dict(row)
            for row in db.execute(
                """SELECT a.timestamp,a.request_id,a.server_id,a.tool_id,a.reason,a.outcome,a.latency_ms,
                         e.session_id,e.verification,e.state AS execution_state FROM mcp_audit a
                         LEFT JOIN tool_executions e ON e.id=a.request_id WHERE (? IS NULL OR a.tool_id=?)
                         AND (? IS NULL OR e.session_id=?) ORDER BY a.id DESC LIMIT ?""",
                (tool_id, tool_id, session, session, max(1, min(limit, 200))),
            )
        ]


def save_pending(caller: Caller, pending: dict) -> None:
    with storage.connection() as db:
        storage.insert_pending(db, caller.session, pending)


def approval(token: str) -> dict | None:
    with storage.connection() as db:
        row = db.execute(
            """SELECT a.*, b.caller,b.tool_id,b.fingerprint,b.args_digest,b.scope,b.destination,b.policy_revision,
                            b.expires,b.claim_pid,b.claim_started,b.execution_id
                            FROM approvals a LEFT JOIN mcp_approval_bindings b ON a.id=b.id WHERE a.id=?""",
            (token,),
        ).fetchone()
    if row is None:
        return None
    try:
        return dict(row) | {"arguments_json": row["arguments"], "arguments": json.loads(row["arguments"])}
    except (ValueError, TypeError):
        return dict(row) | {"arguments": None}


def pending_for(caller: Caller) -> list[dict]:
    expire_pending()
    with storage.connection() as db:
        rows = db.execute(
            """SELECT a.id,a.tool_name,a.arguments,b.tool_id,b.scope,b.destination,b.expires
                   FROM approvals a JOIN mcp_approval_bindings b ON a.id=b.id WHERE a.session_id=? AND
                   b.caller=? AND a.status='pending' AND b.expires>? ORDER BY a.created_at""",
            (caller.session, caller.authority, time.time()),
        ).fetchall()
    return [dict(row) | {"arguments": json.loads(row["arguments"])} for row in rows]


def claim(row: dict) -> bool:
    return storage.claim_bound_approval(row)


def finish(token: str, status: str, result: str, *, pending: bool = False, record_history: bool = False) -> bool:
    with storage.connection() as db:
        old = "pending" if pending else "processing"
        changed = db.execute(
            "UPDATE approvals SET status=?,result=? WHERE id=? AND status=?", (status, result, token, old)
        ).rowcount
        if changed and record_history:
            db.execute(
                """INSERT INTO messages(session_id,role,content,created_at)
                       SELECT session_id,'assistant',?,? FROM approvals WHERE id=?""",
                (result, storage.now(), token),
            )
    return bool(changed)


def recover() -> None:
    """Legacy pending rows lack authority; dead processing claims cannot be replayed."""
    with storage.connection() as db:
        db.execute("""UPDATE approvals SET status='expired',result='Approval requires a fresh request.'
                   WHERE status='pending' AND NOT EXISTS
                   (SELECT 1 FROM mcp_approval_bindings WHERE id=approvals.id)""")
        _invalidate_pending(db, "b.expires<=?", (time.time(),), "Approval expired. Request it again.")
        rows = db.execute("""SELECT a.id,b.claim_pid,b.claim_started FROM approvals a
                           LEFT JOIN mcp_approval_bindings b ON a.id=b.id WHERE a.status='processing'""").fetchall()
    for row in rows:
        try:
            alive = (
                row["claim_pid"] is not None
                and abs(psutil.Process(row["claim_pid"]).create_time() - row["claim_started"]) < 0.1
            )
        except (psutil.NoSuchProcess, TypeError):
            alive = False
        except psutil.AccessDenied:
            alive = True
        if not alive:
            finish(row["id"], "unknown", UNCERTAIN)
    from .lifecycle import recover as recover_executions

    recover_executions()


def enabled(tool_id: str) -> bool:
    with storage.connection() as db:
        row = db.execute("SELECT enabled FROM tool_preferences WHERE tool_id=?", (tool_id,)).fetchone()
    return row is None or bool(row["enabled"])


def set_enabled(tool_id: str, enabled: bool) -> None:
    with storage.connection() as db:
        db.execute(
            "INSERT INTO tool_preferences VALUES(?,?) ON CONFLICT(tool_id) DO UPDATE SET enabled=excluded.enabled",
            (tool_id, int(enabled)),
        )
        # Invalidate outstanding approvals when a tool is disabled or re-enabled.
        db.execute("UPDATE mcp_permissions SET revision=? WHERE tool_id=?", (uuid4().hex, tool_id))
        _invalidate_pending(db, "b.tool_id=?", (tool_id,), "Tool availability changed.")


def server_enabled(server_id: str) -> bool:
    with storage.connection() as db:
        row = db.execute("SELECT enabled FROM mcp_connection_preferences WHERE server_id=?", (server_id,)).fetchone()
    return row is None or bool(row["enabled"])


def set_server_enabled(server_id: str, enabled: bool) -> None:
    with storage.connection() as db:
        db.execute(
            "INSERT INTO mcp_connection_preferences VALUES(?,?) ON CONFLICT(server_id) DO UPDATE SET enabled=excluded.enabled",
            (server_id, int(enabled)),
        )
        if not enabled:
            _invalidate_pending(
                db, "substr(b.tool_id,1,?)=?", (len(server_id) + 2, server_id + "__"), "Server disconnected."
            )


def issue_dispatch(nonce: str, execution_id: str, tool_id: str, args: dict) -> None:
    with storage.connection() as db:
        db.execute("DELETE FROM mcp_dispatch_tokens WHERE expires<=?", (time.time(),))
        added = db.execute(
            "INSERT INTO mcp_dispatch_tokens SELECT ?,?,?,?,? WHERE EXISTS "
            "(SELECT 1 FROM tool_executions WHERE id=? AND tool_id=? AND state='executing' AND permission_decision='allow')",
            (nonce, execution_id, tool_id, digest(args), time.time() + 30, execution_id, tool_id),
        ).rowcount
        if not added:
            from .types import ToolError

            raise ToolError("permission_denied", "denied")


def claim_dispatch(nonce: str, tool_id: str, args: dict) -> bool:
    with storage.connection() as db:
        changed = db.execute(
            "DELETE FROM mcp_dispatch_tokens WHERE nonce=? AND tool_id=? AND args_digest=? AND expires>? "
            "AND EXISTS(SELECT 1 FROM tool_executions e WHERE e.id=execution_id AND e.tool_id=? "
            "AND e.state='executing' AND e.permission_decision='allow')",
            (nonce, tool_id, digest(args), time.time(), tool_id),
        ).rowcount
    return bool(changed)
