from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from rag import answer, collection

app = FastAPI(title="Scheme Sahayak API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.get("/")
def root():
    return {"service": "Scheme Sahayak API", "docs": "/docs", "health": "/health"}

class Msg(BaseModel):
    role: str
    content: str


class ChatIn(BaseModel):
    question: str
    history: list[Msg] = []


@app.get("/health")
def health():
    return {"ok": True, "chunks": collection.count()}


@app.post("/chat")
def chat(body: ChatIn):
    if collection.count() == 0:
        raise HTTPException(400, "No documents indexed. Run: python ingest.py")
    try:
        return answer(body.question, [m.model_dump() for m in body.history])
    except Exception as e:
        raise HTTPException(500, str(e))
