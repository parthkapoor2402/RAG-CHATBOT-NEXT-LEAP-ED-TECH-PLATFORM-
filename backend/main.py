from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
from fastapi.responses import Response

from .courses_catalog import read_courses_catalog_meta
from .env_load import bootstrap_dotenv, groq_key_configured
from .observability import (
    configure_logging,
    error_response,
    get_request_id,
    http_exception_to_response,
    logger,
    new_request_id,
    set_request_id,
)
from .schemas import ChatRequest, ChatResponse, CitationOut, HealthResponse

bootstrap_dotenv()

configure_logging()
log = logger(__name__)

app = FastAPI(title="NextLeap RAG Chat", version="0.1.0")

_origins = os.environ.get(
    "NEXTLEAP_CORS_ORIGINS",
    "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:4173,http://localhost:4173",
)
_origin_list = [o.strip() for o in _origins.split(",") if o.strip()]
_cors_regex = (os.environ.get("NEXTLEAP_CORS_ORIGIN_REGEX") or "").strip() or None
_cors_kw: dict[str, Any] = {
    "allow_origins": _origin_list,
    "allow_credentials": True,
    "allow_methods": ["*"],
    "allow_headers": ["*"],
}
if _cors_regex:
    _cors_kw["allow_origin_regex"] = _cors_regex
app.add_middleware(CORSMiddleware, **_cors_kw)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
    rid = request.headers.get("x-request-id") or new_request_id()
    set_request_id(rid)
    try:
        response: Response = await call_next(request)
    except HTTPException as exc:
        log.info("HTTP error %s: %s", exc.status_code, exc.detail)
        response = http_exception_to_response(request, exc)
    except Exception as exc:  # noqa: BLE001
        log.exception("Unhandled server error")
        response = error_response(
            status_code=500,
            request_id=get_request_id(),
            message="Internal server error",
            error_type="unhandled_exception",
            exc=exc,
        )
    response.headers["x-request-id"] = rid
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):  # noqa: ARG001
    log.info("HTTP error %s: %s", exc.status_code, exc.detail)
    return http_exception_to_response(request, exc)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):  # noqa: ARG001
    log.exception("Unhandled server error")
    # Keep message generic unless NEXTLEAP_DEBUG=1, where `error_response` includes traceback.
    return error_response(
        status_code=500,
        request_id=get_request_id(),
        message="Internal server error",
        error_type="unhandled_exception",
        exc=exc,
    )


def _root() -> Path:
    return Path(__file__).resolve().parents[1]


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    active = _root() / "data" / "embeddings" / "active.json"
    courses_path = _root() / "data" / "structured" / "courses.json"
    ok_json, gen_at, latest_lu = read_courses_catalog_meta(courses_path)
    return HealthResponse(
        ok=True,
        chroma_index_present=active.is_file(),
        groq_key_present=groq_key_configured(),
        courses_json_present=ok_json,
        courses_generated_at=gen_at,
        courses_latest_last_updated=latest_lu,
    )


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    bootstrap_dotenv()
    from phases.phase4 import answer_with_rag

    history = None
    if req.messages:
        history = [{"role": m.role, "content": m.content} for m in req.messages]

    try:
        res = answer_with_rag(req.message, cohort_id=req.cohort_id, history=history)
    except RuntimeError as e:
        if "GROQ_API_KEY" in str(e):
            log.warning("Groq key missing/misconfigured: %s", str(e))
            raise HTTPException(status_code=503, detail=str(e)) from e
        log.exception("RuntimeError in RAG pipeline")
        raise
    except Exception as e:  # noqa: BLE001
        log.exception("Exception in RAG pipeline")
        # Return a stable message; full details appear in logs, and optionally in JSON when NEXTLEAP_DEBUG=1.
        raise HTTPException(status_code=500, detail="RAG pipeline error") from e

    cites = [
        CitationOut(source_url=c.source_url, cohort_id=c.cohort_id, snippet=c.snippet) for c in res.citations
    ]
    return ChatResponse(
        answer=res.answer,
        citations=cites,
        skipped_llm=res.skipped_llm,
        refusal_reason=res.refusal_reason,
    )
