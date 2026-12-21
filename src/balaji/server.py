"""Local-only FastAPI service + BALAJI browser dashboard."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from anyio import CancelScope, create_task_group, to_thread
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser
from starlette.middleware.trustedhost import TrustedHostMiddleware

from balaji import __version__, agent, api_auth, config, inference, rag, storage
from balaji.inference_types import Cancellation, InferenceError
from balaji.mcp import client as mcp_client
from balaji.mcp import dispatcher, state
from balaji.mcp.types import Caller
from balaji.voice_api import router as voice_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    from .capabilities import load, memory

    load()
    config.apply_settings(config.load_settings())
    if api_auth.required():
        api_auth.token()
    storage.init_db()
    memory.purge_expired()
    state.recover()
    from .mcp.lifecycle import prune

    prune(config.load_settings().audit_retention_days)
    try:
        yield
    finally:
        from .capabilities.browser import browser

        browser.close()
        mcp_client.close_all()


app = FastAPI(title="BALAJI Local Agent API", version=__version__, lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
app.include_router(voice_router)


@app.middleware("http")
async def reject_cross_origin_writes(request: Request, call_next):
    """Protect local browser actions from cross-site requests with a foreign Origin."""
    origin = request.headers.get("origin")
    if origin and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        try:
            source = urlsplit(origin)
            target = urlsplit(str(request.url))
            same_origin = (
                source.scheme == target.scheme == "http"
                and source.hostname == target.hostname
                and source.hostname in {"127.0.0.1", "localhost"}
                and (source.port or 80) == (target.port or 80)
            )
        except ValueError:
            same_origin = False
        if not same_origin:
            return JSONResponse(status_code=403, content={"detail": "Cross-origin writes are blocked"})
    if (
        request.url.path.startswith("/api/")
        and request.url.path not in {"/api/auth", "/api/auth/status"}
        and not api_auth.authorized(request.headers.get("authorization"), request.cookies.get(api_auth.COOKIE))
    ):
        return JSONResponse(status_code=401, content={"detail": "Local operator authentication required"})
    if request.url.path.startswith("/chat/") or request.url.path == "/" or request.url.path.startswith("/api/"):
        authority, cookie = state.browser_caller(request.cookies.get("balaji_caller"))
        request.state.authority = authority
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        if cookie:
            response.set_cookie(
                "balaji_caller", cookie, httponly=True, samesite="strict", max_age=state.CALLER_SECONDS, path="/"
            )
        return response
    return await call_next(request)


WEB_ROOT = Path(__file__).parent / "web"
app.mount("/chat", StaticFiles(directory=WEB_ROOT / "chat", html=True), name="chat")


class LoginIn(BaseModel):
    token: str = Field(min_length=1, max_length=128)


@app.get("/api/auth/status")
def auth_status(request: Request):
    return {
        "authenticated": api_auth.authorized(request.headers.get("authorization"), request.cookies.get(api_auth.COOKIE))
    }


@app.post("/api/auth")
def auth_login(inp: LoginIn):
    secret = api_auth.token()
    if not api_auth.matches(inp.token, secret):
        raise HTTPException(status_code=403, detail="Invalid local operator token")
    response = JSONResponse({"authenticated": True})
    response.set_cookie(api_auth.COOKIE, api_auth.cookie_value(secret), httponly=True, samesite="strict", path="/")
    return response


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(default="web", min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class LegacyMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=20_000)


class LegacyChatIn(BaseModel):
    messages: list[LegacyMessage] = Field(min_length=1, max_length=100)


class ApprovalIn(BaseModel):
    approved: bool
    session_id: str | None = Field(default=None, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


async def watch_disconnect(receive, cancel: Cancellation) -> None:
    while True:
        if (await receive())["type"] == "http.disconnect":
            cancel.cancel()
            return


def failure_status(exc: Exception) -> int:
    if not isinstance(exc, InferenceError):
        return 400
    return {"timeout": 504, "invalid_response": 502, "context_overflow": 400, "cancelled": 499}.get(exc.code, 503)


class ChatStreamResponse(StreamingResponse):
    """Listen for disconnects even while the worker is waiting for its first token."""

    def __init__(self, content, *, cancel: Cancellation, **kwargs):
        super().__init__(content, **kwargs)
        self.cancel = cancel

    async def __call__(self, scope, receive, send):
        async with create_task_group() as group:

            async def disconnect():
                await watch_disconnect(receive, self.cancel)
                group.cancel_scope.cancel()

            group.start_soon(disconnect)
            try:
                await super().stream_response(send)
            except OSError:
                self.cancel.cancel()
            finally:
                self.cancel.cancel()
                group.cancel_scope.cancel()
                with CancelScope(shield=True):
                    await self.body_iterator.aclose()
        if self.background is not None:
            await self.background()


@app.get("/", response_class=HTMLResponse)
def index():
    return (WEB_ROOT / "index.html").read_text(encoding="utf-8")


@app.get("/dashboard.js", include_in_schema=False)
def dashboard_script():
    return FileResponse(WEB_ROOT / "dashboard.js", media_type="text/javascript")


@app.get("/health")
def health():
    return (
        {"status": "ok", "service": "balaji"}
        if api_auth.required()
        else {
            "status": "ok",
            "service": "balaji",
            "model": config.MODEL,
            "embeddings": config.EMBED_MODEL or "keyword-only",
        }
    )


@app.get("/api/status")
def api_status():
    try:
        inference.local_model(config.MODEL, inference.installed_models())
    except InferenceError:
        return {"model": config.MODEL, "available": False}
    return {"model": config.MODEL, "available": True}


@app.post("/api/chat")
async def chat(inp: ChatIn | LegacyChatIn, request: Request):
    cancel = Cancellation()
    caller = Caller(request.state.authority, inp.session_id if isinstance(inp, ChatIn) else "react")
    if isinstance(inp, LegacyChatIn) and inp.messages[-1].role != "user":
        raise HTTPException(status_code=422, detail="The last message must be from the user.")

    def answer():
        if isinstance(inp, LegacyChatIn):
            from .legacy_chat import chat_completion

            return {
                "reply": chat_completion(
                    [message.model_dump() for message in inp.messages], cancel=cancel, caller=caller
                )
            }
        return agent.ask(inp.message, inp.session_id, cancel=cancel, caller=caller)

    async with create_task_group() as group:
        group.start_soon(watch_disconnect, request.receive, cancel)
        try:
            result = await to_thread.run_sync(answer)
        except (InferenceError, ValueError) as exc:
            result = JSONResponse(
                status_code=failure_status(exc),
                content={"detail": str(exc), "code": getattr(exc, "code", "invalid_request")},
            )
        finally:
            group.cancel_scope.cancel()
    return result


@app.post("/api/chat/stream")
def chat_stream(inp: ChatIn, request: Request = None):  # type: ignore[assignment]  # FastAPI injects Request; Python tests call directly.
    cancel = Cancellation()
    caller = (
        Caller(request.state.authority, inp.session_id) if request is not None else state.local_caller(inp.session_id)
    )

    async def events():
        stream = agent.ask_stream(inp.message, inp.session_id, cancel=cancel, caller=caller)
        try:
            # Do not abandon the worker thread: the disconnect listener interrupts its socket.
            while (event := await to_thread.run_sync(next, stream, None)) is not None:
                cancel.check()
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except (InferenceError, ValueError) as exc:
            if not cancel.cancelled:
                error = {
                    "type": "error",
                    "status": str(failure_status(exc)),
                    "detail": str(exc),
                    "code": getattr(exc, "code", "invalid_request"),
                }
                yield f"data: {json.dumps(error, ensure_ascii=False)}\n\n"
        finally:
            cancel.cancel()
            with CancelScope(shield=True):
                await to_thread.run_sync(stream.close)

    return ChatStreamResponse(
        events(),
        cancel=cancel,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _read_tool(name: str, arguments: dict, key: str, request: Request):
    outcome = dispatcher.invoke(
        name, arguments, Caller(request.state.authority, "dashboard"), automatic=True, defer=False
    )
    if not outcome.ok:
        raise HTTPException(status_code=403 if outcome.status == "denied" else 503, detail=outcome.text)
    return (outcome.data or {}).get(key, [])


@app.get("/api/tasks")
def tasks(request: Request):
    return _read_tool("list_tasks", {"include_done": True}, "tasks", request)


@app.get("/api/memories")
def notes(request: Request):
    return _read_tool("search_memory", {}, "memories", request)


@app.get("/api/history/{session_id}")
def history(session_id: str):
    if len(session_id) > 64 or not all(c.isalnum() or c in "_-" for c in session_id):
        raise HTTPException(status_code=400, detail="Invalid session")
    return storage.history(session_id, 100)


@app.get("/api/approvals/{session_id}")
def approvals(session_id: str, request: Request):
    if len(session_id) > 64 or not all(c.isalnum() or c in "_-" for c in session_id):
        raise HTTPException(status_code=400, detail="Invalid session")
    return state.pending_for(Caller(request.state.authority, session_id))


@app.post("/api/approvals/{token}")
async def approve(token: str, body: ApprovalIn, request: Request):
    row = state.approval(token)
    caller = Caller(request.state.authority, body.session_id or (row["session_id"] if row else "unknown"))
    cancel = Cancellation()
    async with create_task_group() as group:
        group.start_soon(watch_disconnect, request.receive, cancel)
        try:
            result = await to_thread.run_sync(
                lambda: agent.decide_approval(token, body.approved, caller=caller, cancel=cancel)
            )
        finally:
            group.cancel_scope.cancel()
    if result is None:
        raise HTTPException(status_code=404, detail="Approval request not found")
    return result


@app.get("/api/documents")
def documents(request: Request):
    return _read_tool("list_documents", {}, "documents", request)


class DocumentUploadTooLarge(MultiPartException):
    pass


async def bounded_document_upload(request: Request):
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > config.MAX_FILE_BYTES + 16384:
            raise DocumentUploadTooLarge("Document exceeds the 5 MiB upload limit.")
        yield chunk


@app.post("/api/documents/upload")
async def upload(request: Request):
    if request.headers.get("content-type", "").partition(";")[0].lower() != "multipart/form-data":
        raise HTTPException(415, "Send one document in the multipart file field.")
    try:
        form = await MultiPartParser(
            request.headers, bounded_document_upload(request), max_files=1, max_fields=0
        ).parse()
    except DocumentUploadTooLarge as exc:
        raise HTTPException(413, str(exc)) from exc
    except MultiPartException as exc:
        raise HTTPException(400, "Send one document in the file field.") from exc
    try:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise HTTPException(400, "A document file is required.")
        name = file.filename or ""
        if Path(name).suffix.lower() not in rag.FORMATS:
            raise HTTPException(400, "Unsupported document format.")
        contents = await file.read(config.MAX_FILE_BYTES + 1)
        if len(contents) > config.MAX_FILE_BYTES:
            raise HTTPException(413, "Document exceeds the 5 MiB upload limit.")
    finally:
        await form.close()
    try:
        from balaji.capabilities.documents import selected_upload

        cancel = Cancellation()
        caller = Caller(request.state.authority, "document-upload")
        with selected_upload(name, contents) as arguments:
            async with create_task_group() as group:
                group.start_soon(watch_disconnect, request.receive, cancel)
                try:
                    result = await to_thread.run_sync(
                        lambda: dispatcher.invoke(
                            "documents__ingest_upload",
                            arguments,
                            caller,
                            approval=lambda _name, _args: True,
                            cancel=cancel,
                            defer=False,
                        )
                    )
                finally:
                    group.cancel_scope.cancel()
        if not result.ok:
            raise HTTPException(status_code=403 if result.status == "denied" else 400, detail=result.text)
        return result.data
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class ToolToggle(BaseModel):
    enabled: bool


class PermissionChange(BaseModel):
    mode: Literal["deny", "ask", "once", "session", "always"]


class ToolInvocation(BaseModel):
    arguments: dict = Field(default_factory=dict)
    session_id: str = Field(default="react", min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


@app.get("/api/tools")
def list_tools():
    from .mcp.admin import tool_list

    return tool_list()


@app.post("/api/tools/{tool_id}/enabled")
def toggle_tool(tool_id: str, body: ToolToggle):
    from .mcp.admin import find_tool
    from .mcp.sdk import inventory
    from .mcp.types import ToolError

    try:
        tool = find_tool(tool_id)
        inventory.set_enabled(tool.id, body.enabled)
    except ToolError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from None
    return {"enabled": body.enabled}


@app.post("/api/tools/{tool_id}/invoke")
async def invoke_tool(tool_id: str, body: ToolInvocation, request: Request):
    from dataclasses import asdict

    cancel = Cancellation()
    caller = Caller(request.state.authority, body.session_id)
    async with create_task_group() as group:
        group.start_soon(watch_disconnect, request.receive, cancel)
        try:
            outcome = await to_thread.run_sync(
                lambda: dispatcher.invoke(tool_id, body.arguments, caller, cancel=cancel)
            )
            if outcome.pending:
                state.save_pending(caller, outcome.pending)
        finally:
            group.cancel_scope.cancel()
    return asdict(outcome) | {"pending": dispatcher.public_pending(outcome.pending)}


@app.get("/api/mcp")
def list_mcp():
    from .mcp.admin import server_list

    return server_list()


@app.post("/api/mcp/{server_id}/connection")
def change_connection(server_id: str, body: ToolToggle):
    from .mcp.admin import connect, disconnect
    from .mcp.types import ToolError

    try:
        (connect if body.enabled else disconnect)(server_id)
    except ToolError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from None
    return {"enabled": body.enabled}


@app.get("/api/permissions")
def list_permissions():
    return state.permissions()


@app.post("/api/permissions/{tool_id}")
def change_permission(tool_id: str, body: PermissionChange):
    from .mcp.admin import find_tool
    from .mcp.types import ToolError

    try:
        tool = find_tool(tool_id)
        if body.mode == "deny":
            state.revoke(tool.id)
        else:
            if tool.confirmation_required and body.mode != "ask":
                raise ToolError("Individual confirmation required", "denied")
            state.set_permission(tool, body.mode)
    except ToolError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from None
    return {"mode": body.mode}


@app.get("/api/executions")
def execution_history(session_id: str | None = None, limit: int = 50):
    from .mcp.lifecycle import history

    return history(limit, session=session_id)


@app.get("/api/executions/{execution_id}")
def execution_details(execution_id: str):
    from .mcp.lifecycle import details

    value = details(execution_id)
    if value is None:
        raise HTTPException(404, "Execution not found")
    return value


@app.post("/api/executions/{execution_id}/cancel")
def cancel_tool(execution_id: str, request: Request):
    from .mcp.lifecycle import cancel_execution, details

    value = details(execution_id)
    if not value:
        raise HTTPException(404, "Active execution not found for this browser")
    caller = Caller(request.state.authority, value["session_id"])
    if value["state"] == "awaiting_approval":
        with storage.connection() as db:
            row = db.execute(
                "SELECT b.id FROM mcp_approval_bindings b JOIN approvals a ON b.id=a.id "
                "WHERE b.execution_id=? AND b.caller=? AND a.status='pending'",
                (execution_id, caller.authority),
            ).fetchone()
        if row:
            stop = Cancellation()
            stop.cancel()
            dispatcher.decide(row["id"], False, caller, cancel=stop)
            return {"cancelled": True}
    if not cancel_execution(execution_id, caller):
        raise HTTPException(404, "Active execution not found for this browser")
    return {"cancelled": True}


@app.get("/api/audit")
def audit_history(limit: int = 50, tool_id: str | None = None, session_id: str | None = None):
    return state.recent_audit(limit, tool_id=tool_id, session=session_id)
