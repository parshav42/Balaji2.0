"""Official SDK connections, discovery and bounded synchronous dispatch.

Each connection owns its async context in one background task. The host serializes
operations without holding SQLite locks while the server is running.
"""

from __future__ import annotations

import asyncio
import atexit
import hmac
import logging
import os
import re
import secrets
import sys
import time
from collections.abc import Awaitable, Callable
from concurrent.futures import Future
from concurrent.futures import TimeoutError as FutureTimeout
from contextlib import AsyncExitStack
from dataclasses import dataclass, field
from datetime import timedelta
from functools import partial
from threading import Event, Lock, Thread
from typing import Any

from balaji import config
from balaji.inference_types import Cancellation
from balaji.resource_manager import tool_memory_available

from . import registry, state
from .catalog import BUILTINS, SERVER_NAME, SERVER_VERSION
from .sdk import inventory
from .types import Outcome, Tool, ToolError, canonical, digest, valid_tool_name, validate_schema

DISCOVERY_TIMEOUT = 6.0
CALL_TIMEOUT = 12.0
MAX_RESULT_BYTES = 262144
MAX_PAGES = 16
MAX_TOOLS = 128
MAX_CONNECTIONS = 2
IDLE_SECONDS = 60.0


@dataclass
class Job:
    operation: Callable[[Any, Any], Awaitable[Any]]
    future: Future
    deadline: float
    sent: Event


@dataclass(frozen=True)
class Discovery:
    tools: list[Tool]
    resources: list[str]
    prompts: list[str]
    protocol: str
    extras: list[Tool] = field(default_factory=list)

    @property
    def capabilities(self) -> list[Tool]:
        return self.tools + self.extras


def _same_registration(expected: registry.Registration) -> registry.Registration:
    current = registry.authorized(expected.id)
    if current.fingerprint != expected.fingerprint or current.revision != expected.revision:
        raise ToolError("server_configuration_changed", "denied")
    return current


def _tls_verify():
    return True


def _remote_client(registration: registry.Registration):
    """Require HTTPS, no redirects or ambient credentials/proxies, and check each request."""
    import httpx

    _same_registration(registration)
    endpoint = httpx.URL(registration.options["url"])
    token = registry.get_token(registration)

    class BoundedStream(httpx.AsyncByteStream):
        def __init__(self, source):
            self.source = source

        async def __aiter__(self):
            total = 0
            async for chunk in self.source:
                total += len(chunk)
                if total > 2 * 1024 * 1024:
                    raise ToolError("remote_response_too_large")
                yield chunk

        async def aclose(self):
            await self.source.aclose()

    async def guard(request):
        _same_registration(registration)
        if request.url != endpoint or request.url.scheme != "https":
            raise ToolError("unapproved_remote_destination", "denied")

    async def inspect_response(response):
        if 300 <= response.status_code < 400:
            raise ToolError("remote_redirect_refused", "denied")
        size = response.headers.get("content-length")
        if size and int(size) > 2 * 1024 * 1024:
            raise ToolError("remote_response_too_large")
        response.stream = BoundedStream(response.stream)

    return httpx.AsyncClient(
        headers={"Authorization": "Bearer " + token},
        verify=_tls_verify(),
        follow_redirects=False,
        trust_env=False,
        timeout=httpx.Timeout(CALL_TIMEOUT),
        event_hooks={"request": [guard], "response": [inspect_response]},
    )


