\---

name: eefa-backend

description: Scaffolds and enforces the FastAPI modular-monolith backend for EEFA: modupy boundary enforcement, PostgreSQL + Alembic, Outbox events, Audit Trail, Pydantic v2 validation, and Typer CLI.

\---



\# EEFA Backend Scaffold



\## Purpose

Create a production-grade backend skeleton that all calculation modules plug into.



\## Stack (non-negotiable)

\- Python 3.11+

\- FastAPI (layered: routes → services → repositories)

\- `modupy` or equivalent enforced-boundary pattern

\- PostgreSQL + SQLAlchemy + Alembic

\- Pydantic v2

\- Outbox table for cross-module events

\- Audit Trail table

\- Typer CLI

\- Prefect (scheduled workflows)



\## Steps



\### Step 1 — Directory skeleton

Create under `backend/`:

```



app/

core/        # config, security, db, events, audit

modules/     # one package per module (see other skills)

main.py

migrations/

tests/

pyproject.toml

requirements.lock



```



\### Step 2 — Core infrastructure

\- `core/config.py` — settings via Pydantic Settings, `.env` support

\- `core/db.py` — SQLAlchemy session factory, connection pooling

\- `core/events.py` — Outbox pattern (write event + business change in one transaction)

\- `core/audit.py` — audit middleware recording (who, when, what, before/after)

\- `core/security.py` — JWT/session auth hooks (delegate to Clerk/Auth.js on frontend)



\### Step 3 — Module contract

Define a base class / protocol that every calculation module implements:

\- `get\_manifest()` — name, version, standards applied

\- `validate\_input(payload)` — Pydantic schema

\- `calculate(payload) -> result`

\- `describe()` — returns formula documentation for Help Center

This contract enables the `eefa-help` skill to auto-generate help content.



\### Step 4 — Alembic setup

\- Initial migration with `users`, `projects`, `scenarios`, `audit\_log`, `outbox`

\- Per-module migrations live inside each module package



\### Step 5 — CLI

`typer` command group `eefa` with subcommands:

`eefa run-lcoe`, `eefa run-carbon`, `eefa run-finance`, `eefa batch <path>`



\### Step 6 — OpenAPI

Confirm `/docs` and `/openapi.json` are accessible and every module exposes its

routes under `/api/v1/<module>/`.



\## Acceptance criteria

\- `uvicorn app.main:app` starts cleanly

\- Alembic migrations apply on a fresh PostgreSQL database

\- Outbox test: an event written in one module is delivered to a subscriber in another

\- Audit middleware logs a sample change

\- `modulith verify` (or equivalent) passes with no boundary violations

\- All endpoints return Pydantic-validated errors with clear English messages



\## Output artifacts

\- Full `backend/` scaffold

\- `docs/ARCHITECTURE.md` updated with backend diagrams

```



