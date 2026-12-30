"""EEFA command-line interface (Phase B, D22).

    eefa db upgrade       alembic upgrade head (schema migrations)
    eefa db seed          create schema (if absent) + seed RBAC users
    eefa user create ...  create a login user with a role
    eefa outbox stats     pending / dead-letter / oldest-pending-lag metrics
    eefa outbox dispatch  run one dispatcher cycle now
    eefa version          print the single version truth (pyproject.toml)
"""
from __future__ import annotations

import os
from pathlib import Path

import typer

from . import repositories
from .core.config import get_settings
from .core.db import init_db
from .outbox import dispatch_once, subscriber_counters

app = typer.Typer(help="EEFA backend administration", no_args_is_help=True)
db_app = typer.Typer(help="Database schema management")
outbox_app = typer.Typer(help="Transactional outbox operations")
user_app = typer.Typer(help="User management")
app.add_typer(db_app, name="db")
app.add_typer(outbox_app, name="outbox")
app.add_typer(user_app, name="user")

BACKEND_DIR = Path(__file__).resolve().parent.parent


@db_app.command("upgrade")
def db_upgrade() -> None:
    """Run Alembic migrations to head (PostgreSQL primary, SQLite fallback)."""
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(cfg, "head")
    init_db(seed=True)  # idempotent: create_all no-op if migrated; seeds users
    typer.echo(f"Migrations applied. Database: {get_settings().database_display}")


@db_app.command("seed")
def db_seed() -> None:
    """Create schema if absent and seed RBAC users (dev/startup path)."""
    init_db(seed=True)
    typer.echo(f"Seeded. Database: {get_settings().database_display}")


@db_app.command("url")
def db_url() -> None:
    """Print the configured database URL with credentials redacted."""
    typer.echo(get_settings().database_display)


@user_app.command("create")
def user_create(username: str, role: str,
                password: str = typer.Option("", help="Password; prompts if empty (or set EEFA_CLI_USER_PASSWORD).")) -> None:
    """Create a user with role analyst|reviewer|manager|admin."""
    if role not in ("analyst", "reviewer", "manager", "admin"):
        raise typer.BadParameter("role must be one of analyst, reviewer, manager, admin")
    pw = password or os.environ.get("EEFA_CLI_USER_PASSWORD") or typer.prompt("Password", hide_input=True)
    user = repositories.create_user(username, role, pw)
    typer.echo(f"Created user {user['username']} ({user['role']})")


@outbox_app.command("stats")
def outbox_stats() -> None:
    """Show outbox pending/dead-letter counts and oldest pending lag."""
    stats = repositories.outbox_stats()
    typer.echo(f"pending={stats['unpublished']} dead_letter={stats['dead_letter']} "
               f"oldest_pending_lag_seconds={stats['oldest_pending_lag_seconds']}")
    typer.echo(f"subscriber deliveries: {subscriber_counters()}")


@outbox_app.command("dispatch")
def outbox_dispatch() -> None:
    """Run one dispatch cycle (deliver pending events to subscribers)."""
    result = dispatch_once(limit=100)
    typer.echo(f"delivered={result['delivered']} retried={result['retried']} "
               f"dead_lettered={result['dead_lettered']} pending_seen={result['pending_seen']}")


@app.command("version")
def version() -> None:
    """Print the EEFA version (single truth: backend/pyproject.toml)."""
    typer.echo(get_settings().version)


if __name__ == "__main__":
    app()
