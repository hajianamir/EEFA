"""EEFA application composition root (Phase-B enforcement split, D21).

This module only wires the application together: settings/logging, the
FastAPI app with envelope + request-id + CORS + JWT-auth middleware, the
lifespan (DB init + outbox worker), and router mounting. All routes live
in app.routers.* (calc, projects, reports, carriers, levelized, system);
persistence in repositories/outbox; calculations in modules/* packages.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core import security
from .core.config import get_settings
from .core.db import init_db
from .core.errors import register_error_handlers
from .core.logging import RequestIdMiddleware, configure_logging
from .outbox import start_outbox_worker, stop_outbox_worker
from .routers import calc, carriers, levelized, projects, reports, system

settings = get_settings()
logger = logging.getLogger("eefa.main")
configure_logging(settings.log_level)
if not settings.jwt_secret:
    logging.getLogger("eefa.security").warning(
        "EEFA_JWT_SECRET is not set: using the documented local-dev fallback secret. "
        "Set EEFA_JWT_SECRET in any shared deployment (see .env.example).")


@asynccontextmanager
async def lifespan(_app: Any) -> AsyncIterator[None]:
    init_db()
    if settings.outbox_worker:
        start_outbox_worker()
    yield
    stop_outbox_worker()


app = FastAPI(title="Energy Economy & Financial Analysis (EEFA)", version=settings.version,
              description="LCOE/VALCOE and comprehensive techno-economic analysis. See /docs and docs/STANDARDS.md.",
              lifespan=lifespan)
register_error_handlers(app)
# Middleware (innermost first): Auth -> RequestId -> CORS (outermost).
app.add_middleware(security.AuthMiddleware)
app.add_middleware(RequestIdMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins_list,
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

for _router in (system.router, calc.router, projects.router, reports.router, carriers.router, levelized.router):
    app.include_router(_router)
