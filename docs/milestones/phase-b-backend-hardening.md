# Phase B milestone — backend hardening (remediation D16–D22)

Date: 2026-12-30 · Version: 1.4.0 · Suite: **129 passed** (113 legacy/Phase-A + 16 Phase-B),
ruff F/E9 clean, import-linter 4/4 contracts KEPT, coverage 84% (incl. main.py;
pyproject gate 70% omits main/cli/db), live smoke green.

## What changed

| Defect | Fix | Evidence |
|---|---|---|
| D16 modular packages | `app/core/` (config, models, db, security, logging, errors), `app/repositories.py`, `app/outbox.py`, `app/cli.py`; import-linter contracts enforce layering (core = foundation, modules must not import web/repository layers) | `lint-imports` 4 KEPT; `backend/.importlinter` |
| D17 outbox worker | Real dispatcher thread (lifespan): idempotent delivery via `processed_events`, exponential-backoff retries, dead-letter after `EEFA_OUTBOX_MAX_ATTEMPTS` (default 5, surfaced in health), registered subscribers (`*` audit trail, `*.completed`, `report.generated`) | `test_outbox_dispatcher_publishes_idempotently`, `test_outbox_dead_letter_after_max_attempts`; live: unpublished drained to 0 |
| D18 SQLAlchemy/Alembic | SQLAlchemy 2.x models + repositories replace raw sqlite3; Alembic env + initial migration (FK CASCADE, indexes); PostgreSQL primary (`postgresql+psycopg://`), SQLite fallback (WAL, busy_timeout, FK ON); `postgres://` normalization; redacted DB URL in health | `test_alembic_upgrade_head_creates_schema`; migration verified on fresh DB |
| D19 JWT/RBAC | PBKDF2 password hashing; HS256 JWT login (`POST /api/v1/auth/login`); `AuthMiddleware` requires Bearer token on all `/api/*` (whitelist: health/ready/docs/login/root; SSE accepts `?access_token=`); role authorization reads ONLY verified token claims — `X-User-Role` headers carry no authority; seeded analyst/reviewer/manager/admin (env passwords, loud dev-default warning); actor in audit = token username | `test_unauthenticated_requests_rejected`, `test_login_wrong_password_and_unknown_user`, `test_role_header_spoofing_ignored`, `test_manager_token_can_approve` |
| D20 error envelope | Unified `{"error":{code,message,field_errors,request_id},"detail":<mirror>}` for HTTP/validation/ValueError/unhandled errors; legacy dict details preserved | `test_error_envelope_shape`, `test_request_id_echoed`, `test_validation_envelope_422` |
| D21 logging | One-JSON-object-per-line stdout logs (time/level/logger/message/request_id/exception); `X-Request-ID` minted/echoed by ASGI middleware | live logs; `test_request_id_echoed` |
| D22 single version truth | Version read from `backend/pyproject.toml` (now 1.4.0); FastAPI app, `/api/v1/health`, CLI `eefa version`, frontend `package.json` mirror all agree; CLI (`typer`): `db upgrade/seed/url`, `user create`, `outbox stats/dispatch`, `version` | `test_cli_version_matches_pyproject`, `test_health_v1_shape_and_no_secrets` |

Plus: `/api/v1` aliases for health/ready/auth/projects/audit/outbox (legacy
`/api/*` routes unchanged); secret-key redaction (`password/token/secret/
api_key/authorization/credential` → `***`) in audit + outbox payloads
(`test_secret_keys_redacted_in_audit_and_outbox`); project/scenario/event
writes are single transactions; `backend/.env.example` documents every
`EEFA_*` variable.

## Defects found & fixed during Phase B

1. `core/db.session_scope` used `_SessionFactory` before its `global`
   declaration (latent SyntaxError — file had never been imported).
2. Legacy `test_api`/`test_levelized` used header auth → migrated to real
   JWT logins (default analyst client; manager/reviewer tokens in the
   role-flow test). The old "analyst gets 403 on approve" assertion now
   passes for the stronger reason: the header is ignored entirely.
3. Standalone levelized scenarios used synthetic `project_id='levelized'`
   which now violates the enforced FK → repository ensures the synthetic
   parent project row exists.
4. Ruff `--fix` corrupted two spots in `main.py` (facade import removal);
   reverted all ruff-touched tracked files, re-applied edits, and adopted
   per-file F401 ignores for re-export facades instead. Suite re-verified
   green after recovery (129 passed).

## Upgrade note

Existing local `eefa.db` files use the legacy schema. Development installs
start a fresh seeded DB (legacy file preserved as
`eefa-legacy-pre-phaseb.db` in the sandbox); production upgrades run
`eefa db upgrade` (Alembic) — a legacy-DB data-migration revision is owned
by the Phase E clean-machine verification (`start.bat`).

## Known, intentional

- The pre-Phase-C frontend calls the API without tokens and will receive
  401s until the Phase C rebuild wires the login flow. Backend contract is
  final; frontend follows.
- Dev fallback JWT secret + seeded passwords are local-only defaults with
  loud startup warnings; `.env.example` documents production settings.
