"""Persistent timezone-aware reminders and authorized declarative schedules."""

from __future__ import annotations

import json
import logging
import os
import re
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from threading import Event, Lock, Thread
from uuid import uuid4
from zoneinfo import ZoneInfo

from . import config, storage, workflows
from .capabilities.scopedfs import schema
from .inference_types import Cancellation
from .mcp import state
from .mcp.sdk import register_native
from .mcp.types import Outcome

_active: dict[str, Cancellation] = {}
_lock = Lock()


def local_zone() -> ZoneInfo:
    value = config.load_settings().timezone or os.environ.get("TZ", "")
    if not value:
        path = Path("/etc/localtime").resolve()
        value = str(path).partition("/zoneinfo/")[2] or "UTC"
    try:
        return ZoneInfo(value)
    except (KeyError, ValueError):
        raise ValueError("Configure a valid IANA timezone") from None


def parse_time(value: str, zone: ZoneInfo) -> datetime:
    parsed = datetime.fromisoformat(value)
    return parsed.replace(tzinfo=zone) if parsed.tzinfo is None else parsed.astimezone(zone)


def natural_reminder(question: str) -> tuple[str, str] | None:
    relative = re.fullmatch(
        r"(?:balaji,?\s+)?remind me in (\d+|one|two|three|four|five|ten|fifteen|thirty) (seconds?|minutes?|hours?|days?) (?:to|about) (.+)",
        question.strip(),
        re.IGNORECASE,
    )
    if relative:
        amount, unit, title = relative.groups()
        words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ten": 10, "fifteen": 15, "thirty": 30}
        count = int(amount) if amount.isdecimal() else words[amount.lower()]
        seconds = count * {"second": 1, "minute": 60, "hour": 3600, "day": 86400}[unit.lower().rstrip("s")]
        if not 1 <= seconds <= 365 * 86400:
            raise ValueError("Choose a reminder within the next year")
        due = datetime.fromtimestamp(datetime.now(local_zone()).timestamp() + seconds, local_zone())
        return due.isoformat(), title
    match = re.fullmatch(
        r"(?:balaji,?\s+)?remind me (today|tomorrow) at (\d{1,2})(?::(\d{2}))?\s*(am|pm)? to (.+)",
        question.strip(),
        re.IGNORECASE,
    )
    if not match:
        return None
    day, hour, minute, period, text = match.groups()
    h, m = int(hour), int(minute or 0)
    if period:
        if not 1 <= h <= 12:
            raise ValueError("Invalid reminder hour")
        h = h % 12 + (12 if period.lower() == "pm" else 0)
    now = datetime.now(local_zone())
    due = (now + timedelta(days=day.lower() == "tomorrow")).replace(hour=h, minute=m, second=0, microsecond=0)
    return due.isoformat(), text


def add(
    kind: str, title: str, due: str, recurrence: str = "once", missed: str = "run", payload: dict | None = None
) -> str:
    if (
        kind not in {"reminder", "workflow"}
        or recurrence not in {"once", "daily", "weekly"}
        or missed not in {"run", "skip"}
    ):
        raise ValueError("Unsupported schedule type")
    title = title.strip()
    if not 1 <= len(title) <= 500:
        raise ValueError("Reminder title must be 1–500 characters")
    zone = local_zone()
    timestamp = parse_time(due, zone).timestamp()
    if timestamp <= time.time():
        raise ValueError("Choose a future local time")
    identifier = uuid4().hex
    with storage.connection() as db:
        db.execute(
            "INSERT INTO scheduled_jobs(id,kind,title,payload,due,timezone,recurrence,missed,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (
                identifier,
                kind,
                title,
                json.dumps(payload or {}),
                timestamp,
                zone.key,
                recurrence,
                missed,
                storage.now(),
            ),
        )
    return identifier


def add_workflow(name: str, due: str, inputs: dict, recurrence: str = "once", missed: str = "run") -> str:
    with storage.connection() as db:
        row = db.execute("SELECT fingerprint FROM workflows WHERE name=?", (name,)).fetchone()
    if not row:
        raise ValueError("Workflow unavailable")
    return add("workflow", name, due, recurrence, missed, {"inputs": inputs, "fingerprint": row["fingerprint"]})


def list_jobs() -> list[dict]:
    with storage.connection() as db:
        return [
            dict(row)
            for row in db.execute(
                "SELECT id,kind,title,due,timezone,recurrence,missed,state FROM scheduled_jobs ORDER BY due LIMIT 100"
            )
        ]


def history() -> list[dict]:
    with storage.connection() as db:
        return [dict(row) for row in db.execute("SELECT * FROM scheduled_runs ORDER BY rowid DESC LIMIT 100")]


def cancel_job(identifier: str) -> bool:
    with storage.connection() as db:
        changed = db.execute(
            "UPDATE scheduled_jobs SET state='cancelled' WHERE id=? AND state IN ('pending','running')", (identifier,)
        ).rowcount
    with _lock:
        token = _active.get(identifier)
    if token:
        token.cancel()
    return bool(changed)


