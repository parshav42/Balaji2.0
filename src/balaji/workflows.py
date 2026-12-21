"""Declarative operator-created workflows. Each step uses the central dispatcher."""

from __future__ import annotations

import json
import re
from uuid import uuid4

from balaji import storage
from balaji.capabilities import load
from balaji.inference_types import Cancellation, Cancelled
from balaji.mcp import dispatcher
from balaji.mcp.sdk import inventory
from balaji.mcp.types import Caller, Outcome, digest, validate_arguments, validate_schema


def register(definition: dict) -> str:
    load()
    name = definition.get("name", "")
    steps = definition.get("steps")
    schema = definition.get("input_schema", {"type": "object", "additionalProperties": False})
    if (
        not isinstance(name, str)
        or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name)
        or not isinstance(steps, list)
        or not 1 <= len(steps) <= 8
    ):
        raise ValueError("Workflow requires a unique name and one to eight steps")
    validate_schema(schema)
    permissions: set[str] = set()
    for step in steps:
        if (
            not isinstance(step, dict)
            or set(step) - {"tool", "arguments", "require_verified"}
            or not isinstance(step.get("arguments", {}), dict)
        ):
            raise ValueError("Each step needs an exact tool ID and JSON arguments")
        tool = inventory.get(step.get("tool", ""))
        if not tool:
            raise ValueError("Discover and register all workflow tools first")
        # Bind implementation identity so a changed extension cannot inherit a reviewed workflow.
        step["fingerprint"] = tool.fingerprint
        permissions.update(tool.required_permissions)
    payload = {
        "name": name,
        "description": str(definition.get("description", ""))[:500],
        "input_schema": schema,
        "steps": steps,
        "permissions": sorted(permissions),
    }
    with storage.connection() as db:
        db.execute(
            "INSERT INTO workflows VALUES(?,?,?,?) ON CONFLICT(name) DO UPDATE SET definition=excluded.definition,fingerprint=excluded.fingerprint",
            (name, json.dumps(payload), digest(payload), storage.now()),
        )
    return name


def list_workflows() -> list[dict]:
    with storage.connection() as db:
        return [json.loads(row["definition"]) for row in db.execute("SELECT definition FROM workflows ORDER BY name")]


def run(
    name: str,
    inputs: dict,
    caller: Caller,
    *,
    approval: dispatcher.Approval | None = None,
    cancel: Cancellation | None = None,
    automatic: bool = False,
    expected: str | None = None,
) -> Outcome:
    load()
    cancel = cancel or Cancellation()
    with storage.connection() as db:
        row = db.execute("SELECT definition,fingerprint FROM workflows WHERE name=?", (name,)).fetchone()
    if row is None or expected is not None and row["fingerprint"] != expected:
        return Outcome("denied", "Workflow unavailable or changed. Review the definition.")
    definition = json.loads(row["definition"])
    from jsonschema import Draft202012Validator

    if not Draft202012Validator(definition["input_schema"]).is_valid(inputs):
        return Outcome("denied", "Invalid workflow inputs.")
    execution_id = uuid4().hex
    with storage.connection() as db:
        db.execute(
            "INSERT INTO workflow_runs(id,name,created_at,state) VALUES(?,?,?,'running')",
            (execution_id, name, storage.now()),
        )
    ids: list[str] = []
    completed: list[str] = []
    status = "failed"
    try:
        for number, step in enumerate(definition["steps"], 1):
            cancel.check()
            tool = inventory.get(step["tool"])
            if not tool or tool.fingerprint != step["fingerprint"]:
                completed.append("Tool definition changed; review workflow.")
                break
            args = dict(step["arguments"])
            for key, value in args.items():
                if isinstance(value, dict) and set(value) == {"$input"}:
                    args[key] = inputs[value["$input"]]
            validate_arguments(tool, args)
            result = dispatcher.invoke(
                tool.id, args, caller, approval=approval, cancel=cancel, automatic=automatic, defer=False
            )
            ids.append(result.execution_id)
            completed.append(f"{number}. {tool.id}: {result.state or result.status}")
            with storage.connection() as db:
                db.execute(
                    "UPDATE workflow_runs SET step=?,execution_ids=? WHERE id=?",
                    (number, json.dumps(ids), execution_id),
                )
            if cancel.cancelled or result.state == "cancelled":
                status = "cancelled"
                break
            if not result.ok or step.get("require_verified", True) and result.verification != "verified":
                break
        else:
            status = "completed"
    except Cancelled:
        status = "cancelled"
    except (ValueError, KeyError, RuntimeError):
        completed.append("Workflow stopped during validation or execution.")
    finally:
        with storage.connection() as db:
            db.execute("UPDATE workflow_runs SET state=? WHERE id=?", (status, execution_id))
    return Outcome(
        "success" if status == "completed" else "cancelled" if status == "cancelled" else "failure",
        "\n".join(completed) or f"Workflow {status}.",
        {"run_id": execution_id, "execution_ids": ids},
        state=status,
    )
