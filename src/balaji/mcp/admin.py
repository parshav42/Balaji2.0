"""Trusted operator-only commands for MCP configuration and permissions."""

from __future__ import annotations

import argparse
import getpass
import json
import shlex
import sys
import time

from balaji import config, storage

from . import client, dispatcher, lifecycle, registry, state
from .sdk import inventory
from .types import Caller, Tool, ToolError, valid_server_id, valid_tool_name


def add_commands(sub: argparse._SubParsersAction) -> None:
    mcp = sub.add_parser("mcp", help="Manage approved MCP servers").add_subparsers(dest="mcp_command", required=True)
    mcp.add_parser("list", help="List registrations without starting servers")
    mcp.add_parser("status", help="Show connection status and connection preferences")
    for action in ("connect", "disconnect"):
        mcp.add_parser(action, help=f"{action.capitalize()} an approved server").add_argument("server")
    serve = mcp.add_parser("serve", help="Expose safe native tools over stdio")
    serve.add_argument("--allow-tool", action="append", default=[], help="Explicitly export a named local capability")
    approve = mcp.add_parser("approve", help="Review a pending public stdio tool invocation")
    approve.add_argument("token")
    native_tools = sub.add_parser("tools", help="Manage the shared tool registry").add_subparsers(
        dest="tools_command", required=True
    )
    native_tools.add_parser("list", help="List native tools and discovered approved MCP tools")
    run_tool = native_tools.add_parser("run", help="Run a tool with JSON arguments and operator confirmation")
    run_tool.add_argument("tool")
    run_tool.add_argument("--args", default="{}", help="JSON object of tool arguments")
    for action in ("inspect", "enable", "disable"):
        native_tools.add_parser(action, help=f"{action.capitalize()} a tool").add_argument("tool")
    audit_root = sub.add_parser("audit", help="Manage metadata-only execution audit").add_subparsers(
        dest="audit_command", required=True
    )
    audit_list = audit_root.add_parser("list", help="List recent audit records and execution history")
    audit_list.add_argument("--limit", type=int, default=30)
    audit_list.add_argument("--tool")
    audit_list.add_argument("--session")
    audit_root.add_parser("inspect", help="Show execution state transitions").add_argument("execution_id")
    audit_root.add_parser("prune", help="Delete audit records older than the configured retention period")
    tools = mcp.add_parser("tools", help="Discover tools on approved servers")
    tools.add_argument("server", nargs="?")
    doctor = mcp.add_parser("doctor", help="Check approved connections and capabilities")
    doctor.add_argument("server", nargs="?")
    add = mcp.add_parser("add", help="Register an explicitly approved stdio or HTTPS server")
    add.add_argument("server")
    transport = add.add_mutually_exclusive_group(required=True)
    transport.add_argument("--stdio", metavar="ABSOLUTE_EXECUTABLE")
    transport.add_argument("--remote", metavar="HTTPS_URL")
    add.add_argument(
        "--arg", action="append", default=[], help="Exact subprocess argument (repeat; use --arg=VALUE for flags)"
    )
    remove = mcp.add_parser("remove", help="Remove registration and grants")
    remove.add_argument("server")
    permissions = sub.add_parser("permissions", help="Review, change or revoke local tool permissions")
    permission_commands = permissions.add_subparsers(dest="permission_command")
    grant = permission_commands.add_parser("set", help="Set a tool's scoped permission")
    grant.add_argument("tool")
    grant.add_argument("mode", choices=["deny", "ask", "once", "session", "always"])
    grant.add_argument("--seconds", type=int, help="Expire authorization after this many seconds")
    permission_commands.add_parser("list", help="List permissions and defaults")
    revoke = permission_commands.add_parser("revoke", help="Revoke access and invalidate pending approvals")
    revoke.add_argument("tool")
    audit = permission_commands.add_parser("audit", help="Show metadata-only local audit records")
    audit.add_argument("--limit", type=int, default=30)


def _list() -> int:
    for registration in registry.registrations():
        status = "approved" if registration.approved else "registered, approval required"
        if registration.kind == "remote" and config.load_settings().network_mode != "online":
            status += ", remote blocked"
        status += ", enabled" if state.server_enabled(registration.id) else ", disabled"
        status += ", connected" if client.connected(registration.id) else ", disconnected"
        print(f"{registration.id} | {registration.kind} | {status}")
    return 0


