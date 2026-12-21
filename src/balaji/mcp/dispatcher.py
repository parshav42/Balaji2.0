"""The single trusted entry point for agent-accessible MCP tools."""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock
from typing import Literal
from uuid import uuid4

from balaji import config, storage
from balaji.inference_types import Cancellation, Cancelled, InferenceError

from . import client, lifecycle, registry, state
from .catalog import BUILTINS
from .sdk import available, inventory
from .types import Caller, Mode, Outcome, Tool, ToolError, canonical, digest, validate_arguments

Approval = Callable[[str, dict], bool | Literal["once", "session", "always"]]
_session_grants: set[tuple[str, str, str, str, str]] = set()
_session_lock = Lock()

_MESSAGES = {
    "unknown_tool": "Rejected: unknown tool.",
    "sensitive_data_rejected": "Refused to store information that appears to contain credentials.",
    "permission_denied": "Permission denied. Review balaji permissions.",
    "automatic_permission_required": "This read requires explicit confirmation. Ask through chat or review permissions.",
    "confirmation_required": "This tool requires confirmation in terminal chat or the packaged dashboard.",
    "approval_binding_changed": "Approval no longer matches the current tool, arguments or permissions. Request it again.",
    "approval_expired_or_cancelled": "Approval expired or was cancelled. Request it again.",
    "unknown_server": "Rejected: unknown MCP server.",
    "server_not_approved": "MCP server is registered but not approved for execution.",
    "remote_network_blocked": "Remote MCP is blocked by the current offline or restricted network policy.",
    "tool_schema_changed": "The tool definition changed. Review permissions and request approval again.",
    "server_configuration_changed": "The server configuration changed. Review and approve it again.",
    "invalid_arguments": "Rejected: invalid tool arguments.",
    "unexpected_arguments": "Rejected: unexpected tool arguments.",
    "arguments_too_large": "Rejected: tool arguments exceed the size limit.",
    "filesystem_scope_denied": "Path is outside an approved non-sensitive directory.",
    "filesystem_root_protected": "The approved root itself is protected.",
    "unsupported_or_oversized_file": "File type or size is outside the safe limits.",
    "sensitive_or_empty_memory": "Memory is empty or appears to contain a credential.",
    "mcp_cancelled": "Local tool request cancelled.",
    "mcp_timeout": "MCP tool request timed out.",
    "mcp_busy": "MCP server is busy. Try again.",
    "insufficient_tool_resources": "Insufficient available RAM for this operation. Close other applications and try again.",
    "tool_busy": "Native tool workers are busy. Try again when the current requests finish.",
    "mcp_connection_unavailable": "MCP server is unavailable. Run balaji mcp doctor.",
    "mcp_connection_closed": "MCP server connection closed.",
    "mcp_request_failed": "MCP request failed. Run balaji mcp doctor.",
    "secure_credential_store_unavailable": "Secure credential storage is unavailable.",
    "remote_credential_missing": "The approved remote server has no stored authentication credential.",
}


@dataclass(frozen=True)
class Policy:
    mode: Mode
    revision: str
    reason: str


def _canonical(name: str) -> str:
    # Compatibility with previously emitted names is restricted to the packaged server.
    if name in BUILTINS:
        return BUILTINS[name].id
    return name


def _known(name: str) -> Tool | None:
    if name.partition("__")[0] in {"files", "linux", "memory", "documents", "browser", "workflows", "schedule"}:
        from balaji.capabilities import load

        load()
    return inventory.native(name)


def policy(tool: Tool) -> Policy:
    if not state.enabled(tool.id) or not available(tool):
        return Policy("deny", "unavailable", "tool_unavailable")
    rule = state.permission(tool.id)
    if rule:
        if rule.get("expires") is not None and rule["expires"] <= time.time():
            return Policy("deny", rule["revision"], "grant_expired")
        if rule["mode"] == "deny":
            return Policy("deny", rule["revision"], "explicit_denial")
        if rule["fingerprint"] != tool.fingerprint:
            return Policy("deny", rule["revision"], "grant_identity_changed")
        if tool.confirmation_required and rule["mode"] != "ask":
            return Policy(
                "ask" if tool.server == "builtin" else "deny", rule["revision"], "write_requires_confirmation"
            )
        return Policy(rule["mode"], rule["revision"], "operator_rule")
    from balaji.capabilities import is_packaged

    if is_packaged(tool):
        return Policy("ask" if tool.confirmation_required else "always", "default", "built_in_extension")
    if tool.server != "builtin":
        return Policy("deny", "default", "external_default_denial")
    if not tool.confirmation_required:
        return Policy("always", "default", "builtin_read")
    return Policy("ask", "default", "write_requires_confirmation")