class Connection:
    def __init__(self, registration: registry.Registration) -> None:
        self.registration = registration
        self.thread: Thread | None = None
        self.loop: asyncio.AbstractEventLoop | None = None
        self.task: asyncio.Task | None = None
        self.jobs: asyncio.Queue | None = None
        self.ready = Event()
        self.stopped = Event()
        self.closing = Event()
        self.serial = Lock()
        self.close_lock = Lock()
        self.error: ToolError | None = None
        self.private_key = secrets.token_hex(32)

    @property
    def connected(self) -> bool:
        return self.ready.is_set() and not self.stopped.is_set() and not self.closing.is_set() and self.error is None

    async def _run(self) -> None:
        from mcp import ClientSession
        from mcp.client.streamable_http import streamable_http_client

        from .stdio import bounded_stdio

        self.loop = asyncio.get_running_loop()
        self.task = asyncio.current_task()
        self.jobs = asyncio.Queue(maxsize=1)
        active: Job | None = None
        # SDK diagnostics can contain server-supplied data. The host's audit uses fixed codes.
        logging.getLogger("mcp").setLevel(logging.CRITICAL)
        logging.getLogger("httpx").setLevel(logging.CRITICAL)
        try:
            if self.closing.is_set():
                return
            registration = _same_registration(self.registration)
            async with AsyncExitStack() as stack:
                if registration.kind == "remote":
                    http = await stack.enter_async_context(_remote_client(registration))
                    read, write, _ = await stack.enter_async_context(
                        streamable_http_client(registration.options["url"], http_client=http, terminate_on_close=True)
                    )
                else:
                    env = {"PATH": os.defpath, "LANG": "C.UTF-8"}
                    if registration.kind == "builtin":
                        env.update(
                            {
                                "BALAJI_HOME": str(config.DATA_DIR.resolve()),
                                "BALAJI_DB": str(config.DB_PATH.resolve()),
                                "BALAJI_OLLAMA_URL": config.OLLAMA_URL,
                                "BALAJI_MODEL": config.MODEL,
                                "BALAJI_EMBED_MODEL": "",
                                "BALAJI_MCP_PRIVATE_KEY": self.private_key,
                            }
                        )
                        command, args = sys.executable, ["-m", "balaji.mcp.builtin_server"]
                    else:
                        command, args = registration.options["command"], registration.options["args"]
                    read, write = await stack.enter_async_context(
                        bounded_stdio(command, args, env, str(config.DATA_DIR.resolve()))
                    )
                session = await stack.enter_async_context(
                    ClientSession(read, write, read_timeout_seconds=timedelta(seconds=CALL_TIMEOUT))
                )
                initialized = await asyncio.wait_for(session.initialize(), DISCOVERY_TIMEOUT)
                self.ready.set()
                while not self.closing.is_set():
                    try:
                        job = await asyncio.wait_for(self.jobs.get(), IDLE_SECONDS)
                    except TimeoutError:
                        break
                    active = job
                    if not job.future.set_running_or_notify_cancel():
                        active = None
                        continue
                    try:
                        answer = await asyncio.wait_for(
                            job.operation(session, initialized), max(0.01, job.deadline - time.monotonic())
                        )
                        if not job.future.done():
                            job.future.set_result(answer)
                        active = None
                    except Exception as exc:  # noqa: BLE001 - normalize transport/protocol failures.
                        self.closing.set()  # The worker is already unwinding its owned contexts.
                        reason = (
                            "mcp_timeout"
                            if isinstance(exc, TimeoutError)
                            else str(exc)
                            if isinstance(exc, ToolError)
                            else "mcp_request_failed"
                        )
                        if not job.future.done():
                            job.future.set_exception(
                                ToolError(
                                    reason,
                                    dispatched=job.sent.is_set(),
                                    status=exc.status if isinstance(exc, ToolError) else "failure",
                                )
                            )
                        active = None
                        break
        except asyncio.CancelledError:
            pass
        except BaseException as exc:  # noqa: BLE001 - always signal connection failure and release waiters.
            if isinstance(exc, ToolError):
                self.error = exc
            else:
                self.error = ToolError("mcp_connection_unavailable")
        finally:
            if active and not active.future.done():
                active.future.set_exception(ToolError("mcp_connection_closed", dispatched=active.sent.is_set()))
            self.ready.set()
            self.stopped.set()

    def _thread_main(self) -> None:
        try:
            asyncio.run(self._run())
        except BaseException:  # noqa: BLE001 - do not leak protocol errors from the worker.
            self.error = ToolError("mcp_connection_unavailable")
            self.ready.set()
            self.stopped.set()

    def close(self) -> None:
        with self.close_lock:
            interrupt = not self.closing.is_set()
            self.closing.set()
            # Startup observes closing after its bounded handshake. Avoid cancelling
            # asyncio subprocess construction before ownership is established.
            if interrupt and self.ready.is_set() and self.loop and self.task and not self.stopped.is_set():
                try:
                    self.loop.call_soon_threadsafe(self.task.cancel)
                except RuntimeError:
                    pass
        if self.thread is not None:
            self.thread.join(timeout=4)

    def execute(
        self,
        operation: Callable[[Any, Any], Awaitable[Any]],
        cancel: Cancellation,
        timeout: float,
        sent: Event | None = None,
    ) -> Any:
        sent = sent or Event()
        deadline = time.monotonic() + timeout
        acquired = False
        try:
            if cancel.cancelled:
                raise ToolError("mcp_cancelled", "cancelled")
            acquired = self.serial.acquire(blocking=False)
            if not acquired:
                raise ToolError("mcp_busy")
            if self.thread is None:
                config.private_directory(config.DATA_DIR)
                self.thread = Thread(target=self._thread_main, name=f"balaji-mcp-{self.registration.id}", daemon=True)
                self.thread.start()
            while not self.ready.wait(timeout=0.05):
                if cancel.cancelled or time.monotonic() >= deadline:
                    self.close()
                    raise ToolError(
                        "mcp_cancelled" if cancel.cancelled else "mcp_timeout",
                        "cancelled" if cancel.cancelled else "failure",
                    )
            if not self.connected or not self.loop or not self.jobs:
                raise self.error or ToolError("mcp_connection_closed")
            if cancel.cancelled:
                raise ToolError("mcp_cancelled", "cancelled")
            future: Future = Future()
            job = Job(operation, future, deadline, sent)
            self.loop.call_soon_threadsafe(self.jobs.put_nowait, job)
            try:
                while True:
                    if cancel.cancelled:
                        raise ToolError("mcp_cancelled", "cancelled", dispatched=sent.is_set())
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise ToolError("mcp_timeout", dispatched=sent.is_set())
                    try:
                        return future.result(timeout=min(0.05, remaining))
                    except FutureTimeout:
                        continue
            except (KeyboardInterrupt, ToolError) as exc:
                future.cancel()
                self.close()
                if isinstance(exc, KeyboardInterrupt):
                    cancel.cancel()
                    raise ToolError("mcp_cancelled", "cancelled", dispatched=sent.is_set()) from exc
                raise ToolError(str(exc), exc.status, dispatched=exc.dispatched or sent.is_set()) from exc
        finally:
            if acquired:
                self.serial.release()