def _discover(server: str | None, doctor: bool) -> int:
    names = [server] if server else [item.id for item in registry.registrations()]
    failed = False
    for name in names:
        try:
            found = client.discover(name)
            print(
                f"{name}: connected ({found.protocol}), {len(found.tools)} tools, "
                f"{len(found.resources)} resources, {len(found.prompts)} prompts"
            )
            if not doctor:
                for tool in found.capabilities:
                    print(f"  {tool.id} | {tool.scope} | {dispatcher.policy(tool).mode}")
        except ToolError as exc:
            failed = True
            print(f"{name}: unavailable ({exc})")
    return int(failed)


def _add(args: argparse.Namespace) -> int:
    if args.remote and args.arg:
        raise ValueError("--arg applies only to a local stdio executable.")
    options = registry.validated_options(
        args.server,
        {"kind": "stdio", "command": args.stdio, "args": args.arg}
        if args.stdio
        else {"kind": "remote", "url": args.remote},
    )
    fingerprint = registry.fingerprint(args.server, options)
    if args.stdio:
        print("Proposed local executable and arguments:")
        print(shlex.join([options["command"], *options["args"]]))
        print("This executable will run with your OS user privileges. Balaji has no subprocess sandbox.")
        approved = input(
            "Do you trust and approve this exact executable and arguments, including discovery? [y/N]: "
        ).strip().lower() in {"y", "yes"}
    else:
        print(f"Proposed authenticated HTTPS destination: {options['url']}")
        approved = input(
            "Approve this exact destination for MCP discovery and individually confirmed calls? [y/N]: "
        ).strip().lower() in {"y", "yes"}
    state.register(args.server, options, fingerprint if approved else None)
    state.set_server_enabled(args.server, True)
    client.close_all(args.server)
    print(f"{args.server}: {'approved' if approved else 'registered; execution not approved'}")
    if approved and args.remote:
        if not sys.stdin.isatty():
            raise ToolError("secure_credential_entry_requires_terminal", "denied")
        registration = registry.get(args.server)
        token = getpass.getpass("Enter the destination-scoped bearer token (hidden): ")
        registry.save_token(registration, token)
        print("Credential saved in the operating system credential store.")
    return 0


def _permission(args: argparse.Namespace) -> int:
    if args.permission_command == "audit":
        print(json.dumps(state.recent_audit(args.limit), indent=2))
        return 0
    if args.permission_command in {None, "list"}:
        for tool in inventory.all():
            rule = dispatcher.policy(tool)
            print(f"{tool.id} | {tool.scope} | {rule.mode} ({rule.reason})")
        for row in state.permissions():
            if not row["tool_id"].startswith("builtin__"):
                print(f"{row['tool_id']} | {row['mode']} (revalidated against live schema at dispatch)")
        return 0
    tool_id = dispatcher._canonical(args.tool)
    if args.permission_command == "revoke" or args.mode == "deny":
        server_id, separator, name = tool_id.partition("__")
        if not separator or not valid_server_id(server_id) or not valid_tool_name(name):
            raise ValueError("Use a namespaced MCP tool ID.")
        state.revoke(tool_id)
        print(f"{tool_id}: denied; existing approval bindings are invalidated.")
        return 0
    from balaji.inference_types import Cancellation

    tool = dispatcher._known(tool_id) or client.resolve(tool_id, Cancellation())
    if tool.confirmation_required and args.mode != "ask":
        raise ValueError("Writes and external tools require individual confirmation; choose ask or deny.")
    if args.seconds is not None and args.seconds < 1:
        raise ValueError("Permission duration must be positive.")
    state.set_permission(tool, args.mode, expires=time.time() + args.seconds if args.seconds else None)
    print(f"{tool.id}: permission {args.mode} for {tool.scope}.")
    return 0


