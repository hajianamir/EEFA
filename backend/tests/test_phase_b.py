"""Phase-B backend hardening tests (remediation D16-D22).

Covers: JWT auth required on /api/* (D19), role headers carrying no authority,
login failures, /api/v1 health envelope + readiness, unified error envelope
with request IDs, outbox dispatcher (idempotent delivery, retry, dead-letter),
secret redaction in audit/outbox payloads, Alembic migration smoke, and the
CLI version truth.
"""
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
os.environ.setdefault("EEFA_DB", tempfile.mktemp(suffix="_phaseb.db"))

import pytest
from fastapi.testclient import TestClient

from app.main import app


def _login(client, username, password):
    r = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def client():
    cl = TestClient(app)
    cl.headers.update(_login(cl, "analyst", "analyst123"))
    return cl


P = {"technology": "solar_pv", "capacity_kw": 5000, "electricity_price_usd_mwh": 70, "discount_rate": 0.07}


# --------------------------------------------------------------------- auth
def test_unauthenticated_requests_rejected():
    anon = TestClient(app)
    assert anon.post("/api/lcoe", json={"payload": {"technology": "solar_pv"}}).status_code == 401
    assert anon.get("/api/projects").status_code == 401
    assert anon.get("/api/v1/projects").status_code == 401


def test_login_wrong_password_and_unknown_user():
    anon = TestClient(app)
    assert anon.post("/api/v1/auth/login", json={"username": "analyst", "password": "wrong"}).status_code == 401
    assert anon.post("/api/v1/auth/login", json={"username": "ghost", "password": "x"}).status_code == 401


def test_role_header_spoofing_ignored(client):
    """Analyst JWT + X-User-Role: admin header must NOT authorize approval (D19)."""
    pid = client.post("/api/projects", json={"name": "Spoof", "inputs": P}).json()["id"]
    r = client.post(f"/api/projects/{pid}/approve", headers={"x-user-role": "admin"})
    assert r.status_code == 403


def test_me_endpoint(client):
    me = client.get("/api/v1/me").json()
    assert me["username"] == "analyst" and me["role"] == "analyst"


def test_manager_token_can_approve(client):
    pid = client.post("/api/projects", json={"name": "MgrOK", "inputs": P}).json()["id"]
    mgr = TestClient(app)
    mgr.headers.update(_login(mgr, "manager", "manager123"))
    r = mgr.post(f"/api/projects/{pid}/approve")
    assert r.status_code == 200 and r.json()["status"] == "approved"
    assert r.json()["approved_by"] == "manager"  # actor from JWT, not header


# --------------------------------------------------------------- health / v1
def test_health_v1_shape_and_no_secrets(client):
    h = client.get("/api/v1/health").json()
    assert h["status"] == "ok" and h["version"]
    assert "outbox" in h and h["outbox"]["unpublished"] >= 0
    text = json.dumps(h)
    assert "password" not in text and "secret" not in text.lower().replace("secret-", "")


def test_ready_endpoint(client):
    r = client.get("/api/v1/ready")
    assert r.status_code == 200 and r.json()["ready"] is True


def test_v1_project_aliases(client):
    r = client.post("/api/v1/projects", json={"name": "V1", "inputs": P})
    assert r.status_code == 201
    lst = client.get("/api/v1/projects").json()["projects"]
    assert any(p["name"] == "V1" for p in lst)


# --------------------------------------------------------- error envelope
def test_error_envelope_shape(client):
    r = client.get("/api/v1/levelized/does-not-exist")
    assert r.status_code == 404
    body = r.json()
    assert "error" in body and "detail" in body
    assert body["detail"] == body["error"]["message"]
    assert body["error"]["code"] == "not_found"
    assert body["error"]["request_id"]
    assert r.headers.get("x-request-id") == body["error"]["request_id"]


def test_request_id_echoed(client):
    r = client.get("/api/v1/levelized/does-not-exist", headers={"X-Request-ID": "req-42"})
    assert r.headers.get("x-request-id") == "req-42"
    assert r.json()["error"]["request_id"] == "req-42"