def _session_key(tool: Tool, caller: Caller, rule: Policy) -> tuple[str, str, str, str, str]:
    return caller.authority, caller.session, tool.id, tool.fingerprint, rule.revision


def _session_allowed(tool: Tool, caller: Caller, rule: Policy) -> bool:
    with _session_lock:
        return _session_key(tool, caller, rule) in _session_grants


def _grant_session(tool: Tool, caller: Caller, rule: Policy) -> None:
    with _session_lock:
        if len(_session_grants) >= 1024:
            _session_grants.pop()
        _session_grants.add(_session_key(tool, caller, rule))


def _audit(request: str, tool: Tool | None, reason: str, outcome: str, started: float) -> None:
    state.audit(
        request,
        tool.server if tool else "unknown",
        tool.id if tool else "unknown",
        reason,
        outcome,
        int((time.monotonic() - started) * 1000),
    )


def _failure(exc: ToolError, tool: Tool | None = None) -> Outcome:
    if exc.dispatched and tool and tool.confirmation_required:
        return Outcome("unknown", state.UNCERTAIN)
    return Outcome(exc.status, _MESSAGES.get(str(exc), "MCP operation unavailable. Review the server and permissions."))


def _resolve(name: str, cancel: Cancellation, native: bool = False) -> Tool:
    canonical = _canonical(name)
    builtin = _known(canonical)
    if builtin and policy(builtin).mode == "deny":
        raise ToolError("permission_denied", "denied")
    if not builtin:
        rule = state.permission(canonical)
        if not rule or rule["mode"] == "deny":
            raise ToolError("unknown_tool" if not rule else "permission_denied", "denied")
    if builtin and (native or builtin.server != "builtin"):
        return builtin
    return client.resolve(canonical, cancel)


def schemas(question: str, caller: Caller, cancel: Cancellation | None = None) -> list[dict]:
    """Only include related, policy-eligible definitions; discovery itself never sees the prompt."""
    lowered = question.casefold()
    groups = {
        "time": r"\b(time|date|clock)\b",
        "tasks": r"\b(task|tasks|todo|to-do|reminder|checklist)\b",
        "memory": r"\b(remember|memory|memories|preference|forget)\b",
        "documents": r"\b(document|documents|resume|file|files|pdf|knowledge|search)\b",
        "system": r"\b(system|status|ram|cpu|gpu|performance)\b",
    }
    selected = [
        tool
        for tool in inventory.all()
        if inventory.native(tool.id)
        and not tool.hidden
        and (
            tool.server == "builtin"
            and re.search(groups.get(tool.scope.partition(".")[0], r"(?!)"), lowered)
            or any(
                re.search(r"(?<!\w)" + re.escape(capability.casefold()) + r"(?!\w)", lowered)
                for capability in (*tool.capabilities, tool.name)
            )
        )
        and policy(tool).mode != "deny"
    ]
    # External discovery is opt-in by mentioning an already authorized server/tool,
    # and cannot include schemas from servers with no per-tool permission.
    candidates: dict[str, set[str]] = {}
    for rule in state.permissions():
        server_id, _, name = rule["tool_id"].partition("__")
        if inventory.native(rule["tool_id"]) or server_id == "builtin" or rule["mode"] != "ask":
            continue
        if server_id in lowered or name.casefold() in lowered or name.replace("_", " ").casefold() in lowered:
            candidates.setdefault(server_id, set()).add(rule["tool_id"])
    for server_id, allowed in candidates.items():
        try:
            for tool in client.discover(server_id, cancel).capabilities:
                if tool.id in allowed and policy(tool).mode == "ask":
                    selected.append(tool)
        except ToolError:
            continue
    return [tool.model_schema() for tool in inventory.rank(selected)]


