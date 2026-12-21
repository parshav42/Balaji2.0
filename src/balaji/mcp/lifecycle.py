"""Durable execution transitions and bounded, cancellable native work."""

from __future__ import annotations

import asyncio
import inspect
import os
import time
from collections.abc import Callable
from concurrent.futures import Future, TimeoutError
from dataclasses import replace
from threading import BoundedSemaphore, Lock, Thread, local
from uuid import uuid4

import psutil

from balaji import storage
from balaji.inference_types import Cancellation, Cancelled

from .types import Caller, Outcome, ToolError

TERMINAL = {"completed", "denied", "failed", "timed_out", "cancelled", "verification_failed", "unverified"}
TRANSITIONS = {
    "requested": {"validating"},
    "validating": {"authorizing"},
    "authorizing": {"approved", "awaiting_approval"},
    "awaiting_approval": {"approved"},
    "approved": {"executing"},
    "executing": {"verifying"},
    "verifying": {"completed", "verification_failed", "unverified"},
}
FAILURES = {"denied", "failed", "timed_out", "cancelled"}
_active: dict[str, tuple[Caller, Cancellation]] = {}
_lock = Lock()
_slots = BoundedSemaphore(2)
_worker = local()


def recursive() -> bool:
    return getattr(_worker, "executing", False)


def cancel_execution(execution_id: str, caller: Caller) -> bool:
    with _lock:
        active = _active.get(execution_id)
    if active is None or active[0] != caller:
        return False
    active[1].cancel()
    return True


class Execution:
    def __init__(
        self,
        caller: Caller,
        tool_id: str,
        cancel: Cancellation,
        *,
        execution_id: str | None = None,
        native: bool = False,
        progress: Callable[[dict], None] | None = None,
    ) -> None:
        self.id = execution_id or uuid4().hex
        self.caller, self.cancel, self.native = caller, cancel, native
        self.started = time.monotonic()
        self.progress = progress
        if execution_id is None:
            with storage.connection() as db:
                db.execute(
                    "INSERT INTO tool_executions(id,session_id,tool_id,state,created_at,updated_at,native) VALUES(?,?,?,?,?,?,?)",
                    (self.id, caller.session, tool_id, "requested", storage.now(), storage.now(), int(native)),
                )
                db.execute(
                    "INSERT INTO tool_events(execution_id,state,timestamp) VALUES(?,?,?)",
                    (self.id, "requested", storage.now()),
                )
        if execution_id is None and progress:
            progress({"execution_id": self.id, "state": "requested"})
        with storage.connection() as db:
            db.execute(
                "UPDATE tool_executions SET owner_pid=?,owner_started=? WHERE id=?",
                (os.getpid(), psutil.Process().create_time(), self.id),
            )
        with _lock:
            _active[self.id] = (caller, cancel)

    def transition(self, status: str, *, error: str | None = None, verification: str = "not_run") -> None:
        with storage.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT state,duration_ms FROM tool_executions WHERE id=?", (self.id,)).fetchone()
            if not row or row["state"] in TERMINAL or status not in TRANSITIONS.get(row["state"], set()) | FAILURES:
                raise RuntimeError("Invalid execution transition")
            duration = row["duration_ms"] + int((time.monotonic() - self.started) * 1000)
            self.started = time.monotonic()
            db.execute(
                "UPDATE tool_executions SET state=?,updated_at=?,duration_ms=?,error=?,verification=? WHERE id=?",
                (status, storage.now(), duration, error, verification, self.id),
            )
            db.execute(
                "INSERT INTO tool_events(execution_id,state,timestamp) VALUES(?,?,?)", (self.id, status, storage.now())
            )
            if status in {"approved", "denied", "awaiting_approval"}:
                decision = {"approved": "allow", "denied": "deny", "awaiting_approval": "ask"}[status]
                db.execute("UPDATE tool_executions SET permission_decision=? WHERE id=?", (decision, self.id))
                if status == "awaiting_approval" or row["state"] == "awaiting_approval":
                    db.execute("UPDATE tool_executions SET approval_status=? WHERE id=?", (status, self.id))
        if self.progress:
            self.progress(
                {"execution_id": self.id, "state": status, "duration_ms": duration, "verification": verification}
            )

    def result(
        self, outcome: Outcome, status: str, *, error: str | None = None, verification: str = "not_run"
    ) -> Outcome:
        self.transition(status, error=error, verification=verification)
        self.release()
        with storage.connection() as db:
            row = db.execute("SELECT duration_ms,tool_id FROM tool_executions WHERE id=?", (self.id,)).fetchone()
        return replace(
            outcome,
            execution_id=self.id,
            duration_ms=row["duration_ms"],
            state=status,
            verification=verification,
            error=error,
            tool_id=row["tool_id"],
        )

    def release(self) -> None:
        with _lock:
            _active.pop(self.id, None)


