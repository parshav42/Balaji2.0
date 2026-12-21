"""First-party stdio MCP server with safe public exports and authenticated host transport."""

from __future__ import annotations

import argparse
import hmac
import os
import re
from uuid import uuid4

import anyio
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from balaji import storage, tools
from balaji.inference_types import Cancellation
from balaji.mcp import dispatcher, state
from balaji.mcp.catalog import BUILTINS, SERVER_NAME, SERVER_VERSION
from balaji.mcp.types import Caller, Outcome, canonical

server = Server(SERVER_NAME, version=SERVER_VERSION)
_private_key = os.environ.pop("BALAJI_MCP_PRIVATE_KEY", "")
_seen: set[str] = set()
_exports = {"get_current_time", "system_status"}
_caller = Caller("mcp-export:" + uuid4().hex, "mcp")


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name=tool.name,
            description=tool.description,
            inputSchema=tool.schema if _private_key else tool.model_schema()["function"]["parameters"],
        )
        for tool in BUILTINS.values()
        if _private_key or tool.name in _exports
    ]


def _authorized(name: str, arguments: dict, meta) -> bool:
    if not _private_key or not meta or name not in BUILTINS:
        return False
    nonce, signature = getattr(meta, "balajiNonce", ""), getattr(meta, "balajiSignature", "")
    if (
        not isinstance(nonce, str)
        or not re.fullmatch("[0-9a-f]{32}", nonce)
        or not isinstance(signature, str)
        or nonce in _seen
        or len(_seen) >= 4096
    ):
        return False
    expected = hmac.digest(bytes.fromhex(_private_key), canonical([nonce, name, arguments]).encode(), "sha256").hex()
    if not hmac.compare_digest(expected, signature) or dispatcher.policy(BUILTINS[name]).mode == "deny":
        return False
    if not state.claim_dispatch(nonce, BUILTINS[name].id, arguments):
        return False
    _seen.add(nonce)
    return True


@server.call_tool(validate_input=False)
async def call_tool(name: str, arguments: dict) -> types.CallToolResult:
    cancel = Cancellation()
    try:
        if _private_key:
            if not _authorized(name, arguments, server.request_context.meta):
                outcome = Outcome("denied", "Host authorization required.")
            else:
                outcome = await anyio.to_thread.run_sync(
                    lambda: tools.perform(name, arguments, internal=True, cancel=cancel), abandon_on_cancel=True
                )
        elif name not in _exports:
            outcome = Outcome("denied", "This capability has not been exported by the operator.")
        else:
            outcome = await anyio.to_thread.run_sync(
                lambda: dispatcher.invoke(name, arguments, _caller, cancel=cancel), abandon_on_cancel=True
            )
            if outcome.pending:
                state.save_pending(_caller, outcome.pending)
                outcome = Outcome(
                    "pending", "Local operator confirmation required. Run balaji mcp approve " + outcome.pending["id"]
                )
    except Exception:  # noqa: BLE001 - never return internal diagnostics to peers.
        outcome = Outcome("failure", "Local tool failed. Check the actual state before trying again.")
    finally:
        cancel.cancel()
    payload = {"status": outcome.status, "text": outcome.text, "data": outcome.data}
    if len(canonical(payload).encode()) > 131072:
        payload = {"status": "failure", "text": "Local tool result exceeded the size limit.", "data": None}
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=str(payload["text"]))],
        structuredContent=payload,
        isError=payload["status"] != "success",
    )


async def _run() -> None:
    storage.init_db()
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def serve(exports: list[str] | None = None) -> None:
    for name in exports or []:
        if name not in BUILTINS or BUILTINS[name].hidden:
            raise ValueError("Unknown exportable capability")
        _exports.add(name)
    anyio.run(_run)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Balaji stdio MCP server")
    parser.add_argument("--allow-tool", action="append", default=[])
    serve(parser.parse_args().allow_tool)
