"""Repositories (Phase B, D16/D17): all SQLAlchemy persistence for the API.

Business writes and their Outbox events + audit rows are committed in ONE
transaction (``session_scope``), giving the transactional-outbox guarantee:
an event can never exist without its business change or vice-versa.
Audit payloads are redacted (secrets/PII-shaped keys) before storage (D19).
"""
from __future__ import annotations

import copy
import json
import uuid
from datetime import datetime, timezone

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .core.db import session_scope
from .core.models import AuditRow, OutboxEvent, Project, Scenario, User
from .core.security import get_current_user, verify_password

_SECRET_MARKERS = ("password", "token", "secret", "api_key", "apikey", "authorization", "credential")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def redact(obj: Any) -> Any:
    """Deep-copy with secret-shaped values replaced by '***' (D19 audit redaction)."""
    if isinstance(obj, dict):
        return {k: ("***" if any(m in str(k).lower() for m in _SECRET_MARKERS) else redact(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact(v) for v in obj]
    return copy.deepcopy(obj)


def _actor(actor: str) -> str:
    user = get_current_user()
    return user["username"] if user else (actor or "system")


def emit_event(session: Session, event_type: str, payload: dict[str, Any], actor: str, action: str, entity: str,
               before: Any = None, idempotency_key: str | None = None) -> str:
    """Insert OutboxEvent + AuditRow within the caller's transaction."""
    now = _now()
    event_id = str(uuid.uuid4())
    session.add(OutboxEvent(
        id=event_id, event_type=event_type, payload=json.dumps(redact(payload)), created_at=now,
        published=0, status="pending", attempts=0, idempotency_key=idempotency_key))
    session.add(AuditRow(
        id=str(uuid.uuid4()), actor=_actor(actor), action=action, entity=str(entity),
        before=json.dumps(redact(before)) if before is not None else None,
        after=json.dumps(redact(payload)), created_at=now))
    return event_id


def emit(event_type: str, payload: dict[str, Any], actor: str, action: str, entity: str, before: Any = None) -> str:
    """Standalone emit (own transaction) — legacy call-site compatibility."""
    with session_scope() as s:
        return emit_event(s, event_type, payload, actor, action, entity, before=before)


# --------------------------------------------------------------------- users
def authenticate(username: str, password: str) -> dict[str, Any] | None:
    with session_scope() as s:
        user = s.execute(select(User).where(User.username == username)).scalar_one_or_none()
        if user is None or not verify_password(password, user.password_hash):
            return None
        return {"username": user.username, "role": user.role}


def create_user(username: str, role: str, password: str) -> dict[str, Any]:
    from .core.security import hash_password
    with session_scope() as s:
        if s.execute(select(User).where(User.username == username)).scalar_one_or_none() is not None:
            raise ValueError(f"User '{username}' already exists.")
        s.add(User(id=str(uuid.uuid4()), username=username, password_hash=hash_password(password),
                   role=role, created_at=_now()))
    return {"username": username, "role": role}


# ------------------------------------------------------------------ projects
def create_project(name: str, inputs: dict[str, Any], actor: str) -> str:
    pid = str(uuid.uuid4())
    now = _now()
    payload = {"name": name, "inputs": inputs}
    with session_scope() as s:
        s.add(Project(id=pid, name=name, payload=json.dumps(payload), created_at=now,
                      updated_at=now, status="draft", approved_by=None))
        s.add(Scenario(id=str(uuid.uuid4()), project_id=pid, name="Base case",
                       payload=json.dumps(inputs), created_at=now))
        emit_event(s, "project.created", {"project_id": pid, "name": name}, actor, "create_project", pid)
    return pid


def list_projects() -> list[dict[str, Any]]:
    with session_scope() as s:
        rows = s.execute(select(Project).order_by(Project.created_at.desc())).scalars().all()
        return [{"id": r.id, "name": r.name, "payload": r.payload, "status": r.status,
                 "approved_by": r.approved_by, "created_at": r.created_at} for r in rows]


def get_project(pid: str) -> dict[str, Any] | None:
    with session_scope() as s:
        r = s.execute(select(Project).where(Project.id == pid)).scalar_one_or_none()
        if r is None:
            return None
        return {"id": r.id, "name": r.name, "payload": json.loads(r.payload), "status": r.status}


def approve_project(pid: str, actor: str) -> bool:
    with session_scope() as s:
        r = s.execute(select(Project).where(Project.id == pid)).scalar_one_or_none()
        if r is None:
            return False
        r.status = "approved"
        r.approved_by = _actor(actor)
        r.updated_at = _now()
        emit_event(s, "project.approved", {"project_id": pid}, actor, "approve_project", pid)
        return True


def add_scenario(pid: str, name: str, inputs: dict[str, Any], actor: str) -> str | None:
    sid = str(uuid.uuid4())
    with session_scope() as s:
        if s.execute(select(Project).where(Project.id == pid)).scalar_one_or_none() is None:
            return None
        s.add(Scenario(id=sid, project_id=pid, name=name, payload=json.dumps(inputs), created_at=_now()))
        emit_event(s, "scenario.created", {"project_id": pid, "scenario": name}, actor, "add_scenario", pid)
    return sid


def list_scenarios(pid: str) -> list[dict[str, Any]]:
    with session_scope() as s:
        rows = s.execute(select(Scenario).where(Scenario.project_id == pid)
                         .order_by(Scenario.created_at)).scalars().all()
        return [{"id": r.id, "name": r.name, "payload": r.payload, "created_at": r.created_at,
                 "project_id": r.project_id} for r in rows]


def create_scenario_with_project(project_id: str | None, project_name: str, project_payload: dict[str, Any],
                                 scenario_name: str, scenario_payload: dict[str, Any], actor: str,
                                 events: list[tuple[str, dict[str, Any], str, str]], scenario_id: str | None = None) -> tuple[str, str]:
    """Atomically create (project?) + scenario + events. Used by savings save."""
    sid = scenario_id or str(uuid.uuid4())
    now = _now()
    with session_scope() as s:
        pid = project_id
        if pid:
            if s.execute(select(Project).where(Project.id == pid)).scalar_one_or_none() is None:
                raise LookupError("Project not found")
        else:
            pid = str(uuid.uuid4())
            s.add(Project(id=pid, name=project_name, payload=json.dumps(project_payload),
                          created_at=now, updated_at=now, status="draft", approved_by=None))
        s.add(Scenario(id=sid, project_id=pid, name=scenario_name,
                       payload=json.dumps(scenario_payload), created_at=now))
        for ev_type, ev_payload, action, entity in events:
            emit_event(s, ev_type, ev_payload, actor, action, entity)
    return pid, sid


def create_standalone_scenario(project_id_str: str, name: str, payload: dict[str, Any], actor: str,
                               event_type: str, event_payload: dict[str, Any], action: str, entity: str) -> str:
    """Scenario under a synthetic project_id (levelized saves use 'levelized').

    Ensures the synthetic parent project exists so the FK
    scenarios.project_id -> projects.id holds under FK enforcement.
    """
    sid = str(uuid.uuid4())
    now = _now()
    with session_scope() as s:
        if s.execute(select(Project).where(Project.id == project_id_str)).scalar_one_or_none() is None:
            s.add(Project(id=project_id_str, name="Standalone levelized metrics",
                          payload=json.dumps({"name": "Standalone levelized metrics", "inputs": {}}),
                          created_at=now, updated_at=now, status="draft", approved_by=None))
        s.add(Scenario(id=sid, project_id=project_id_str, name=name,
                       payload=json.dumps(payload), created_at=now))
        emit_event(s, event_type, event_payload, actor, action, entity)
    return sid


def get_scenario(scenario_id: str) -> dict[str, Any] | None:
    with session_scope() as s:
        r = s.execute(select(Scenario).where(Scenario.id == scenario_id)).scalar_one_or_none()
        if r is None:
            return None
        return {"id": r.id, "name": r.name, "project_id": r.project_id,
                "payload": json.loads(r.payload), "created_at": r.created_at}


# --------------------------------------------------------------------- audit
def list_audit(limit: int = 100) -> list[dict[str, Any]]:
    with session_scope() as s:
        rows = s.execute(select(AuditRow).order_by(AuditRow.created_at.desc()).limit(limit)).scalars().all()
        return [{"id": r.id, "actor": r.actor, "action": r.action, "entity": r.entity,
                 "before": r.before, "after": r.after, "created_at": r.created_at} for r in rows]


def list_outbox(limit: int = 100) -> list[dict[str, Any]]:
    with session_scope() as s:
        rows = s.execute(select(OutboxEvent).order_by(OutboxEvent.created_at.desc()).limit(limit)).scalars().all()
        return [{"id": r.id, "event_type": r.event_type, "payload": r.payload, "created_at": r.created_at,
                 "published": r.published, "status": r.status, "attempts": r.attempts,
                 "published_at": r.published_at} for r in rows]


def outbox_stats() -> dict[str, Any]:
    with session_scope() as s:
        pending = s.execute(select(OutboxEvent).where(OutboxEvent.status == "pending")
                            .order_by(OutboxEvent.created_at.asc()).limit(1)).scalars().first()
        unpublished = _count_pending(s)
        dead = len(s.execute(select(OutboxEvent).where(OutboxEvent.status == "dead")).scalars().all())
        lag = None
        if pending is not None:
            try:
                created = datetime.fromisoformat(pending.created_at)
                lag = max(0.0, (datetime.now(timezone.utc) - created).total_seconds())
            except Exception:
                lag = None
        return {"unpublished": unpublished, "dead_letter": dead, "oldest_pending_lag_seconds": lag}


def _count_pending(s: Session) -> int:
    from sqlalchemy import func
    return int(s.execute(select(func.count()).select_from(OutboxEvent)
                         .where(OutboxEvent.status == "pending")).scalar_one() or 0)