_connections: dict[tuple[str, str], Connection] = {}
_manager_lock = Lock()


def connection(server_id: str) -> Connection:
    try:
        registration = registry.authorized(server_id)
    except ToolError:
        close_all(server_id)
        raise
    key = (str(config.DB_PATH.resolve()), server_id)
    with _manager_lock:
        current = _connections.get(key)
        if current and (current.registration != registration or current.stopped.is_set() or current.closing.is_set()):
            current.close()
            if current.thread and current.thread.is_alive():
                raise ToolError("mcp_cleanup_pending")
            _connections.pop(key)
            current = None
        if current is None:
            if not tool_memory_available(32 * 1024 * 1024):
                raise ToolError("insufficient_tool_resources", "denied")
            for old_key, old in list(_connections.items()):
                if old.stopped.is_set():
                    _connections.pop(old_key)
            if len(_connections) >= MAX_CONNECTIONS:
                for old_key, old in list(_connections.items()):
                    if old.serial.acquire(blocking=False):
                        try:
                            old.close()
                            if not old.thread or not old.thread.is_alive():
                                _connections.pop(old_key)
                                break
                        finally:
                            old.serial.release()
                if len(_connections) >= MAX_CONNECTIONS:
                    raise ToolError("mcp_busy")
            current = _connections[key] = Connection(registration)
        return current


def close_all(server_id: str | None = None) -> None:
    with _manager_lock:
        for key, current in list(_connections.items()):
            if server_id is None or key[1] == server_id:
                current.close()
                if not current.thread or not current.thread.is_alive():
                    _connections.pop(key)
                    inventory.forget(key[1])


atexit.register(close_all)


def connected(server_id: str) -> bool:
    current = _connections.get((str(config.DB_PATH.resolve()), server_id))
    return bool(current and current.connected)


