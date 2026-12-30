"""SQLAlchemy 2.x models (Phase B, D18). PostgreSQL primary, SQLite fallback.

Tables mirror the historical SQLite schema (payloads stored as JSON text to
preserve exact legacy payload shapes) plus Phase-B additions: ``users`` for
JWT auth/RBAC, outbox delivery columns (status/attempts/published_at/
next_retry_at/last_error/idempotency_key) and ``processed_events`` for
idempotent subscriber delivery. Indexes on project_id/scenario lookups,
event status and timestamps; FK scenarios.project_id -> projects.id.
"""
from __future__ import annotations

from sqlalchemy import Column, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True)
    username = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)  # analyst | reviewer | manager | admin
    created_at = Column(String, nullable=False)


class Project(Base):
    __tablename__ = "projects"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    payload = Column(Text, nullable=False)
    created_at = Column(String, nullable=False, index=True)
    updated_at = Column(String, nullable=False)
    status = Column(String, nullable=False, default="draft", index=True)
    approved_by = Column(String, nullable=True)
    scenarios = relationship("Scenario", back_populates="project", cascade="all, delete-orphan",
                             passive_deletes=True)


class Scenario(Base):
    __tablename__ = "scenarios"
    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    payload = Column(Text, nullable=False)
    created_at = Column(String, nullable=False, index=True)
    project = relationship("Project", back_populates="scenarios")


class OutboxEvent(Base):
    __tablename__ = "outbox"
    id = Column(String, primary_key=True)
    event_type = Column(String, nullable=False, index=True)
    payload = Column(Text, nullable=False)
    created_at = Column(String, nullable=False, index=True)
    published = Column(Integer, nullable=False, default=0)  # legacy flag, kept in sync
    status = Column(String, nullable=False, default="pending", index=True)  # pending|published|dead
    attempts = Column(Integer, nullable=False, default=0)
    published_at = Column(String, nullable=True)
    last_error = Column(Text, nullable=True)
    next_retry_at = Column(String, nullable=True)
    idempotency_key = Column(String, nullable=True, unique=True, index=True)
    __table_args__ = (Index("ix_outbox_status_created", "status", "created_at"),)


class ProcessedEvent(Base):
    __tablename__ = "processed_events"
    event_id = Column(String, ForeignKey("outbox.id", ondelete="CASCADE"), primary_key=True)
    subscriber = Column(String, primary_key=True)
    processed_at = Column(String, nullable=False)


class AuditRow(Base):
    __tablename__ = "audit"
    id = Column(String, primary_key=True)
    actor = Column(String, nullable=False, index=True)
    action = Column(String, nullable=False)
    entity = Column(String, nullable=False, index=True)
    before = Column(Text, nullable=True)
    after = Column(Text, nullable=True)
    created_at = Column(String, nullable=False, index=True)
