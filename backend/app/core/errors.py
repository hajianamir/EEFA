"""Consistent API error envelope (Phase B, D20).

Shape: ``{"error": {"code", "message", "field_errors", "request_id"}}`` plus
a legacy ``"detail"`` mirror of the message so existing clients/tests that
read ``detail`` keep working during the transition. Structured logging with
request IDs is wired in core/logging.py.
"""
from __future__ import annotations

import logging

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .logging import get_request_id

logger = logging.getLogger("eefa.api")


def error_body(status_code: int, message: str, request: Request | None = None,
               field_errors: list[dict[str, Any]] | None = None, code: str | None = None) -> dict[str, Any]:
    rid = get_request_id()
    if request is not None:
        try:
            rid = str(request.state.request_id) or rid
        except Exception:
            logger.debug("request_id not present on request.state", exc_info=True)
    return {
        "error": {
            "code": code or _default_code(status_code),
            "message": message,
            "field_errors": field_errors or [],
            "request_id": rid,
        },
        "detail": message,
    }


def _default_code(status_code: int) -> str:
    return {
        400: "bad_request",
        401: "unauthorized",
        403: "forbidden",
        404: "not_found",
        409: "conflict",
        422: "validation_error",
        500: "internal_error",
    }.get(status_code, f"http_{status_code}")


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def _http_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, dict):
            message = str(detail.get("message") or detail.get("error") or "Request failed")
            body = error_body(exc.status_code, message, request)
            body["detail"] = detail  # preserve structured legacy details (e.g. carbon errors)
            return JSONResponse(status_code=exc.status_code, content=body)
        return JSONResponse(status_code=exc.status_code,
                            content=error_body(exc.status_code, str(detail), request))

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        field_errors = [
            {"loc": ".".join(str(p) for p in err.get("loc", ())), "msg": err.get("msg", ""), "type": err.get("type", "")}
            for err in exc.errors()
        ]
        message = "; ".join(f"{e['loc']}: {e['msg']}" for e in field_errors) or "Request validation failed"
        return JSONResponse(status_code=422,
                            content=error_body(422, message, request, field_errors=field_errors))

    @app.exception_handler(ValueError)
    async def _value_handler(request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(status_code=422,
                            content=error_body(422, str(exc), request))

    @app.exception_handler(Exception)
    async def _unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500,
                            content=error_body(500, "Internal server error (see server logs).", request))
