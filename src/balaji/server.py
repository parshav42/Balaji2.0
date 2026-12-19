"""Local-only FastAPI service + BALAJI browser dashboard."""
from __future__ import annotations
from contextlib import asynccontextmanager
import json
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit
from anyio import CancelScope, create_task_group, to_thread
from fastapi import FastAPI, File, HTTPException, UploadFile, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from balaji import agent, storage, config, rag, inference
from balaji import __version__
from balaji.inference_types import Cancellation, InferenceError
from balaji.voice_api import router as voice_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    config.apply_settings(config.load_settings())
    storage.init_db()
    yield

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
            same_origin = (source.scheme == target.scheme == "http"
                           and source.hostname == target.hostname
                           and source.hostname in {"127.0.0.1", "localhost"}
                           and (source.port or 80) == (target.port or 80))
        except ValueError:
            same_origin = False
        if not same_origin:
            return JSONResponse(status_code=403, content={"detail": "Cross-origin writes are blocked"})
    return await call_next(request)
WEB_ROOT = Path(__file__).parent / "web"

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


async def watch_disconnect(receive, cancel: Cancellation) -> None:
    while True:
        if (await receive())["type"] == "http.disconnect":
            cancel.cancel()
            return


def failure_status(exc: Exception) -> int:
    if not isinstance(exc, InferenceError):
        return 400
    return {"timeout": 504, "invalid_response": 502, "context_overflow": 400,
            "cancelled": 499}.get(exc.code, 503)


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
    return {"status": "ok", "model": config.MODEL, "embeddings": config.EMBED_MODEL or "keyword-only"}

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
    if isinstance(inp, LegacyChatIn) and inp.messages[-1].role != "user":
        raise HTTPException(status_code=422, detail="The last message must be from the user.")

    def answer():
        if isinstance(inp, LegacyChatIn):
            from .legacy_chat import chat_completion

            return {"reply": chat_completion([message.model_dump() for message in inp.messages], cancel=cancel)}
        return agent.ask(inp.message, inp.session_id, cancel=cancel)

    async with create_task_group() as group:
        group.start_soon(watch_disconnect, request.receive, cancel)
        try:
            result = await to_thread.run_sync(answer)
        except (InferenceError, ValueError) as exc:
            result = JSONResponse(status_code=failure_status(exc), content={
                "detail": str(exc), "code": getattr(exc, "code", "invalid_request")})
        finally:
            group.cancel_scope.cancel()
    return result


@app.post("/api/chat/stream")
def chat_stream(inp: ChatIn):
    cancel = Cancellation()

    async def events():
        stream = agent.ask_stream(inp.message, inp.session_id, cancel=cancel)
        try:
            # Do not abandon the worker thread: the disconnect listener interrupts its socket.
            while (event := await to_thread.run_sync(next, stream, None)) is not None:
                cancel.check()
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except (InferenceError, ValueError) as exc:
            if not cancel.cancelled:
                error = {"type": "error", "status": str(failure_status(exc)), "detail": str(exc),
                         "code": getattr(exc, "code", "invalid_request")}
                yield f"data: {json.dumps(error, ensure_ascii=False)}\n\n"
        finally:
            cancel.cancel()
            with CancelScope(shield=True):
                await to_thread.run_sync(stream.close)

    return ChatStreamResponse(events(), cancel=cancel, media_type="text/event-stream",
                              headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@app.get("/api/tasks")
def tasks():
    return storage.tasks(include_done=True)

@app.get("/api/memories")
def notes():
    return storage.notes()

@app.get("/api/history/{session_id}")
def history(session_id: str):
    if len(session_id) > 64 or not all(c.isalnum() or c in "_-" for c in session_id):
        raise HTTPException(status_code=400, detail="Invalid session")
    return storage.history(session_id, 100)

@app.get("/api/approvals/{session_id}")
def approvals(session_id: str):
    if len(session_id) > 64 or not all(c.isalnum() or c in "_-" for c in session_id):
        raise HTTPException(status_code=400, detail="Invalid session")
    return storage.pending_approvals(session_id)

@app.post("/api/approvals/{token}")
def approve(token: str, body: ApprovalIn):
    result = agent.decide_approval(token, body.approved)
    if result is None:
        raise HTTPException(status_code=404, detail="Approval request not found")
    return result

@app.get("/api/documents")
def documents():
    return storage.documents()

@app.post("/api/documents/upload")
async def upload(file: UploadFile = File(...)):
    name = file.filename or ""
    if Path(name).suffix.lower() not in {".txt", ".md", ".pdf"}:
        raise HTTPException(status_code=400, detail="Only .txt, .md or .pdf files")
    contents = await file.read(config.MAX_FILE_BYTES + 1)
    try:
        return rag.ingest_bytes(name, contents)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
