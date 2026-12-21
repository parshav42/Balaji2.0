"""SQLite persistence for notes, tasks, conversations, approvals, and RAG chunks."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from . import config


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    config.private_directory(config.DB_PATH.parent)
    # Create the database privately before SQLite opens it. Existing databases
    # are kept and their owner permissions tightened on POSIX.
    try:
        descriptor = os.open(config.DB_PATH, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        pass
    else:
        os.close(descriptor)
    if os.name == "posix":
        config.DB_PATH.chmod(0o600)
    conn = sqlite3.connect(config.DB_PATH, timeout=10)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        with conn:
            yield conn
    finally:
        conn.close()


def init_db() -> None:
    with connection() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS application_workflows (
          desktop_id TEXT PRIMARY KEY, entry_hash TEXT NOT NULL, task TEXT NOT NULL,
          strategy TEXT NOT NULL, last_verified TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS notes (
          id INTEGER PRIMARY KEY AUTOINCREMENT, fact TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tasks (
          id INTEGER PRIMARY KEY AUTOINCREMENT, description TEXT NOT NULL,
          completed INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS conversation_refs (
          owner TEXT NOT NULL, session TEXT NOT NULL, kind TEXT NOT NULL, value TEXT NOT NULL,
          expires REAL NOT NULL, PRIMARY KEY(owner,session,kind));
        CREATE TABLE IF NOT EXISTS messages (
          id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL,
          role TEXT NOT NULL CHECK(role IN ('user','assistant')),
          content TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, id);
        CREATE TABLE IF NOT EXISTS documents (
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS chunks (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
          page INTEGER, chunk_no INTEGER NOT NULL, content TEXT NOT NULL,
          embedding TEXT);
        CREATE INDEX IF NOT EXISTS idx_chunks_document ON chunks(document_id);
        CREATE TABLE IF NOT EXISTS approvals (
          id TEXT PRIMARY KEY, session_id TEXT NOT NULL, tool_name TEXT NOT NULL,
          arguments TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
          result TEXT, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS indexed_files (
          path TEXT PRIMARY KEY, root TEXT NOT NULL, digest TEXT NOT NULL,
          document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS workflows (
          name TEXT PRIMARY KEY, definition TEXT NOT NULL, fingerprint TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS scheduled_jobs (
          id TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, payload TEXT NOT NULL,
          due REAL NOT NULL, timezone TEXT NOT NULL, recurrence TEXT NOT NULL, missed TEXT NOT NULL,
          state TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS scheduled_runs (
          id TEXT PRIMARY KEY, job_id TEXT NOT NULL REFERENCES scheduled_jobs(id) ON DELETE CASCADE,
          scheduled_at REAL NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, state TEXT NOT NULL,
          execution_id TEXT, UNIQUE(job_id, scheduled_at));
        CREATE TABLE IF NOT EXISTS workflow_runs (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL, state TEXT NOT NULL,
          step INTEGER NOT NULL DEFAULT 0, execution_ids TEXT NOT NULL DEFAULT '[]');
        CREATE TABLE IF NOT EXISTS episodes (
          id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, summary TEXT NOT NULL,
          created_at TEXT NOT NULL, expires_at REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS mcp_servers (
          id TEXT PRIMARY KEY, configuration TEXT NOT NULL, approved TEXT, revision TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS mcp_permissions (
          tool_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, mode TEXT NOT NULL, revision TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS mcp_approval_bindings (
          id TEXT PRIMARY KEY REFERENCES approvals(id) ON DELETE CASCADE,
          caller TEXT NOT NULL, tool_id TEXT NOT NULL, fingerprint TEXT NOT NULL,
          args_digest TEXT NOT NULL, scope TEXT NOT NULL, destination TEXT NOT NULL, policy_revision TEXT NOT NULL,
          expires REAL NOT NULL, claim_pid INTEGER, claim_started REAL);
        CREATE TABLE IF NOT EXISTS mcp_browser_callers (
          digest TEXT PRIMARY KEY, expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS tool_executions (
          id TEXT PRIMARY KEY, session_id TEXT NOT NULL, tool_id TEXT NOT NULL, state TEXT NOT NULL,
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL, duration_ms INTEGER NOT NULL DEFAULT 0,
          verification TEXT NOT NULL DEFAULT 'not_run', error TEXT, native INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS tool_events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, execution_id TEXT NOT NULL REFERENCES tool_executions(id) ON DELETE CASCADE,
          state TEXT NOT NULL, timestamp TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tool_preferences (tool_id TEXT PRIMARY KEY, enabled INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS mcp_connection_preferences (server_id TEXT PRIMARY KEY, enabled INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS mcp_dispatch_tokens (
          nonce TEXT PRIMARY KEY, execution_id TEXT NOT NULL REFERENCES tool_executions(id) ON DELETE CASCADE,
          tool_id TEXT NOT NULL, args_digest TEXT NOT NULL, expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS mcp_audit (
          id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT NOT NULL, request_id TEXT NOT NULL,
          server_id TEXT NOT NULL, tool_id TEXT NOT NULL, reason TEXT NOT NULL,
          outcome TEXT NOT NULL, latency_ms INTEGER NOT NULL);
        """)
        db.execute("BEGIN IMMEDIATE")
        for table, column, definition in (
            ("notes", "normalized", "TEXT"),
            ("notes", "expires_at", "REAL"),
            ("notes", "updated_at", "TEXT"),
            ("mcp_approval_bindings", "execution_id", "TEXT"),
            ("mcp_permissions", "expires", "REAL"),
            ("tool_executions", "permission_decision", "TEXT NOT NULL DEFAULT 'pending'"),
            ("tool_executions", "approval_status", "TEXT NOT NULL DEFAULT 'not_required'"),
            ("tool_executions", "owner_pid", "INTEGER"),
            ("tool_executions", "owner_started", "REAL"),
        ):
            if column not in {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}:
                db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def add_message(session: str, role: str, content: str) -> None:
    if role not in ("user", "assistant"):
        raise ValueError("Invalid conversation role")
    with connection() as db:
        db.execute(
            "INSERT INTO messages(session_id,role,content,created_at) VALUES(?,?,?,?)", (session, role, content, now())
        )