def run(args: argparse.Namespace) -> int:
    from balaji.capabilities import load

    load()
    storage.init_db()
    state.recover()
    lifecycle.prune(config.load_settings().audit_retention_days)
    try:
        if args.command == "permissions":
            return _permission(args)
        if args.command == "tools":
            if args.tools_command == "list":
                for info in tool_list(discover=True):
                    print(f"{info['id']} | {info['permission']} | {'enabled' if info['enabled'] else 'disabled'}")
            elif args.tools_command == "run":
                from dataclasses import asdict

                from balaji.terminal import approve_in_terminal

                outcome = dispatcher.invoke(
                    args.tool,
                    json.loads(args.args),
                    state.local_caller("cli"),
                    approval=approve_in_terminal,
                    progress=lambda event: print(json.dumps(event), file=sys.stderr, flush=True),
                )
                print(json.dumps(asdict(outcome), indent=2))
                return 0 if outcome.ok else 1
            else:
                tool = find_tool(args.tool)
                if args.tools_command == "inspect":
                    print(json.dumps(tool_info(tool), indent=2))
                else:
                    inventory.set_enabled(tool.id, args.tools_command == "enable")
                    print(f"{tool.id}: {args.tools_command}d")
            return 0
        if args.command == "audit":
            if args.audit_command == "prune":
                print("Expired audit records removed.")
            elif args.audit_command == "inspect":
                value = lifecycle.details(args.execution_id)
                if value is None:
                    raise ValueError("Execution not found.")
                print(json.dumps(value, indent=2))
            else:
                print(
                    json.dumps(
                        {
                            "executions": lifecycle.history(args.limit, tool_id=args.tool, session=args.session),
                            "audit": state.recent_audit(args.limit, tool_id=args.tool, session=args.session),
                        },
                        indent=2,
                    )
                )
            return 0
        if args.mcp_command == "serve":
            from .builtin_server import serve

            serve(args.allow_tool)
            return 0
        if args.mcp_command == "approve":
            row = state.approval(args.token)
            if not row or not str(row["caller"]).startswith("mcp-export:"):
                raise ValueError("No such public MCP approval.")
            print(f"{row['tool_id']} at {row['destination']}: {row['arguments']}")
            approved = input("Approve this exact invocation? [y/N]: ").strip().lower() in {"y", "yes"}
            result = dispatcher.decide(args.token, approved, Caller(row["caller"], row["session_id"]))
            print(result["result"] if result else "Approval unavailable.")
            return 0
        if args.mcp_command == "connect":
            connect(args.server)
            print(
                f"{args.server}: health and discovery passed. Enabled for lazy connections; this CLI connection closes on exit."
            )
            return 0
        if args.mcp_command == "disconnect":
            disconnect(args.server)
            print(f"{args.server}: disconnected and disabled for lazy connections.")
            return 0
        if args.mcp_command in {"list", "status"}:
            return _list()
        if args.mcp_command in {"tools", "doctor"}:
            return _discover(args.server, args.mcp_command == "doctor")
        if args.mcp_command == "add":
            return _add(args)
        if args.server == "builtin":
            raise ValueError("The packaged server cannot be removed. Revoke individual tool permissions.")
        if not state.remove(args.server):
            raise ValueError("No such registration.")
        client.close_all(args.server)
        print(f"{args.server}: registration and grants removed.")
        return 0
    except ToolError as exc:
        print(f"MCP: {dispatcher._MESSAGES.get(str(exc), str(exc))}")
        return 1
    finally:
        from balaji.capabilities.browser import browser

        browser.close()
        client.close_all()


def find_tool(tool_id: str) -> Tool:
    from balaji.inference_types import Cancellation

    tool_id = dispatcher._canonical(tool_id)
    return inventory.native(tool_id) or inventory.get(tool_id) or client.resolve(tool_id, Cancellation())


def tool_info(tool: Tool, health: dict | None = None) -> dict:
    if health is None:
        health = lifecycle.health_snapshot()
    return tool.metadata() | {
        "enabled": state.enabled(tool.id),
        "permission": dispatcher.policy(tool).mode,
        "target": tool.mcp_target or None,
        "health": health.get(tool.id),
    }


def tool_list(*, discover: bool = False) -> list[dict]:
    if discover:
        for registration in registry.registrations():
            if registration.kind != "builtin" and registration.approved and state.server_enabled(registration.id):
                try:
                    client.discover(registration.id)
                except ToolError:
                    continue
    health = lifecycle.health_snapshot()
    return [tool_info(tool, health) for tool in inventory.all()]


def server_list() -> list[dict]:
    return [
        {
            "id": item.id,
            "kind": item.kind,
            "approved": item.approved,
            "enabled": state.server_enabled(item.id),
            "connected": client.connected(item.id),
            "network_blocked": item.kind == "remote" and config.load_settings().network_mode != "online",
        }
        for item in registry.registrations()
    ]


def connect(server_id: str) -> None:
    item = registry.get(server_id)
    if not item.approved:
        raise ToolError("server_not_approved", "denied")
    state.set_server_enabled(server_id, True)
    client.discover(server_id)


def disconnect(server_id: str) -> None:
    registry.get(server_id)
    state.set_server_enabled(server_id, False)
    client.close_all(server_id)
