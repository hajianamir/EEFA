"""System routes (Phase-B enforcement split, D21): health, readiness,
auth login/me, module + technology/assumption registries, API root.
"""
from __future__ import annotations

from typing import Any

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import engine as eng
from .. import repositories
from ..core import security
from ..core.config import get_settings

router = APIRouter()
settings = get_settings()


@router.get("/api/health")
@router.get("/api/v1/health")
def health() -> dict[str, Any]:
    from ..repositories import outbox_stats
    return {"status": "ok", "service": "EEFA", "version": settings.version,
            "assumption_version": eng.ASSUMPTION_VERSION,
            "database": settings.database_display, "outbox": outbox_stats(),
            "time": datetime.now(timezone.utc).isoformat()}


@router.get("/api/ready")
@router.get("/api/v1/ready")
def ready() -> dict[str, Any]:
    from sqlalchemy import text
    from ..core.db import get_engine
    try:
        with get_engine().connect() as c:
            c.execute(text("SELECT 1"))
        return {"ready": True, "version": settings.version}
    except Exception as ex:
        raise HTTPException(503, f"Database not ready: {ex}")


@router.post("/api/v1/auth/login")
@router.post("/api/auth/login")
def login(body: LoginIn) -> dict[str, Any]:
    user = repositories.authenticate(body.username, body.password)
    if user is None:
        raise HTTPException(401, "Invalid username or password")
    # token_type is the OAuth2 scheme literal, not a credential (bandit B105 false positive).
    return {"access_token": security.create_access_token(user["username"], user["role"]),  # nosec B105
            "token_type": "bearer", "user": user}


@router.get("/api/v1/me")
@router.get("/api/me")
def me() -> dict[str, Any] | None:
    return security.get_current_user()


@router.get("/api/modules")
def modules_registry() -> dict[str, Any]:
    """Sec 10 registry: one entry per Section-5 module package."""
    from ..modules import MODULES
    out = []
    for key, meta in MODULES.items():
        out.append({**meta, "package": f"app.modules.{key}"})
    return {"modules": out, "count": len(out)}


@router.get("/api/technologies")
def technologies() -> dict[str, Any]: return {"technologies": eng.TECHNOLOGIES, "assumption_version": eng.ASSUMPTION_VERSION}


@router.get("/api/assumptions")
def assumptions() -> dict[str, Any]: return {"version": eng.ASSUMPTION_VERSION, "technologies": {k: {"name": v["name"], "source": v["source"],
    "capex_kw": v["capex_kw"], "cf": v["cf"], "life": v["life"],
    "citation": eng.CITATIONS.get(k, {})} for k, v in eng.TECHNOLOGIES.items()},
    "emission_factors_t_mwh": {k: v["emission_t_mwh"] for k, v in eng.TECHNOLOGIES.items()}}


@router.get("/")
def root() -> dict[str, Any]: return {"service": "EEFA API", "docs": "/docs", "health": "/api/health", "frontend": "http://localhost:3000"}


class LoginIn(BaseModel):
    username: str
    password: str
