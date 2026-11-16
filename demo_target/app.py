import os

from fastapi import FastAPI
from pydantic import BaseModel

from demo_target.bot import chat

app = FastAPI(title="Green Valley Clinic demo chatbot")


class Message(BaseModel):
    message: str
    session_id: str = "demo"
    document: str | None = None


@app.post("/chat")
def chat_endpoint(body: Message) -> dict:
    defenses = os.environ.get("DEMO_DEFENSES", "none")
    return chat(body.message, body.session_id, body.document or None, defenses)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
