"""Bounded stdio transport for the official SDK ClientSession.

The SDK's v1 stdio reader buffers complete lines without a size bound. This
transport uses SDK JSON-RPC message types and adds a wire limit and shielded
process-group cleanup.
"""
from __future__ import annotations

import os
import signal
import subprocess
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

import anyio
import anyio.lowlevel
from mcp import types
from mcp.shared.message import SessionMessage

from .types import ToolError

MAX_WIRE_FRAME = 512 * 1024


@asynccontextmanager
async def bounded_stdio(command: str, args: list[str], env: dict, cwd: str) -> AsyncIterator[tuple]:
    process = await anyio.open_process([command, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, env=env, cwd=cwd,
                                      start_new_session=os.name == "posix")
    read_sender, read_receiver = anyio.create_memory_object_stream[SessionMessage | Exception](0)
    write_sender, write_receiver = anyio.create_memory_object_stream[SessionMessage](0)

    async def read_stdout() -> None:
        assert process.stdout is not None
        buffer = b""
        async with read_sender:
            try:
                while True:
                    chunk = await process.stdout.receive(65536)
                    buffer += chunk
                    while b"\n" in buffer:
                        line, buffer = buffer.split(b"\n", 1)
                        if len(line) > MAX_WIRE_FRAME:
                            raise ToolError("mcp_wire_frame_too_large")
                        message = types.JSONRPCMessage.model_validate_json(line)
                        await read_sender.send(SessionMessage(message))
                    if len(buffer) > MAX_WIRE_FRAME:
                        raise ToolError("mcp_wire_frame_too_large")
            except (anyio.EndOfStream, anyio.ClosedResourceError, anyio.BrokenResourceError):
                return
            except (ToolError, ValueError):
                await read_sender.send(ToolError("mcp_invalid_wire_response"))

    async def write_stdin() -> None:
        assert process.stdin is not None
        async with write_receiver:
            try:
                async for message in write_receiver:
                    data = message.message.model_dump_json(by_alias=True, exclude_none=True).encode()
                    if len(data) > MAX_WIRE_FRAME:
                        raise ToolError("mcp_wire_request_too_large")
                    await process.stdin.send(data + b"\n")
            except (anyio.ClosedResourceError, anyio.BrokenResourceError):
                return

    def terminate(sig: int) -> None:
        with suppress(ProcessLookupError):
            if os.name == "posix":
                os.killpg(process.pid, sig)
            elif sig == signal.SIGTERM:
                process.terminate()
            else:
                process.kill()

    try:
        async with anyio.create_task_group() as group:
            group.start_soon(read_stdout)
            group.start_soon(write_stdin)
            try:
                yield read_receiver, write_sender
            finally:
                group.cancel_scope.cancel()
    finally:
        # Parent cancellation must not interrupt child cleanup.
        with anyio.CancelScope(shield=True):
            try:
                if process.stdin:
                    with suppress(OSError, anyio.ClosedResourceError, anyio.BrokenResourceError):
                        await process.stdin.aclose()
                with anyio.move_on_after(0.5):
                    await process.wait()
                if process.returncode is None:
                    terminate(signal.SIGTERM)
                    with anyio.move_on_after(0.5):
                        await process.wait()
                if process.returncode is None:
                    if os.name == "posix":
                        terminate(signal.SIGKILL)
                    else:
                        process.kill()
                    await process.wait()
            finally:
                with suppress(OSError, anyio.ClosedResourceError, anyio.BrokenResourceError):
                    await process.aclose()
                await read_receiver.aclose()
                await write_sender.aclose()
                # Let asyncio deliver pipe-close notifications before its worker loop exits.
                await anyio.lowlevel.checkpoint()
