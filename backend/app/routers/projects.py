"""Project/scenario/governance routes (Phase-B enforcement split, D21).
Authorization is JWT-claims only (routers/deps); no role/actor headers.
"""
from __future__ import annotations

from typing import Any

import json

from fastapi import APIRouter, HTTPException

from .. import engine as eng
from .. import repositories
from .deps import actor_name, require_role
from .schemas import ProjectIn

router = APIRouter()


@router.post("/api/projects", status_code=201)
@router.post("/api/v1/projects", status_code=201)
def create_project(body: ProjectIn) -> dict[str, Any]:
    require_role(["analyst", "manager"])
    actor = actor_name()
    result = eng.build_cashflow(body.inputs) if body.inputs.get("technology") else None
    pid = repositories.create_project(body.name, body.inputs, actor)
    return {"id": pid, "name": body.name, "inputs": body.inputs, "indicators": result["indicators"] if result else None}


@router.get("/api/projects")
@router.get("/api/v1/projects")
def list_projects() -> dict[str, Any]:
    out = []
    for r in repositories.list_projects():
        p = json.loads(r["payload"]); ind = None
        try: ind = eng.build_cashflow(p["inputs"])["indicators"] if p["inputs"].get("technology") else None
        except Exception: ind = None
        out.append({"id": r["id"], "name": r["name"], "status": r["status"], "approved_by": r["approved_by"], "indicators": ind})
    return {"projects": out}


@router.post("/api/projects/{pid}/scenarios", status_code=201)
@router.post("/api/v1/projects/{pid}/scenarios", status_code=201)
def add_scenario(pid: str, body: ProjectIn) -> dict[str, Any]:
    require_role(["analyst", "manager"])
    sid = repositories.add_scenario(pid, body.name, body.inputs, actor_name())
    if sid is None: raise HTTPException(404, "Project not found")
    ind = eng.build_cashflow(body.inputs)["indicators"] if body.inputs.get("technology") else None
    return {"id": sid, "project_id": pid, "name": body.name, "indicators": ind}


@router.get("/api/projects/{pid}/compare")
@router.get("/api/v1/projects/{pid}/compare")
def compare(pid: str) -> dict[str, Any]:
    rows = repositories.list_scenarios(pid)
    if not rows: raise HTTPException(404, "Project or scenarios not found")
    out = []
    for r in rows:
        inp = json.loads(r["payload"])
        ind = eng.build_cashflow(inp)["indicators"] if inp.get("technology") else None
        out.append({"scenario": r["name"], "indicators": ind})
    return {"project_id": pid, "scenarios": out}


@router.post("/api/projects/{pid}/approve")
@router.post("/api/v1/projects/{pid}/approve")
def approve(pid: str) -> dict[str, Any]:
    require_role(["manager"])
    actor = actor_name()
    if not repositories.approve_project(pid, actor): raise HTTPException(404, "Project not found")
    return {"id": pid, "status": "approved", "approved_by": actor}


@router.get("/api/audit")
@router.get("/api/v1/audit")
def audit(limit: int = 100) -> dict[str, Any]:
    rows = repositories.list_audit(limit)
    for r in rows:  # keep legacy key names (before_json/after_json) alongside parsed values
        r["before_json"] = r.pop("before"); r["after_json"] = r.pop("after")
    return {"audit": rows}


@router.get("/api/outbox")
@router.get("/api/v1/outbox")
def outbox(limit: int = 100) -> dict[str, Any]:
    return {"outbox": repositories.list_outbox(limit)}
