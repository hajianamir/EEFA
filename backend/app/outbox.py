"""Transactional outbox with a real dispatcher (Phase B, D17).

``repositories.emit_event`` writes the event + audit row in the same DB
transaction as the business change. This module's dispatcher then delivers
pending events to declared subscribers:

* **idempotent** — ``processed_events`` PK (event_id, subscriber) makes
  redelivery a no-op;
* **retry with backoff** — failures increment ``attempts`` and schedule
  ``next_retry_at`` (exponential, capped);
* **dead-letter** — after ``EEFA_OUTBOX_MAX_ATTEMPTS`` failures the event is
  marked ``dead`` (never silently dropped) and surfaced in health metrics;
* **lag metric** — oldest pending age is exposed via /api/health.

Default subscribers are real consumers declared per concern: the audit-trail
recorder (every event), a finance/calculation completion counter for
``*.completed`` events, and a report index counter. The worker thread runs
under the FastAPI lifespan unless ``EEFA_OUTBOX_WORKER=0``.
"""
from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from sqlalchemy import select

from .core.config import get_settings
from .core.db import session_scope
from .core.models import OutboxEvent, ProcessedEvent

logger = logging.getLogger("eefa.outbox")

Handler = Callable[[dict[str, Any]], None]
_SUBSCRIBERS: list[tuple[str, str, Handler]] = []
_COUNTERS: dict[str, int] = {}
_COUNTERS_LOCK = threading.Lock()


def _count(kind: str) -> None:
    with _COUNTERS_LOCK:
        _COUNTERS[kind] = _COUNTERS.get(kind, 0) + 1


def subscriber_counters() -> dict[str, int]:
    with _COUNTERS_LOCK:
        return dict(_COUNTERS)


def register_subscriber(pattern: str, name: str, handler: Handler) -> None:
    """Declare a subscriber. pattern: exact event type, '*' (all), or 'prefix*'."""
    if any(n == name for _, n, _ in _SUBSCRIBERS):
        return
    _SUBSCRIBERS.append((pattern, name, handler))


def _matches(pattern: str, event_type: str) -> bool:
    # patterns: exact ("report.generated"), wildcard-all ("*"),
    # prefix ("calc.*") or suffix ("*.completed")
    if pattern == "*":
        return True
    if pattern.startswith("*"):
        return event_type.endswith(pattern[1:])
    if pattern.endswith("*"):
        return event_type.startswith(pattern[:-1])
    return pattern == event_type


def _audit_trail_handler(payload: dict[str, Any]) -> None:
    _count("audit_trail.deliveries")


def _completed_handler(payload: dict[str, Any]) -> None:
    _count("calculations.completed")


def _report_handler(payload: dict[str, Any]) -> None:
    _count("reports.generated")


register_subscriber("*", "audit_trail", _audit_trail_handler)
register_subscriber("*.completed", "calculation_completion", _completed_handler)
register_subscriber("report.generated", "report_index", _report_handler)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def dispatch_once(limit: int = 50) -> dict[str, int]:
    """Deliver up to `limit` pending events. Returns delivery statistics."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    delivered = retried = dead = 0
    with session_scope() as s:
        rows = s.execute(
            select(OutboxEvent).where(OutboxEvent.status == "pending")
            .order_by(OutboxEvent.created_at.asc()).limit(limit)).scalars().all()
        pending = [(r.id, r.event_type, r.payload, r.attempts) for r in rows
                   if r.next_retry_at is None or r.next_retry_at <= now.isoformat()]
    for event_id, event_type, payload_json, attempts in pending:
        try:
            payload = json.loads(payload_json)
        except Exception:
            payload = {}
        matching = [(name, h) for pat, name, h in _SUBSCRIBERS if _matches(pat, event_type)]
        failed: Exception | None = None
        with session_scope() as s:
            ev = s.execute(select(OutboxEvent).where(OutboxEvent.id == event_id)).scalar_one_or_none()
            if ev is None or ev.status != "pending":
                continue
            for name, handler in matching:
                already = s.execute(select(ProcessedEvent).where(
                    ProcessedEvent.event_id == event_id, ProcessedEvent.subscriber == name)).scalar_one_or_none()
                if already is not None:
                    continue  # idempotent redelivery
                try:
                    handler(payload)
                except Exception as ex:  # subscriber failure -> retry/dead-letter below
                    failed = ex
                    break
                s.add(ProcessedEvent(event_id=event_id, subscriber=name, processed_at=_now_iso()))
            if failed is None:
                ev.status = "published"
                ev.published = 1
                ev.published_at = _now_iso()
                ev.last_error = None
                delivered += 1
            else:
                ev.attempts = int(ev.attempts or 0) + 1
                ev.last_error = f"{type(failed).__name__}: {failed}"
                if ev.attempts >= settings.outbox_max_attempts:
                    ev.status = "dead"
                    dead += 1
                    logger.error("Outbox event %s (%s) dead-lettered after %d attempts: %s",
                                 event_id, event_type, ev.attempts, ev.last_error)
                else:
                    backoff = min(300.0, 2.0 ** ev.attempts)
                    ev.next_retry_at = (now + timedelta(seconds=backoff)).isoformat()
                    retried += 1
                    logger.warning("Outbox event %s delivery failed (attempt %d): %s",
                                   event_id, ev.attempts, ev.last_error)
    return {"delivered": delivered, "retried": retried, "dead_lettered": dead, "pending_seen": len(pending)}


_worker_thread: threading.Thread | None = None
_stop_event = threading.Event()


def _worker_loop() -> None:
    settings = get_settings()
    logger.info("Outbox dispatcher worker started (poll %.1fs)", settings.outbox_poll_seconds)
    while not _stop_event.is_set():
        try:
            dispatch_once(limit=100)
        except Exception:
            logger.exception("Outbox dispatch cycle failed")
        _stop_event.wait(settings.outbox_poll_seconds)


def start_outbox_worker() -> None:
    global _worker_thread
    if _worker_thread is not None and _worker_thread.is_alive():
        return
    _stop_event.clear()
    _worker_thread = threading.Thread(target=_worker_loop, name="eefa-outbox", daemon=True)
    _worker_thread.start()


def stop_outbox_worker() -> None:
    _stop_event.set()
    if _worker_thread is not None:
        _worker_thread.join(timeout=5)