def _pending(tool: Tool, args: dict, caller: Caller, rule: Policy, execution: lifecycle.Execution) -> dict:
    expires = time.time() + state.APPROVAL_SECONDS
    return {
        "id": uuid4().hex,
        "tool_name": tool.display_name,
        "arguments": args,
        "destination": tool.destination,
        "scope": tool.scope,
        "tool_id": tool.id,
        "expires": expires,
        "execution_id": execution.id,
        "_binding": {
            "caller": caller.authority,
            "tool_id": tool.id,
            "fingerprint": tool.fingerprint,
            "args_digest": digest(args),
            "scope": tool.scope,
            "destination": tool.destination,
            "policy_revision": rule.revision,
            "expires": expires,
            "execution_id": execution.id,
        },
    }


def public_pending(pending: dict | None) -> dict | None:
    return {key: value for key, value in pending.items() if key != "_binding"} if pending else None


def _verify(tool: Tool, args: dict, result: Outcome, cancel: Cancellation, timeout: float) -> bool | None:
    if verifier := tool.verifier:
        return lifecycle.run_native(lambda: verifier(args, result, cancel), cancel, max(0.001, timeout))
    return None


def _failed_execution(execution: lifecycle.Execution, exc: ToolError, tool: Tool | None) -> Outcome:
    outcome = _failure(exc, tool)
    status = (
        "timed_out"
        if str(exc) == "mcp_timeout"
        else "cancelled"
        if exc.status == "cancelled"
        else "denied"
        if exc.status == "denied"
        else "failed"
    )
    return execution.result(outcome, status, error=str(exc))


def _dispatch(
    tool: Tool,
    args: dict,
    cancel: Cancellation,
    request: str,
    started: float,
    revision: str,
    execution: lifecycle.Execution,
) -> Outcome:
    local_cancel = Cancellation()
    deadline = time.monotonic() + tool.timeout
    try:

        def before_send() -> None:
            current = policy(tool)
            if current.revision != revision or current.mode == "deny":
                raise ToolError("permission_denied", "denied")
            if cancel.cancelled:
                raise ToolError("mcp_cancelled", "cancelled")
            if inventory.native(tool.id) is None or tool.server == "builtin" and not execution.native:
                registry.authorized(tool.server)

        before_send()
        from balaji.voice import debug_log

        debug_log(f"permission=allowed tool={tool.id}")
        execution.transition("approved")
        execution.transition("executing")
        _audit(request, tool, "authorized_dispatch", "dispatching", started)
        with cancel.on_cancel(local_cancel.cancel):
            if (native_handler := tool.handler) and (execution.native or tool.server != "builtin"):

                def handler():
                    before_send()
                    if tool.id == "memory__recall":
                        return native_handler({**args, "_session": execution.caller.session}, local_cancel)
                    return native_handler(args, local_cancel)

                result = lifecycle.run_native(handler, local_cancel, max(0.001, deadline - time.monotonic()))
            else:
                supplied = dict(args)
                if (
                    tool.id == "builtin__search_documents"
                    and supplied.get("semantic", True)
                    and config.EMBED_MODEL
                    and storage.has_embeddings()
                ):
                    from balaji import inference

                    try:
                        vector = inference.embed(supplied["query"], local_cancel)
                        if vector:
                            supplied["query_embedding"] = vector
                    except Cancelled:
                        raise ToolError("mcp_cancelled", "cancelled") from None
                    except InferenceError:
                        pass
                nonce = uuid4().hex
                state.issue_dispatch(nonce, execution.id, tool.id, supplied)
                result = client.call(
                    tool, supplied, local_cancel, before_send, execution_id=execution.id, dispatch_nonce=nonce
                )
            if (
                not isinstance(result, Outcome)
                or not isinstance(result.text, str)
                or result.data is not None
                and not isinstance(result.data, dict)
            ):
                raise ToolError("invalid_tool_result", dispatched=True)
            if len(canonical({"text": result.text, "data": result.data}).encode()) > client.MAX_RESULT_BYTES:
                raise ToolError("mcp_result_size_limit", dispatched=True)
            if not result.ok:
                _audit(request, tool, "server_result", result.status, started)
                return execution.result(
                    result, "denied" if result.status == "denied" else "failed", error="tool_failed"
                )
            from jsonschema import Draft202012Validator

            if not Draft202012Validator(tool.output_schema).is_valid(result.data or {}):
                raise ToolError("invalid_tool_output", dispatched=True)
            execution.transition("verifying")
            try:
                verified = _verify(tool, args, result, local_cancel, deadline - time.monotonic())
            except ToolError as verify_error:
                if verify_error.status == "cancelled" or str(verify_error) == "mcp_timeout":
                    raise ToolError(str(verify_error), verify_error.status, dispatched=True) from None
                verified = None if str(verify_error) == "tool_busy" else False
            if verified is not None and not isinstance(verified, bool):
                verified = False
            if verified is False:
                result = Outcome(
                    "failure", "Tool returned a result but verification failed. Check the actual state before retrying."
                )
                status, verification = "verification_failed", "failed"
            elif verified is None:
                result = Outcome("success", result.text + "\nOutcome is unverified.", result.data)
                status, verification = "unverified", "unverified"
            else:
                status, verification = "completed", "verified"
                if tool.id == "linux__open_application" and result.data:
                    result = Outcome("success", f"{result.data['name']} is open.", result.data)
            _audit(request, tool, "server_result", result.status, started)
            if result.ok and tool.id in {"linux__open_folder", "files__find_files", "documents__summarize"}:
                from balaji.followups import observe

                observe(execution.caller, tool.id, args, result)
            return execution.result(
                result, status, verification=verification, error="verification_failed" if verified is False else None
            )
    except Cancelled:
        exc = ToolError("mcp_cancelled", "cancelled", dispatched=True)
    except ToolError as error:
        exc = error
    except (Exception, KeyboardInterrupt):  # noqa: BLE001 - normalize handler failures.
        exc = ToolError("tool_handler_failed", dispatched=True)
    _audit(request, tool, str(exc), _failure(exc, tool).status, started)
    return _failed_execution(execution, exc, tool)