def history(limit: int = 50, *, session: str | None = None, tool_id: str | None = None) -> list[dict]:
    with storage.connection() as db:
        rows = db.execute(
            """SELECT * FROM tool_executions WHERE (? IS NULL OR session_id=?) AND
                          (? IS NULL OR tool_id=?) ORDER BY rowid DESC LIMIT ?""",
            (session, session, tool_id, tool_id, max(1, min(limit, 200))),
        ).fetchall()
        return [dict(row) for row in rows]


def details(execution_id: str) -> dict | None:
    with storage.connection() as db:
        row = db.execute("SELECT * FROM tool_executions WHERE id=?", (execution_id,)).fetchone()
        if not row:
            return None
        return dict(row) | {
            "events": [
                dict(event)
                for event in db.execute(
                    "SELECT state,timestamp FROM tool_events WHERE execution_id=? ORDER BY id", (execution_id,)
                )
            ]
        }


def prune(days: int) -> None:
    if days < 1:
        raise ValueError("Retention must be positive")
    with storage.connection() as db:
        db.execute(
            "DELETE FROM tool_executions WHERE state IN ('completed','denied','failed','timed_out','cancelled',"
            "'verification_failed','unverified') AND julianday(updated_at) < julianday('now',?)",
            (f"-{days} days",),
        )
        db.execute("DELETE FROM mcp_audit WHERE julianday(timestamp) < julianday('now',?)", (f"-{days} days",))


def run_native(handler: Callable, cancel: Cancellation, timeout: float):
    """Bound workers, including handlers that ignore cooperative cancellation."""
    if recursive():
        raise ToolError("recursive_tool_call", "denied")
    deadline = time.monotonic() + timeout
    # Allow brief overlap between reads without growing the worker pool.
    queue_until = min(deadline, time.monotonic() + 0.25)
    while not _slots.acquire(timeout=max(0, min(0.02, queue_until - time.monotonic()))):
        if cancel.cancelled:
            raise ToolError("mcp_cancelled", "cancelled")
        if time.monotonic() >= queue_until:
            raise ToolError("tool_busy")
    future: Future = Future()

    def work() -> None:
        _worker.executing = True
        failure: BaseException | None = None
        result = None
        try:
            cancel.check()
            result = handler()
            if inspect.isawaitable(result):

                async def wait():
                    task = asyncio.ensure_future(result)
                    while not task.done():
                        if cancel.cancelled:
                            task.cancel()
                            await asyncio.gather(task, return_exceptions=True)
                            raise Cancelled()
                        await asyncio.wait({task}, timeout=0.02)
                    return task.result()

                result = asyncio.run(wait())
        except BaseException as exc:  # noqa: BLE001 - release bounded worker even when interrupted.
            failure = exc
        finally:
            _worker.executing = False
            _slots.release()
        if failure is not None:
            future.set_exception(failure)
        else:
            future.set_result(result)

    Thread(target=work, name="balaji-tool", daemon=True).start()
    try:
        while True:
            if cancel.cancelled:
                raise ToolError("mcp_cancelled", "cancelled", dispatched=True)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                cancel.cancel()
                raise ToolError("mcp_timeout", dispatched=True)
            try:
                return future.result(timeout=min(0.02, remaining))
            except TimeoutError:
                if future.done():
                    raise ToolError("tool_handler_failed", dispatched=True) from None
            except Cancelled:
                raise ToolError("mcp_cancelled", "cancelled", dispatched=True) from None
            except ToolError as exc:
                if exc.status == "denied" and str(exc) in {
                    "filesystem_scope_denied",
                    "filesystem_root_protected",
                    "unsupported_or_oversized_file",
                    "unsupported_file_type",
                    "oversized_file",
                    "sensitive_or_empty_memory",
                    "permission_denied",
                }:
                    raise ToolError(str(exc), "denied") from None
                raise ToolError("tool_handler_failed", dispatched=True) from None
            except Exception:  # noqa: BLE001 - redact native handler diagnostics.
                raise ToolError("tool_handler_failed", dispatched=True) from None
    except KeyboardInterrupt:
        cancel.cancel()
        raise ToolError("mcp_cancelled", "cancelled", dispatched=True) from None