async def _pages(method, field: str) -> list:
    items: list = []
    cursor = None
    seen = set()
    for _ in range(MAX_PAGES):
        page = await method(cursor=cursor)
        items.extend(getattr(page, field))
        if len(items) > MAX_TOOLS:
            raise ToolError("mcp_discovery_limit")
        cursor = page.nextCursor
        if cursor is None:
            return items
        if cursor in seen or len(cursor) > 2048:
            raise ToolError("mcp_invalid_pagination")
        seen.add(cursor)
    raise ToolError("mcp_discovery_limit")


async def _discover(session, initialized, registration: registry.Registration) -> Discovery:
    caps = initialized.capabilities
    identity = (initialized.serverInfo.name, initialized.serverInfo.version)
    raw_tools = await _pages(session.list_tools, "tools") if caps.tools else []
    found = []
    names = set()
    for raw in raw_tools:
        if not valid_tool_name(raw.name) or raw.name in names:
            raise ToolError("mcp_tool_name_collision")
        names.add(raw.name)
        validate_schema(raw.inputSchema)
        if raw.outputSchema is not None:
            validate_schema(raw.outputSchema)
        if registration.kind == "builtin":
            expected = BUILTINS.get(raw.name)
            if (
                identity != (SERVER_NAME, SERVER_VERSION)
                or not expected
                or (expected.schema != raw.inputSchema or expected.description != raw.description)
            ):
                raise ToolError("builtin_identity_or_schema_changed", "denied")
            found.append(expected)
        else:
            fingerprint = digest(
                [
                    registration.fingerprint,
                    registration.revision,
                    identity,
                    raw.name,
                    raw.description,
                    raw.inputSchema,
                    raw.outputSchema,
                ]
            )
            found.append(
                Tool(
                    registration.id,
                    raw.name,
                    f"External tool {raw.name}; requires explicit approval.",
                    raw.inputSchema,
                    f"external:{registration.id}",
                    False,
                    fingerprint,
                    registration.destination,
                    version="1" if not valid_tool_name(identity[1]) else identity[1][:128],
                    output_schema=raw.outputSchema or {"type": "object"},
                    risk="HIGH",
                    side_effect="external",
                    network=registration.kind == "remote",
                    memory_bytes=32 * 1024 * 1024,
                    capabilities=(raw.name, registration.id),
                    provider="mcp",
                )
            )
    resources = await _pages(session.list_resources, "resources") if caps.resources else []
    prompts = await _pages(session.list_prompts, "prompts") if caps.prompts else []
    extras = []
    if registration.kind != "builtin":
        for operation, items in (("resource", resources), ("prompt", prompts)):
            for item in items:
                target = str(item.uri) if operation == "resource" else item.name
                if len(target) > 2048 or not target:
                    continue
                arguments = getattr(item, "arguments", None) or []
                if len(arguments) > 32 or any(not valid_tool_name(arg.name) for arg in arguments):
                    continue
                schema = {
                    "type": "object",
                    "properties": {arg.name: {"type": "string", "maxLength": 4000} for arg in arguments},
                    "required": [arg.name for arg in arguments if arg.required],
                    "additionalProperties": False,
                }
                name = operation + "." + digest(target)[:16]
                fp = digest([registration.fingerprint, registration.revision, identity, operation, target, schema])
                extras.append(
                    Tool(
                        registration.id,
                        name,
                        f"Read approved MCP {operation} {name}.",
                        schema,
                        f"external:{registration.id}",
                        False,
                        fp,
                        registration.destination,
                        risk="HIGH",
                        memory_bytes=32 * 1024 * 1024,
                        network=registration.kind == "remote",
                        side_effect="external",
                        provider="mcp",
                        mcp_operation="resource" if operation == "resource" else "prompt",
                        mcp_target=target,
                    )
                )
    return Discovery(
        found,
        [str(item.uri)[:2048] for item in resources],
        [item.name[:128] for item in prompts],
        initialized.protocolVersion,
        extras,
    )


