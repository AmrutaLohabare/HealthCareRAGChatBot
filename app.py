"""
app.py  -  serves the healthcare RAG bot over HTTP.
Run:  uvicorn app:app --port 8000   ->  POST /chat  {"question": "..."}
"""
from fastapi import FastAPI
from pydantic import BaseModel

from rag_bot import ask

app = FastAPI(title="Healthcare Support Bot")


class Question(BaseModel):
    question: str


@app.post("/chat")
def chat(payload: Question):
    return {"answer": ask(payload.question)}