def recurring_due(due: float, timezone: str, recurrence: str, now: float) -> float:
    value = datetime.fromtimestamp(due, ZoneInfo(timezone))
    delta = timedelta(days=1 if recurrence == "daily" else 7)
    # Advance from the original wall-clock time, coalescing missed occurrences.
    days = max(0, (datetime.fromtimestamp(now, value.tzinfo).date() - value.date()).days)
    intervals = max(1, days // delta.days)
    value += delta * intervals
    while value.timestamp() <= now:
        value += delta
    return value.timestamp()


def recover() -> None:
    """An interrupted side effect is uncertain; never replay a claimed occurrence."""
    with storage.connection() as db:
        db.execute("UPDATE scheduled_jobs SET state='uncertain' WHERE state='running'")
        db.execute("UPDATE scheduled_runs SET state='uncertain',finished_at=? WHERE state='running'", (storage.now(),))


def tick(notify: Callable[[str], None], *, now: float | None = None) -> bool:
    instant = time.time() if now is None else now
    with storage.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT * FROM scheduled_jobs WHERE state='pending' AND due<=? ORDER BY due LIMIT 1", (instant,)
        ).fetchone()
        if not row:
            return False
        job = dict(row)
        run_id = uuid4().hex
        db.execute("UPDATE scheduled_jobs SET state='running' WHERE id=?", (job["id"],))
        db.execute(
            "INSERT INTO scheduled_runs(id,job_id,scheduled_at,started_at,state) VALUES(?,?,?,?,'running')",
            (run_id, job["id"], job["due"], storage.now()),
        )
    token = Cancellation()
    with _lock:
        _active[job["id"]] = token
    done = Event()

    def watch() -> None:
        while not done.wait(0.25):
            try:
                with storage.connection() as db:
                    current = db.execute("SELECT state FROM scheduled_jobs WHERE id=?", (job["id"],)).fetchone()
                if current is None or current["state"] == "cancelled":
                    token.cancel()
                    return
            except OSError:
                return

    worker = Thread(target=watch, daemon=True)
    worker.start()
    status, execution = "failed", None
    try:
        if job["missed"] == "skip" and instant - job["due"] > 60:
            status = "skipped"
        elif job["kind"] == "reminder":
            token.check()
            notify(job["title"])
            status = "completed"
        else:
            payload = json.loads(job["payload"])
            result = workflows.run(
                job["title"],
                payload["inputs"],
                state.local_caller("schedule"),
                cancel=token,
                automatic=True,
                expected=payload["fingerprint"],
            )
            status = "completed" if result.ok else "failed"
            execution = (result.data or {}).get("run_id")
    except (RuntimeError, OSError, ValueError):
        status = "cancelled" if token.cancelled else "failed"
    finally:
        done.set()
        worker.join(timeout=1)
        if token.cancelled and status != "completed":
            status = "cancelled"
        with _lock:
            _active.pop(job["id"], None)
        with storage.connection() as db:
            db.execute(
                "UPDATE scheduled_runs SET state=?,finished_at=?,execution_id=? WHERE id=?",
                (status, storage.now(), execution, run_id),
            )
            if job["recurrence"] != "once" and status != "cancelled":
                due = recurring_due(job["due"], job["timezone"], job["recurrence"], instant)
                db.execute(
                    "UPDATE scheduled_jobs SET due=?,state='pending' WHERE id=? AND state='running'", (due, job["id"])
                )
            else:
                db.execute("UPDATE scheduled_jobs SET state=? WHERE id=? AND state='running'", (status, job["id"]))
    return True


def remind(args: dict, cancel: Cancellation) -> Outcome:
    cancel.check()
    identifier = add("reminder", args["title"], args["due"], args.get("recurrence", "once"), args.get("missed", "run"))
    return Outcome("success", f"Reminder saved for {args['due']}: {args['title']}", {"id": identifier})


def verify_reminder(args: dict, result: Outcome, cancel: Cancellation) -> bool:
    cancel.check()
    with storage.connection() as db:
        return (
            db.execute(
                "SELECT 1 FROM scheduled_jobs WHERE id=? AND kind='reminder' AND title=?",
                ((result.data or {}).get("id"), args["title"].strip()),
            ).fetchone()
            is not None
        )


def register() -> None:
    register_native(
        namespace="schedule",
        name="reminder",
        version="1",
        description="Create a persistent local reminder",
        input_schema=schema(
            {
                "title": {"type": "string", "minLength": 1, "maxLength": 500},
                "due": {"type": "string", "maxLength": 64},
                "recurrence": {"type": "string", "enum": ["once", "daily", "weekly"]},
                "missed": {"type": "string", "enum": ["run", "skip"]},
            },
            ["title", "due"],
        ),
        output_schema={"type": "object"},
        permission="tasks.write",
        risk="MEDIUM",
        read=False,
        side_effect="reversible",
        handler=remind,
        verifier=verify_reminder,
        capabilities=("remind me", "schedule reminder"),
    )


def service(stop, notify: Callable[[str], None]) -> None:
    import fcntl

    config.private_directory(config.DATA_DIR)
    with (config.DATA_DIR / "scheduler.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        recover()
        while not stop.is_set():
            try:
                if tick(notify):
                    continue
            except (OSError, RuntimeError):
                logging.getLogger(__name__).warning("Scheduler could not process an occurrence; retrying.")
            stop.wait(1)


def stop_active() -> None:
    with storage.connection() as db:
        db.execute("UPDATE scheduled_jobs SET state='cancelled' WHERE state='running'")
    with _lock:
        tokens = tuple(_active.values())
    for token in tokens:
        token.cancel()