def discover(server_id: str, cancel: Cancellation | None = None) -> Discovery:
    cancel = cancel or Cancellation()
    deadline = time.monotonic() + DISCOVERY_TIMEOUT
    for attempt in range(2):
        conn = connection(server_id)
        try:
            result = conn.execute(
                partial(_discover, registration=conn.registration), cancel, max(0.01, deadline - time.monotonic())
            )
            inventory.replace_discovered(server_id, result.capabilities)
            return result
        except ToolError as exc:
            # Only a stale closed connection may be retried, within the original
            # discovery budget. A tool invocation is never retried here.
            if attempt or str(exc) != "mcp_connection_closed" or time.monotonic() >= deadline or cancel.cancelled:
                raise
            close_all(server_id)
    raise ToolError("mcp_connection_unavailable")


def resolve(tool_id: str, cancel: Cancellation) -> Tool:
    server_id, _, name = tool_id.partition("__")
    if not name:
        raise ToolError("unknown_tool", "denied")
    discovered = discover(server_id, cancel)
    for tool in discovered.capabilities:
        if tool.id == tool_id:
            return tool
    raise ToolError("unknown_tool", "denied")


def call(
    tool: Tool,
    args: dict,
    cancel: Cancellation,
    before_send: Callable[[], None] | None = None,
    *,
    execution_id: str = "",
    dispatch_nonce: str = "",
) -> Outcome:
    if before_send is None or not execution_id or not dispatch_nonce:
        raise ToolError("permission_denied", "denied")
    conn = connection(tool.server)
    sent = Event()

    async def operation(session, initialized):
        # Check tool identity again on the same SDK session immediately before calling.
        if tool.server != "builtin":
            latest = await _discover(session, initialized, conn.registration)
            if not any(item.id == tool.id and item.fingerprint == tool.fingerprint for item in latest.capabilities):
                raise ToolError("tool_schema_changed", "denied")
        _same_registration(conn.registration)
        if cancel.cancelled:
            raise ToolError("mcp_cancelled", "cancelled")
        if before_send is not None:
            before_send()
        meta = None
        if tool.server == "builtin":
            signature = hmac.digest(
                bytes.fromhex(conn.private_key), canonical([dispatch_nonce, tool.name, args]).encode(), "sha256"
            ).hex()
            meta = {"balajiNonce": dispatch_nonce, "balajiSignature": signature}
        elif not state.claim_dispatch(dispatch_nonce, tool.id, args):
            raise ToolError("permission_denied", "denied")
        sent.set()
        if tool.mcp_operation != "tool":
            if tool.mcp_operation == "resource":
                from pydantic import AnyUrl

                response = await session.read_resource(AnyUrl(tool.mcp_target))
            else:
                response = await session.get_prompt(tool.mcp_target, args)
            _same_registration(conn.registration)
            data = response.model_dump(mode="json")
            text = canonical(data)
            if len(text.encode()) > MAX_RESULT_BYTES:
                raise ToolError("mcp_result_size_limit", dispatched=True)
            return Outcome("success", text, data)
        result = await session.call_tool(
            tool.name, args, read_timeout_seconds=timedelta(seconds=min(CALL_TIMEOUT, tool.timeout)), meta=meta
        )
        if tool.server != "builtin":
            _same_registration(conn.registration)
        if len(canonical(result.model_dump(mode="json")).encode()) > MAX_RESULT_BYTES:
            raise ToolError("mcp_result_size_limit", dispatched=True)
        if tool.server == "builtin":
            data = result.structuredContent
            if (
                not isinstance(data, dict)
                or data.get("status") not in {"success", "denied", "failure", "unknown"}
                or not isinstance(data.get("text"), str)
                or (data["status"] == "success") == result.isError
                or data.get("data") is not None
                and not isinstance(data["data"], dict)
            ):
                raise ToolError("invalid_builtin_result", dispatched=True)
            return Outcome(data["status"], data["text"], data.get("data"))
        text = "\n".join(item.text for item in result.content if item.type == "text")
        text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "", text)
        return Outcome(
            "failure" if result.isError else "success",
            text or "External server returned no text.",
            result.structuredContent if isinstance(result.structuredContent, dict) else None,
        )

    return conn.execute(operation, cancel, min(CALL_TIMEOUT, tool.timeout), sent)