def test_validation_envelope_422(client):
    r = client.post("/api/lcoe", json={"payload": "not-a-dict"})
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "validation_error"
    assert err["field_errors"], "field_errors must be populated for 422s"


# ------------------------------------------------------------------- outbox
def test_outbox_dispatcher_publishes_idempotently(client):
    from app import outbox as obx
    from app.core.db import session_scope
    from app.core.models import ProcessedEvent

    client.post("/api/projects", json={"name": "DispatchMe", "inputs": P})
    result = obx.dispatch_once(limit=100)
    assert result["delivered"] >= 1
    stats = client.get("/api/v1/health").json()["outbox"]
    assert stats["dead_letter"] == 0
    with session_scope() as s:
        seen = s.execute(
            ProcessedEvent.__table__.select()
        ).fetchall()
        assert len(seen) >= 1
        count_after_first = len(seen)
    # second dispatch: nothing new delivered, no duplicate processing rows
    result2 = obx.dispatch_once(limit=100)
    assert result2["delivered"] == 0
    with session_scope() as s:
        assert len(s.execute(ProcessedEvent.__table__.select()).fetchall()) == count_after_first


def test_outbox_dead_letter_after_max_attempts(client):
    from sqlalchemy import select

    from app import outbox as obx
    from app import repositories
    from app.core.config import get_settings
    from app.core.db import session_scope
    from app.core.models import OutboxEvent

    def boom(_payload):
        raise RuntimeError("subscriber exploded")

    obx.register_subscriber("test.boom", "test_boom", boom)
    eid = repositories.emit("test.boom", {"probe": True}, "analyst", "test_boom_probe", "probe")
    max_attempts = get_settings().outbox_max_attempts
    for _ in range(max_attempts + 1):
        with session_scope() as s:
            ev = s.execute(select(OutboxEvent).where(OutboxEvent.id == eid)).scalar_one()
            if ev.status == "dead":
                break
            ev.next_retry_at = None  # make due immediately (skip backoff in test)
        obx.dispatch_once(limit=100)
    with session_scope() as s:
        ev = s.execute(select(OutboxEvent).where(OutboxEvent.id == eid)).scalar_one()
        assert ev.status == "dead"
        assert ev.attempts >= max_attempts
        assert "subscriber exploded" in (ev.last_error or "")
    stats = repositories.outbox_stats()
    assert stats["dead_letter"] >= 1


def test_secret_keys_redacted_in_audit_and_outbox(client):
    from app import repositories

    repositories.emit("test.secret", {"password": "hunter2", "nested": {"api_key": "AKIA", "ok": 1}},
                      "analyst", "redaction_probe", "probe")
    out = client.get("/api/outbox?limit=50").json()["outbox"]
    ev = next(e for e in out if e["event_type"] == "test.secret")
    assert "hunter2" not in ev["payload"] and "AKIA" not in ev["payload"]
    assert "***" in ev["payload"]


# ------------------------------------------------------------------ alembic
def test_alembic_upgrade_head_creates_schema():
    db_path = tempfile.mktemp(suffix=".db")
    env = dict(os.environ)
    env["EEFA_DB"] = db_path
    env["EEFA_OUTBOX_WORKER"] = "0"
    backend_dir = os.path.join(os.path.dirname(__file__), "..")
    r = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                       cwd=backend_dir, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    import sqlite3
    con = sqlite3.connect(db_path)
    tables = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"projects", "scenarios", "users", "outbox", "processed_events", "audit"} <= tables
    fks = [(row[2], row[3]) for row in con.execute("PRAGMA foreign_key_list(scenarios)")]
    assert ("projects", "project_id") in fks


# ---------------------------------------------------------------------- cli
def test_cli_version_matches_pyproject():
    from app.core.config import read_version

    backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    r = subprocess.run([sys.executable, "-m", "app.cli", "version"],
                       cwd=backend_dir, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-1000:]
    assert r.stdout.strip() == read_version()