def invoke(
    name: str,
    arguments: object,
    caller: Caller,
    *,
    approval: Approval | None = None,
    cancel: Cancellation | None = None,
    automatic: bool = False,
    defer: bool = True,
    native: bool = True,
    progress: Callable[[dict], None] | None = None,
) -> Outcome:
    cancel = cancel or Cancellation()
    started = time.monotonic()
    if lifecycle.recursive():
        return Outcome("denied", "Recursive tool invocation denied.")
    tool = _known(_canonical(name))
    execution = lifecycle.Execution(caller, tool.id if tool else "unknown", cancel, native=native, progress=progress)
    request = execution.id
    try:
        execution.transition("validating")
        if cancel.cancelled:
            raise ToolError("mcp_cancelled", "cancelled")
        if tool:
            args = validate_arguments(tool, arguments)
            if tool.name == "remember_fact" and tool.server == "builtin":
                from balaji.rag import sensitive_content

                if sensitive_content(args["fact"]):
                    raise ToolError("sensitive_data_rejected", "denied")
            preliminary = policy(tool)
            if preliminary.mode == "deny":
                if preliminary.reason == "tool_unavailable" and tool.memory_bytes:
                    from balaji.resource_manager import tool_memory_available

                    if not tool_memory_available(tool.memory_bytes):
                        raise ToolError("insufficient_tool_resources", "denied")
                raise ToolError("permission_denied", "denied")
            if automatic and not (
                preliminary.mode == "always"
                or (preliminary.mode == "session" and _session_allowed(tool, caller, preliminary))
            ):
                raise ToolError("automatic_permission_required", "denied")
        tool = _resolve(name, cancel, native)
        with storage.connection() as db:
            db.execute("UPDATE tool_executions SET tool_id=? WHERE id=?", (tool.id, execution.id))
        args = validate_arguments(tool, arguments)
        execution.transition("authorizing")
        rule = policy(tool)
        if rule.mode == "deny":
            raise ToolError("permission_denied", "denied")
        allowed = rule.mode == "always" or (rule.mode == "session" and _session_allowed(tool, caller, rule))
        if automatic and not allowed:
            raise ToolError("automatic_permission_required", "denied")
        if rule.mode == "once":
            next_revision = state.consume_once(tool.id, rule.revision)
            if next_revision is None:
                raise ToolError("permission_denied", "denied")
            return _dispatch(tool, args, cancel, request, started, next_revision, execution)
        if allowed:
            return _dispatch(tool, args, cancel, request, started, rule.revision, execution)
        if approval is None and not defer:
            raise ToolError("confirmation_required", "denied")
        pending = _pending(tool, args, caller, rule, execution)
        _audit(request, tool, "confirmation_required", "pending", started)
        outcome = execution.result(
            Outcome("pending", f"Permission required for {tool.display_name} at {tool.destination}.", pending=pending),
            "awaiting_approval",
        )
        if approval is None:
            return outcome
        state.save_pending(caller, pending)
        try:
            decision = approval(
                f"{tool.display_name} — {', '.join(tool.required_permissions)} — {tool.destination}", args
            )
        except (KeyboardInterrupt, EOFError):
            cancel.cancel()
            decision = False
        if decision in {"session", "always"}:
            approved = state.authorize_pending(caller, pending, tool, decision)
            if not approved:
                _audit(request, tool, "persistent_grant_not_allowed", "denied", started)
        else:
            approved = decision is True or decision == "once"
        reply = decide(pending["id"], approved, caller, cancel=cancel, record_history=False, progress=progress)
        if not reply:
            return Outcome("denied", "Approval is unavailable. Request it again.")
        return Outcome(
            reply.get("outcome", "failure"),
            reply["result"],
            reply.get("data"),
            execution_id=execution.id,
            state=reply.get("execution_state", ""),
            verification=reply.get("verification", "not_run"),
            duration_ms=reply.get("duration_ms", 0),
            error=reply.get("error"),
            tool_id=tool.id,
        )
    except ToolError as exc:
        result = _failure(exc, tool)
        _audit(request, tool, str(exc), result.status, started)
        return _failed_execution(execution, exc, tool)
    finally:
        execution.release()


