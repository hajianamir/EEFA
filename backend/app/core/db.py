"""Database engine/session management (Phase B, D18).

SQLAlchemy 2.x engine built from ``EEFA_DB`` (see core.config): PostgreSQL
(``postgresql+psycopg://``) is the primary target; SQLite is the explicit
local fallback with WAL journal mode, ``busy_timeout`` and foreign-key
enforcement (documented in the UI/logs via /api/health ``database`` field).
``init_db()`` creates the schema (dev/test path) and seeds RBAC users;
production/Windows bootstrap runs Alembic migrations instead
(``alembic upgrade head``), which create the identical schema.
"""
from __future__ import annotations

import logging
import os
import threading
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from .config import get_settings
from .models import Base, User

logger = logging.getLogger("eefa.db")

_engine: Engine | None = None
_SessionFactory: sessionmaker[Session] | None = None
_initialized = False
_init_lock = threading.Lock()


def get_engine() -> Engine:
    global _engine, _SessionFactory
    if _engine is None:
        settings = get_settings()
        url = settings.database_url
        connect_args = {}
        if url.startswith("sqlite"):
            connect_args = {"check_same_thread": False}
        _engine = create_engine(url, connect_args=connect_args, pool_pre_ping=True, future=True)
        if url.startswith("sqlite"):
            @event.listens_for(_engine, "connect")
            def _sqlite_pragmas(dbapi_connection: Any, _record: Any) -> None:
                cur = dbapi_connection.cursor()
                cur.execute("PRAGMA journal_mode=WAL")
                cur.execute("PRAGMA busy_timeout=5000")
                cur.execute("PRAGMA foreign_keys=ON")
                cur.close()
        _SessionFactory = sessionmaker(bind=_engine, future=True, expire_on_commit=False)
    return _engine


def _ensure_initialized() -> None:
    """Run init_db() once (also covers TestClient-without-lifespan usage)."""
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if not _initialized:
            _initialized = True  # set first: init_db internally uses session_scope
            init_db()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Transactional session: commit on success, rollback on error."""
    _ensure_initialized()
    global _SessionFactory
    if _SessionFactory is None:
        _SessionFactory = sessionmaker(bind=get_engine(), future=True, expire_on_commit=False)
    session = _SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def reset_engine_for_tests() -> None:
    """Drop cached engine (test suites set EEFA_DB before import; this guards
    against engine reuse across differently-configured imports in one process)."""
    global _engine, _SessionFactory, _initialized
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionFactory = None
    _initialized = False


_SEED_USERS = [
    ("analyst", "EEFA_SEED_ANALYST_PASSWORD", "analyst123"),
    ("reviewer", "EEFA_SEED_REVIEWER_PASSWORD", "reviewer123"),
    ("manager", "EEFA_SEED_MANAGER_PASSWORD", "manager123"),
    ("admin", "EEFA_SEED_ADMIN_PASSWORD", "admin123"),
]


def init_db(seed: bool = True) -> None:
    """Create tables if absent and seed RBAC users (dev/startup path).

    Alembic deployments skip create_all semantics by running migrations;
    init_db remains idempotent either way.
    """
    from .security import hash_password  # local: avoids a core import cycle

    engine = get_engine()
    Base.metadata.create_all(engine)
    if not seed:
        return
    with session_scope() as s:
        existing = {u.username for u in s.query(User).all()}
        created = []
        for username, env_key, dev_pw in _SEED_USERS:
            if username in existing:
                continue
            password = os.environ.get(env_key) or dev_pw
            s.add(User(id=str(uuid.uuid4()), username=username,
                       password_hash=hash_password(password), role=username,
                       created_at=datetime.now(timezone.utc).isoformat()))
            created.append(username)
        if created:
            logger.warning(
                "Seeded dev RBAC users %s with default local passwords — set %s env vars "
                "(or EEFA_SEED_*_PASSWORD) before any shared deployment.",
                created, "EEFA_SEED_<ROLE>_PASSWORD")
