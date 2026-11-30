from typing import Literal

from fastapi import FastAPI, HTTPException
from openai import APIError
from pydantic import BaseModel, Field

from llm.llm import chat_completion

app = FastAPI()


@app.get("/")
def read_root():
    return {"Hello": "World"}


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=20_000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1)


@app.post("/api/chat")
def chat(request: ChatRequest):
    if request.messages[-1].role != "user":
        raise HTTPException(status_code=422, detail="The last message must be from the user.")

    messages = [
        {"role": message.role, "content": message.content}
        for message in request.messages
    ]
    try:
        reply = chat_completion(messages)
    except APIError as error:
        raise HTTPException(status_code=502, detail=f"Local LLM request failed: {error}") from error

    return {"reply": reply}