def _public_row(row: dict) -> dict:
    status = row["status"]
    outcomes = {
        "approved": "success",
        "rejected": "denied",
        "failed": "failure",
        "denied": "denied",
        "expired": "denied",
        "cancelled": "cancelled",
        "unknown": "unknown",
        "processing": "pending",
    }
    execution_id = row.get("execution_id")
    execution = lifecycle.details(execution_id) if isinstance(execution_id, str) else None
    return {
        "id": row["id"],
        "status": status,
        "result": row["result"] or "Approval is processing.",
        "outcome": outcomes.get(status, "pending"),
        **(
            {
                "execution_id": execution["id"],
                "execution_state": execution["state"],
                "verification": execution["verification"],
                "duration_ms": execution["duration_ms"],
                "error": execution["error"],
            }
            if execution
            else {}
        ),
    }


def decide(
    token: str,
    approved: bool,
    caller: Caller,
    *,
    grant_mode: Mode | None = None,
    cancel: Cancellation | None = None,
    record_history: bool = True,
    progress: Callable[[dict], None] | None = None,
) -> dict | None:
    cancel = cancel or Cancellation()
    request, started = uuid4().hex, time.monotonic()
    if not re.fullmatch("[0-9a-f]{32}", token):
        _audit(request, None, "invalid_approval_id", "denied", started)
        return None
    row = state.approval(token)
    if not row or row["caller"] != caller.authority or row["session_id"] != caller.session:
        _audit(request, None, "approval_authority_mismatch", "denied", started)
        return None
    if row["status"] != "pending":
        _audit(request, _known(row["tool_id"]), "approval_replay", "denied", started)
        return _public_row(row)
    if approved and grant_mode in {"session", "always"}:
        tool = _known(row["tool_id"])
        if not tool or not state.authorize_pending(caller, row, tool, grant_mode):
            approved = False
        else:
            row = state.approval(token) or row
    tool = _known(row["tool_id"])
    execution_id = row.get("execution_id")
    prior = lifecycle.details(execution_id) if execution_id else None
    native = bool(prior["native"]) if prior else False
    if not approved:
        changed = state.finish(
            token, "rejected", "Request rejected by user.", pending=True, record_history=record_history
        )
        if changed and prior:
            lifecycle.Execution(
                caller, row["tool_id"], cancel, execution_id=execution_id, native=native, progress=progress
            ).result(
                Outcome("denied", "Request rejected by user."),
                "cancelled" if cancel.cancelled else "denied",
                error="user_rejected",
            )
        _audit(request, tool, "user_rejected", "denied", started)
        return _public_row(state.approval(token) or row)
    try:
        if row["expires"] <= time.time() or cancel.cancelled:
            raise ToolError("approval_expired_or_cancelled", "denied")
        tool = _resolve(row["tool_id"], cancel, native)
        args = validate_arguments(tool, row["arguments"])
        rule = policy(tool)
        if (
            tool.fingerprint != row["fingerprint"]
            or tool.scope != row["scope"]
            or tool.destination != row["destination"]
            or digest(args) != row["args_digest"]
            or rule.revision != row["policy_revision"]
            or rule.mode == "deny"
        ):
            raise ToolError("approval_binding_changed", "denied")
        if cancel.cancelled:
            raise ToolError("mcp_cancelled", "cancelled")
        if not state.claim(row):
            latest = state.approval(token) or row
            if latest["status"] == "pending":
                raise ToolError("approval_binding_changed", "denied")
            _audit(request, tool, "approval_replay", "denied", started)
            return _public_row(latest)
    except ToolError as exc:
        result = _failure(exc, tool)
        changed = state.finish(token, "denied", result.text, pending=True, record_history=record_history)
        if changed and prior:
            _failed_execution(
                lifecycle.Execution(
                    caller, row["tool_id"], cancel, execution_id=execution_id, native=native, progress=progress
                ),
                exc,
                tool,
            )
        _audit(request, tool, str(exc), result.status, started)
        return _public_row(state.approval(token) or row)
    execution = lifecycle.Execution(
        caller, tool.id, cancel, execution_id=execution_id if prior else None, native=native, progress=progress
    )
    if not prior:
        execution.transition("validating")
        execution.transition("authorizing")
    request = execution.id
    try:
        result = _dispatch(tool, args, cancel, request, started, rule.revision, execution)
    except (Exception, KeyboardInterrupt):  # noqa: BLE001 - a claimed action must never be replayed.
        cancel.cancel()
        result = (
            Outcome("unknown", state.UNCERTAIN)
            if not tool.read
            else Outcome("failure", "MCP read could not be completed.")
        )
        _audit(request, tool, "dispatch_interrupted", result.status, started)
    if result.ok and tool.read and rule.mode == "session":
        _grant_session(tool, caller, rule)
    status = {"success": "approved", "failure": "failed"}.get(result.status, result.status)
    stored_result = result.text
    if tool.server != "builtin" and result.ok:
        stored_result = (
            "Tool returned a result. The original response was shown to the caller; outcome is "
            + result.verification
            + "."
        )
    state.finish(token, status, stored_result, record_history=record_history)
    execution.release()
    return {
        "id": token,
        "status": status,
        "result": result.text,
        "outcome": result.status,
        "data": result.data,
        "execution_id": result.execution_id,
        "execution_state": result.state,
        "verification": result.verification,
        "duration_ms": result.duration_ms,
        "error": result.error,
    }


def automatic_context(question: str, caller: Caller, cancel: Cancellation) -> list[dict]:
    tool = BUILTINS["search_documents"]
    rule = policy(tool)
    if rule.mode != "always" and not (rule.mode == "session" and _session_allowed(tool, caller, rule)):
        _audit(uuid4().hex, tool, "automatic_permission_required", "denied", time.monotonic())
        return []
    if not storage.has_documents():
        return []
    result = invoke(tool.id, {"query": question, "top_k": 3}, caller, cancel=cancel, automatic=True)
    cancel.check()
    return result.data.get("hits", []) if result.ok and result.data else []