def add_turn(session: str, question: str, answer: str, pending: dict | None = None) -> None:
    from .rag import sensitive_content

    question = "[Sensitive content omitted]" if sensitive_content(question) else question
    answer = "[Sensitive content omitted]" if sensitive_content(answer) else answer
    timestamp = now()
    with connection() as db:
        db.executemany(
            "INSERT INTO messages(session_id,role,content,created_at) VALUES(?,?,?,?)",
            [(session, "user", question, timestamp), (session, "assistant", answer, timestamp)],
        )
        if pending:
            insert_pending(db, session, pending, timestamp)


def insert_pending(db: sqlite3.Connection, session: str, pending: dict, timestamp: str | None = None) -> None:
    db.execute(
        "INSERT INTO approvals(id,session_id,tool_name,arguments,created_at) VALUES(?,?,?,?,?)",
        (pending["id"], session, pending["tool_name"], json.dumps(pending["arguments"]), timestamp or now()),
    )
    if binding := pending.get("_binding"):
        db.execute(
            """INSERT INTO mcp_approval_bindings
                   (id,caller,tool_id,fingerprint,args_digest,scope,destination,policy_revision,expires,execution_id)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (
                pending["id"],
                binding["caller"],
                binding["tool_id"],
                binding["fingerprint"],
                binding["args_digest"],
                binding["scope"],
                binding["destination"],
                binding["policy_revision"],
                binding["expires"],
                binding.get("execution_id"),
            ),
        )


def history(session: str, limit: int = 16) -> list[dict]:
    with connection() as db:
        rows = db.execute(
            "SELECT role,content FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?", (session, limit)
        ).fetchall()
    from .rag import sensitive_content

    terms = config.load_settings().sensitive_content_terms
    return [
        {
            "role": r["role"],
            "content": "[Sensitive content omitted]" if sensitive_content(r["content"], terms) else r["content"],
        }
        for r in reversed(rows)
    ]


def clear_history(session: str) -> None:
    with connection() as db:
        db.execute("DELETE FROM messages WHERE session_id=?", (session,))
        db.execute("DELETE FROM conversation_refs WHERE session=?", (session,))


def add_note(fact: str, expires_at: float | None = None) -> int:
    normalized = " ".join(fact.casefold().split())
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute(
            "SELECT id FROM notes WHERE (normalized=? OR (normalized IS NULL AND lower(trim(fact))=?)) "
            "AND (expires_at IS NULL OR expires_at>?) LIMIT 1",
            (normalized, normalized, time.time()),
        ).fetchone()
        if existing:
            return existing["id"]
        cur = db.execute(
            "INSERT INTO notes(fact,created_at,normalized,expires_at,updated_at) VALUES(?,?,?,?,?)",
            (fact, now(), normalized, expires_at, now()),
        )
        assert cur.lastrowid is not None
        return cur.lastrowid


def notes(keyword: str = "", limit: int = 30) -> list[dict]:
    with connection() as db:
        rows = db.execute(
            "SELECT id,fact,created_at FROM notes WHERE fact LIKE ? AND (expires_at IS NULL OR expires_at>?) ORDER BY id DESC LIMIT ?",
            (f"%{keyword}%", time.time(), limit),
        ).fetchall()
    from .rag import sensitive_content

    terms = config.load_settings().sensitive_content_terms
    return [dict(r) for r in rows if not sensitive_content(r["fact"], terms)]


def add_task(description: str) -> int:
    with connection() as db:
        cur = db.execute("INSERT INTO tasks(description,created_at) VALUES(?,?)", (description, now()))
        assert cur.lastrowid is not None
        return cur.lastrowid


def tasks(include_done: bool = False) -> list[dict]:
    with connection() as db:
        sql = "SELECT id,description,completed,created_at FROM tasks"
        if not include_done:
            sql += " WHERE completed=0"
        rows = db.execute(sql + " ORDER BY id DESC LIMIT 100").fetchall()
    return [dict(r) for r in rows]


def finish_task(task_id: int) -> bool:
    with connection() as db:
        cur = db.execute("UPDATE tasks SET completed=1 WHERE id=? AND completed=0", (task_id,))
        return cur.rowcount > 0


def add_document(name: str, chunks: list[tuple[int | None, int, str, list | None]]) -> int:
    with connection() as db:
        cur = db.execute("INSERT INTO documents(name,created_at) VALUES(?,?)", (name, now()))
        assert cur.lastrowid is not None
        doc_id = cur.lastrowid
        db.executemany(
            "INSERT INTO chunks(document_id,page,chunk_no,content,embedding) VALUES(?,?,?,?,?)",
            [
                (doc_id, page, number, content, json.dumps(embedding) if embedding is not None else None)
                for page, number, content, embedding in chunks
            ],
        )
        return doc_id


def documents() -> list[dict]:
    with connection() as db:
        rows = db.execute("""SELECT d.id,d.name,d.created_at,COUNT(c.id) as chunks
                             FROM documents d LEFT JOIN chunks c ON c.document_id=d.id
                             GROUP BY d.id ORDER BY d.id DESC""").fetchall()
    return [dict(r) for r in rows]


def iter_chunks() -> Iterator[dict]:
    settings = config.load_settings()
    roots = set(settings.index_roots)
    approved = [Path(root) for root in settings.file_roots]
    with connection() as db:
        cursor = db.execute("""SELECT c.id,c.page,c.chunk_no,c.content,c.embedding,d.name,i.path,i.root
                      FROM chunks c JOIN documents d ON d.id=c.document_id
                      LEFT JOIN indexed_files i ON i.document_id=d.id ORDER BY c.id DESC LIMIT 3000""")
        for row in cursor:
            if row["root"] and (
                row["root"] not in roots or not any(Path(row["path"]).is_relative_to(root) for root in approved)
            ):
                continue
            yield dict(row)


def all_chunks() -> list[dict]:
    return list(iter_chunks())


def create_approval(token: str, session: str, name: str, args: dict) -> None:
    with connection() as db:
        db.execute(
            "INSERT INTO approvals(id,session_id,tool_name,arguments,created_at) VALUES(?,?,?,?,?)",
            (token, session, name, json.dumps(args), now()),
        )


def pending_approvals(session: str) -> list[dict]:
    with connection() as db:
        rows = db.execute(
            "SELECT * FROM approvals WHERE session_id=? AND status='pending' ORDER BY created_at", (session,)
        ).fetchall()
    return [dict(r) | {"arguments": json.loads(r["arguments"])} for r in rows]


def claim_approval(token: str) -> dict | None:
    """Legacy unbound requests cannot be claimed. Use the trusted dispatcher."""
    with connection() as db:
        row = db.execute("SELECT status,result FROM approvals WHERE id=?", (token,)).fetchone()
        if row is None:
            return None
        if row["status"] == "pending":
            return {"id": token, "status": "denied", "result": "Fresh, bound approval required."}
        return {"id": token, "status": row["status"], "result": row["result"]}


def claim_bound_approval(row: dict) -> bool:
    """Atomically claim an exact bound approval; no transaction survives dispatch."""
    import psutil

    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        permission_row = db.execute(
            "SELECT revision FROM mcp_permissions WHERE tool_id=?", (row["tool_id"],)
        ).fetchone()
        revision = permission_row["revision"] if permission_row else "default"
        if revision != row["policy_revision"]:
            return False
        matched = db.execute(
            """UPDATE approvals SET status='processing' WHERE id=? AND status='pending'
                     AND session_id=? AND arguments=? AND tool_name=? AND EXISTS
                     (SELECT 1 FROM mcp_approval_bindings WHERE id=approvals.id AND caller=? AND tool_id=?
                      AND fingerprint=? AND args_digest=? AND scope=? AND destination=? AND policy_revision=? AND expires>?)""",
            (
                row["id"],
                row["session_id"],
                row["arguments_json"],
                row["tool_name"],
                row["caller"],
                row["tool_id"],
                row["fingerprint"],
                row["args_digest"],
                row["scope"],
                row["destination"],
                row["policy_revision"],
                time.time(),
            ),
        ).rowcount
        if not matched:
            return False
        db.execute(
            "UPDATE mcp_approval_bindings SET claim_pid=?,claim_started=? WHERE id=?",
            (os.getpid(), psutil.Process().create_time(), row["id"]),
        )
        return True


def finish_approval(token: str, status: str, result: str) -> None:
    with connection() as db:
        db.execute(
            "UPDATE approvals SET status=?, result=? WHERE id=? AND status='processing'", (status, result, token)
        )


def reject_approval(token: str) -> dict | None:
    with connection() as db:
        row = db.execute("SELECT * FROM approvals WHERE id=?", (token,)).fetchone()
        if row is None:
            return None
        if row["status"] == "pending":
            db.execute(
                "UPDATE approvals SET status='rejected',result=? WHERE id=? AND status='pending'",
                ("Request rejected by user.", token),
            )
            return {
                "id": token,
                "status": "rejected",
                "result": "Request rejected by user.",
                "session_id": row["session_id"],
            }
        return {"id": token, "status": row["status"], "result": row["result"]}


def has_documents() -> bool:
    with connection() as db:
        return db.execute("SELECT 1 FROM documents LIMIT 1").fetchone() is not None


def has_embeddings() -> bool:
    with connection() as db:
        return db.execute("SELECT 1 FROM chunks WHERE embedding IS NOT NULL LIMIT 1").fetchone() is not None
