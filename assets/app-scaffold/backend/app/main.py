from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .agent import handle_agent, load_env
from .database import connect, init_database
from .schemas import ChatRequest


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_env()
    init_database()
    yield


app = FastAPI(title="__PROJECT_NAME__ API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


@app.get("/api/health")
def health(conn=Depends(get_db)) -> dict[str, Any]:
    row = conn.execute("SELECT v FROM kv WHERE k = ?", ("project",)).fetchone()
    return {"ok": True, "project": row["v"] if row else "__PROJECT_NAME__"}


@app.post("/api/agent/chat")
def agent_chat(body: ChatRequest) -> dict[str, Any]:
    message = handle_agent([m.model_dump() for m in body.messages])
    return {"message": message}
