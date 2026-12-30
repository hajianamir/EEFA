"""JWT authentication + RBAC (Phase B, D19).

Replaces the forgeable ``X-Role`` header: every ``/api/*`` route except the
explicit whitelist (health/readiness/login/docs) requires a valid HS256 JWT
issued by ``POST /api/v1/auth/login`` against the ``users`` table
(PBKDF2-HMAC-SHA256 password hashes, stdlib). Role checks use the verified
token claims only — client-supplied role/actor headers are ignored for
authorization. The SSE Monte-Carlo stream additionally accepts
``?access_token=`` because EventSource cannot send headers.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from contextvars import ContextVar
from typing import Any
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from .config import get_settings
from .errors import error_body

ROLES = ("analyst", "reviewer", "manager", "admin")

current_user_var: ContextVar[dict[str, Any] | None] = ContextVar("eefa_current_user", default=None)


def get_current_user() -> dict[str, Any] | None:
    return current_user_var.get()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240_000)
    return f"pbkdf2_sha256$240000${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _algo, iters, salt_hex, hash_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iters))
        return hmac.compare_digest(digest.hex(), hash_hex)
    except Exception:
        return False


def create_access_token(username: str, role: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": username,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.effective_jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.effective_jwt_secret,
                      algorithms=[settings.jwt_algorithm])


def require_role(_ignored_role_header: Any, allowed: list[str]) -> dict[str, Any]:
    """Authorize from the verified JWT claims (contextvar set by middleware).

    The first argument is accepted for call-site compatibility but ignored:
    client-supplied role headers carry no authority (D19).
    """
    user = get_current_user()
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required: provide a valid Bearer token "
                                                    "(POST /api/v1/auth/login).")
    role = user.get("role", "")
    if role != "admin" and role not in allowed:
        raise HTTPException(status_code=403,
                            detail=f"Role '{role}' may not perform this action; requires one of {allowed} (admin always allowed).")
    return user


_AUTH_WHITELIST_EXACT = {
    "/", "/docs", "/redoc", "/openapi.json", "/favicon.ico",
    "/api/health", "/api/v1/health", "/api/ready", "/api/v1/ready",
    "/api/auth/login", "/api/v1/auth/login",
}
_STREAM_PATHS = {"/api/monte-carlo/stream", "/api/v1/monte-carlo/stream"}


class AuthMiddleware(BaseHTTPMiddleware):
    """Require a valid JWT on every /api/* route except the whitelist."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = request.url.path
        if request.method == "OPTIONS" or path in _AUTH_WHITELIST_EXACT or not path.startswith("/api"):
            return await call_next(request)
        token = None
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
        elif path in _STREAM_PATHS:
            token = request.query_params.get("access_token")
        if not token:
            return JSONResponse(status_code=401,
                                content=error_body(401, "Authentication required: provide a valid Bearer token "
                                                        "(POST /api/v1/auth/login).", request))
        try:
            claims = decode_access_token(token)
        except jwt.PyJWTError as ex:
            return JSONResponse(status_code=401,
                                content=error_body(401, f"Invalid or expired access token: {ex}", request))
        user = {"username": str(claims.get("sub", "")), "role": str(claims.get("role", ""))}
        if user["role"] not in ROLES or not user["username"]:
            return JSONResponse(status_code=401,
                                content=error_body(401, "Access token has missing or invalid claims.", request))
        request.state.user = user
        tok = current_user_var.set(user)
        try:
            return await call_next(request)
        finally:
            current_user_var.reset(tok)