def recover() -> None:
    """Close expired pending and orphaned running executions without replaying work."""
    with storage.connection() as db:
        rows = db.execute(
            "SELECT id,state,owner_pid,owner_started,created_at FROM tool_executions WHERE state NOT IN "
            "('completed','denied','failed','timed_out','cancelled','verification_failed','unverified')"
        ).fetchall()
        for row in rows:
            if row["state"] == "awaiting_approval":
                bound = db.execute(
                    "SELECT a.status,b.expires FROM mcp_approval_bindings b JOIN approvals a ON a.id=b.id "
                    "WHERE b.execution_id=?",
                    (row["id"],),
                ).fetchone()
                if bound and (
                    bound["status"] == "processing" or bound["status"] == "pending" and bound["expires"] > time.time()
                ):
                    continue
                if bound is None:
                    # An agent may still be about to persist its approval in add_turn.
                    from datetime import datetime

                    if time.time() - datetime.fromisoformat(row["created_at"]).timestamp() < 600:
                        continue
            else:
                try:
                    if (
                        row["owner_pid"]
                        and abs(psutil.Process(row["owner_pid"]).create_time() - row["owner_started"]) < 0.1
                    ):
                        continue
                except (psutil.NoSuchProcess, TypeError):
                    pass
                except psutil.AccessDenied:
                    continue
            changed = db.execute(
                "UPDATE tool_executions SET state='failed',error='interrupted_or_expired',updated_at=? "
                "WHERE id=? AND state=?",
                (storage.now(), row["id"], row["state"]),
            ).rowcount
            if changed:
                db.execute(
                    "INSERT INTO tool_events(execution_id,state,timestamp) VALUES(?,'failed',?)",
                    (row["id"], storage.now()),
                )


def health_snapshot() -> dict[str, dict]:
    """Return bounded recent execution health and observed latency from metadata only."""
    with storage.connection() as db:
        rows = db.execute(
            "SELECT tool_id,state,duration_ms FROM tool_executions WHERE state IN "
            "('completed','unverified','failed','timed_out','verification_failed') "
            "ORDER BY rowid DESC LIMIT 200"
        ).fetchall()
    samples: dict[str, list] = {}
    for row in rows:
        group = samples.setdefault(row["tool_id"], [])
        if len(group) < 10:
            group.append(row)
    return {
        tool_id: {
            "samples": len(group),
            "failures": sum(row["state"] not in {"completed", "unverified"} for row in group),
            "mean_duration_ms": round(sum(row["duration_ms"] for row in group) / len(group), 2),
        }
        for tool_id, group in samples.items()
    }
