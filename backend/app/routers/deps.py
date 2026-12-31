"""Shared route dependencies (Phase-B enforcement split, D21/F4).

Authorization and audit attribution derive ONLY from the verified JWT
claims (app.core.security). There are deliberately no header parameters:
client-supplied role/actor headers carry no authority anywhere (the
repository layer additionally re-derives the actor from the JWT).
"""
from __future__ import annotations

from typing import Any

from .. import repositories
from ..core import security


def actor_name() -> str:
    """Audit actor from the verified JWT claims (never from headers)."""
    user = security.get_current_user()
    return user["username"] if user else "system"


def require_role(allowed: list[str]) -> dict[str, Any]:
    """Authorize from JWT claims only.

    The legacy second header argument is gone: call sites pass only the
    allowed roles. security.require_role enforces claims-based checks.
    """
    return security.require_role(None, allowed)


def emit(event_type: str, payload: dict[str, Any], action: str, entity: str, before: Any = None) -> str:
    """Publish an outbox event + audit row with the JWT-derived actor."""
    return repositories.emit(event_type, payload, actor_name(), action, entity, before=before)
