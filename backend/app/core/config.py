"""Core configuration (Phase B, D18/D20/D22).

Single source of truth for settings (Pydantic Settings, ``EEFA_`` env prefix,
``.env`` support) and for the application version (read from
``backend/pyproject.toml`` — the same version stamped into the frontend
``package.json`` by release tooling and asserted equal in tests).
"""
from __future__ import annotations

import os
import tomllib
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]


def read_version() -> str:
    """Version from backend/pyproject.toml (single source of truth, D22)."""
    try:
        with open(_BACKEND_DIR / "pyproject.toml", "rb") as fh:
            return str(tomllib.load(fh)["project"]["version"])
    except Exception:
        try:
            from importlib.metadata import version as _pkg_version
            return _pkg_version("eefa-backend")
        except Exception:
            return "0.0.0"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="EEFA_", env_file=".env", extra="ignore")

    # Database: EEFA_DB may be a filesystem path (legacy) or a full URL
    # (sqlite:///... or postgresql+psycopg://...). PostgreSQL is the primary
    # target; SQLite is the documented local fallback (WAL + busy_timeout).
    db: str = ""
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    jwt_secret: str = ""
    jwt_expire_minutes: int = 480
    jwt_algorithm: str = "HS256"
    outbox_worker: bool = True
    outbox_poll_seconds: float = 1.0
    outbox_max_attempts: int = 5
    log_level: str = "INFO"

    @property
    def version(self) -> str:
        return read_version()

    @property
    def database_url(self) -> str:
        raw = (self.db or os.environ.get("EEFA_DB") or "").strip()
        if not raw:
            raw = str(_BACKEND_DIR / "eefa.db")
        if raw.startswith("postgres://"):
            return "postgresql+psycopg://" + raw[len("postgres://"):]
        if "://" in raw:
            return raw
        return "sqlite:///" + raw

    @property
    def database_display(self) -> str:
        """Redacted URL for health responses (never leak credentials)."""
        url = self.database_url
        if "@" in url and "://" in url:
            scheme, rest = url.split("://", 1)
            return f"{scheme}://***@{rest.split('@', 1)[1]}"
        return url

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def effective_jwt_secret(self) -> str:
        if self.jwt_secret:
            return self.jwt_secret
        # Local-dev fallback only; logged loudly at startup. Set EEFA_JWT_SECRET
        # in any shared deployment (start.bat generates one per install if unset
        # via the .env template it writes).
        return "eefa-local-dev-secret-change-me-in-production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
