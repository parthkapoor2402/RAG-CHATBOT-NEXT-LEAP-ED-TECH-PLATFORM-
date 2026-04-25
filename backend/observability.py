from __future__ import annotations

import logging
import os
import traceback
import uuid
from contextvars import ContextVar
from typing import Any, Optional

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


_request_id: ContextVar[Optional[str]] = ContextVar("request_id", default=None)


def get_request_id() -> Optional[str]:
    return _request_id.get()


def set_request_id(value: str) -> None:
    _request_id.set(value)


def is_debug_enabled() -> bool:
    v = (os.environ.get("NEXTLEAP_DEBUG") or "").strip().lower()
    return v in {"1", "true", "yes", "on"}


def configure_logging() -> None:
    level_name = (os.environ.get("NEXTLEAP_LOG_LEVEL") or "INFO").strip().upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s [request_id=%(request_id)s] %(message)s",
    )


class _RequestIdAdapter(logging.LoggerAdapter):
    def process(self, msg: str, kwargs: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        extra = kwargs.get("extra") or {}
        extra = dict(extra)
        extra.setdefault("request_id", get_request_id() or "-")
        kwargs["extra"] = extra
        return msg, kwargs


def logger(name: str) -> logging.LoggerAdapter:
    return _RequestIdAdapter(logging.getLogger(name), {})


def new_request_id() -> str:
    return uuid.uuid4().hex


def error_response(
    *,
    status_code: int,
    request_id: Optional[str],
    message: str,
    error_type: str,
    detail: Any = None,
    exc: BaseException | None = None,
) -> JSONResponse:
    payload: dict[str, Any] = {
        "ok": False,
        "error": {
            "request_id": request_id,
            "message": message,
            "type": error_type,
        },
    }

    if detail is not None:
        payload["error"]["detail"] = detail

    if exc is not None and is_debug_enabled():
        payload["error"]["exception"] = repr(exc)
        payload["error"]["traceback"] = traceback.format_exception(type(exc), exc, exc.__traceback__)

    return JSONResponse(status_code=status_code, content=payload)


def http_exception_to_response(request: Request, exc: HTTPException) -> JSONResponse:
    rid = get_request_id()
    message = "Request failed"
    # Keep FastAPI's detail but wrap it in a consistent envelope.
    return error_response(
        status_code=exc.status_code,
        request_id=rid,
        message=message,
        error_type="http_error",
        detail=exc.detail,
    )

