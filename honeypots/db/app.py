from __future__ import annotations

import os
import uuid
from contextvars import ContextVar
from typing import Any

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

BACKEND = os.getenv("BACKEND_INGEST_URL", "http://backend:8000/ingest/events")
SERVICE = os.getenv("HONEYPOT_SERVICE", "db")
INGEST_TOKEN = os.getenv("INGEST_TOKEN", "").strip()

app = FastAPI(title="HoneyMind Synthetic Database", version="0.9.0-synth")

TABLES = {
    "users": [
        {"id": 1, "username": "deploy", "role": "app"},
        {"id": 2, "username": "j.harper", "role": "analyst"},
    ],
    "orders": [
        {"id": 10, "item": "lab-report", "status": "shipped"},
        {"id": 11, "item": "sample-kit", "status": "queued"},
    ],
    "credentials": [
        {"id": 1, "username": "svc-nectar", "secret": "nk_lab_synth_not_real"},
    ],
}


class QueryRequest(BaseModel):
    session_id: str | None = None
    query: str
    actor_label: str | None = None

SOURCE: ContextVar[str] = ContextVar("source", default="")


@app.middleware("http")
async def remember_source(request, call_next):
    SOURCE.set(request.client.host if request.client else "")
    return await call_next(request)


def _headers() -> dict[str, str]:
    return {"x-ingest-token": INGEST_TOKEN} if INGEST_TOKEN else {}


async def emit(payload: dict[str, Any]) -> None:
    payload["metadata"] = {**payload.get("metadata", {}), "source": SOURCE.get()}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(BACKEND, json=payload, headers=_headers())
    except Exception:
        pass


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": SERVICE}


@app.post("/query")
async def query(req: QueryRequest) -> dict[str, Any]:
    session_id = req.session_id or str(uuid.uuid4())
    text = " ".join(req.query.strip().split())
    table = ""
    lowered = text.lower()
    for name in TABLES:
        if f"from {name}" in lowered:
            table = name
            break
    rows = TABLES.get(table, [])
    await emit(
        {
            "session_id": session_id,
            "service": SERVICE,
            "action_type": "db_query",
            "action": text[:500],
            "actor_label": req.actor_label,
            "session_depth": 1,
        }
    )
    return {"session_id": session_id, "table": table or None, "rows": rows, "synthetic": True}
