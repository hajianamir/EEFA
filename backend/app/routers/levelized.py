"""Levelized-cost routes, Addendum B (Phase-B enforcement split, D21).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .. import repositories
from ..modules.levelized import get_metric as _get_metric
from ..modules.levelized.base import LevelizedMetricBase
from ..modules.levelized import list_metrics as _list_metrics
from .deps import actor_name, emit
from .reports import REPORTS_DIR

router = APIRouter()


class LevelizedCalcIn(BaseModel):
    values: dict[str, Any] = {}


class LevelizedSaveIn(BaseModel):
    name: str = Field(..., min_length=1)
    metric_id: str = Field(..., min_length=1)
    values: dict[str, Any] = {}
    base_inputs: dict[str, Any] = {}
    product_price_usd_per_unit: float | None = None


class LCOExUpstreamIn(BaseModel):
    scenario_id: str | None = None
    upstream_metric_id: str | None = None
    upstream_value_usd_per_unit: float | None = None
    upstream_exergy_factor: float | None = None
    lcoex_in_usd_per_kwh_ex: float | None = None
    values: dict[str, Any] = {}


class LevelizedExportIn(BaseModel):
    metric_id: str = Field(..., min_length=1)
    values: dict[str, Any] = {}
    format: str = "xlsx"


def _metric_or_400(metric_id: str) -> LevelizedMetricBase:
    try: return _get_metric(metric_id)
    except KeyError as ex: raise HTTPException(404, str(ex))


def _run_metric(metric_id: str, values: dict[str, Any], emit_event: bool, scope: str = "calculate") -> dict[str, Any]:
    metric = _metric_or_400(metric_id)
    try:
        result = metric.run(values or {})
    except ValueError as ex:
        raise HTTPException(422, {"metric_id": metric_id, "error": str(ex)})
    if emit_event:
        base_payload = {"metric_id": metric_id, "value": result["value"], "unit": result["unit"],
                        "selector": result.get("selector"), "warnings": result["warnings"], "scope": scope}
        if metric_id == "lcow": emit("lcow.completed", base_payload, "levelized_calculate", metric_id)
        if metric_id == "lcoh_h2": emit("lcoh_h2.completed", base_payload, "levelized_calculate", metric_id)
        emit("levelized.completed", base_payload, "levelized_calculate", metric_id)
    return result


@router.get("/api/v1/levelized")
def v1_levelized_list() -> dict[str, Any]:
    out = []
    for m in _list_metrics():
        out.append({"metric_id": m["metric_id"], "display_name": m["display_name"], "icon": m["icon"],
                    "output_unit": m["output_unit"], "description": m["description"], "standards": m["standards"],
                    "selector_key": m["selector_key"], "field_count": len(m["fields"])})
    return {"metrics": out, "count": len(out)}


@router.get("/api/v1/levelized/{metric_id}/schema")
def v1_levelized_schema(metric_id: str) -> dict[str, Any]:
    return _metric_or_400(metric_id).describe()


@router.post("/api/v1/levelized/{metric_id}/preview")
def v1_levelized_preview(metric_id: str, body: LevelizedCalcIn) -> dict[str, Any]:
    """Live preview — side-effect free (no Outbox event)."""
    return _run_metric(metric_id, body.values, False)


@router.post("/api/v1/levelized/{metric_id}/calculate")
def v1_levelized_calculate(metric_id: str, body: LevelizedCalcIn) -> dict[str, Any]:
    """Professional calculation — publishes levelized.completed (+ lcow.completed / lcoh_h2.completed)."""
    return _run_metric(metric_id, body.values, True)


@router.post("/api/v1/levelized/lcoex/from-upstream")
def v1_lcoex_from_upstream(body: LCOExUpstreamIn) -> dict[str, Any]:
    """Chain LCOEx from an upstream metric/scenario (B2.6/B5).

    Resolution order: explicit lcoex_in > saved scenario (value/exergy_factor)
    > upstream_value / upstream_exergy_factor (electricity: factor 1 → LCOEx_in = LCOE).
    """
    vals = dict(body.values or {})
    lcoex_in = body.lcoex_in_usd_per_kwh_ex
    chained_from = "direct_input"
    if lcoex_in is None and body.scenario_id:
        row = repositories.get_scenario(body.scenario_id)
        if not row: raise HTTPException(404, "Upstream levelized scenario not found")
        payload = row["payload"]
        if payload.get("kind") != "levelized": raise HTTPException(404, "Scenario is not a levelized-cost scenario")
        stored = payload.get("result") or {}
        f_e = stored.get("exergy_factor")
        if stored.get("value") is None: raise HTTPException(422, "Stored scenario has no numeric value to chain from")
        lcoex_in = float(stored["value"]) / float(f_e) if f_e else float(stored["value"])
        chained_from = f"scenario:{body.scenario_id} ({stored.get('metric_id')}, value {stored.get('value')} {stored.get('unit')}, f_e={f_e})"
    if lcoex_in is None and body.upstream_value_usd_per_unit is not None:
        f_e = body.upstream_exergy_factor if body.upstream_exergy_factor else 1.0
        lcoex_in = float(body.upstream_value_usd_per_unit) / float(f_e)
        chained_from = f"upstream:{body.upstream_metric_id or 'value'} (f_e={f_e})"
    if lcoex_in is None:
        raise HTTPException(422, "Provide one of: lcoex_in_usd_per_kwh_ex, scenario_id, or upstream_value_usd_per_unit (+ upstream_exergy_factor).")
    vals["output_type"] = vals.get("output_type") or "heat"
    vals["lcoex_in_usd_per_kwh_ex"] = float(lcoex_in)
    vals["chained_from"] = chained_from
    result = _run_metric("lcoex", vals, True, scope="from_upstream")
    result["chained_from"] = chained_from
    return result


@router.post("/api/v1/levelized/save-as-scenario", status_code=201)
def v1_levelized_save(body: LevelizedSaveIn) -> dict[str, Any]:
    result = _run_metric(body.metric_id, body.values, True, scope="save_as_scenario")
    base_inputs = dict(body.base_inputs or {})
    # Finance integration: saved levelized result becomes a carrier_savings line
    # (annual margin = output x (product price - levelized cost)) when the base
    # project has a technology and a product price is supplied.
    fr = result.get("finance_ready") or {}
    if base_inputs.get("technology") and body.product_price_usd_per_unit is not None and fr.get("annual_output"):
        margin_unit = float(body.product_price_usd_per_unit) - float(result["value"])
        cs = dict(base_inputs.get("carrier_savings") or {})
        cs[f"levelized:{body.metric_id}"] = {"qty_saved": float(fr["annual_output"]),
                                             "unit_price": margin_unit, "escalation": 0.02,
                                             "annual_money_saved": float(fr["annual_output"]) * margin_unit}
        base_inputs["carrier_savings"] = cs
    payload = {"kind": "levelized", "metric_id": body.metric_id, "values": body.values,
               "result": result, "base_inputs": base_inputs,
               "product_price_usd_per_unit": body.product_price_usd_per_unit}
    sid = repositories.create_standalone_scenario(
        "levelized", body.name, payload, actor_name(),
        "scenario.created", {"scenario": body.name, "kind": "levelized", "metric_id": body.metric_id},
        "add_scenario", "levelized")
    return {"scenario_id": sid, "name": body.name, "metric_id": body.metric_id, "result": result,
            "finance_integration": "base_inputs.carrier_savings injected" if base_inputs.get("carrier_savings") else "stored result only (supply base_inputs.technology + product_price_usd_per_unit to inject into Finance cash flow)"}


@router.get("/api/v1/levelized/{scenario_id}")
def v1_levelized_get(scenario_id: str) -> dict[str, Any]:
    row = repositories.get_scenario(scenario_id)
    if not row: raise HTTPException(404, "Levelized scenario not found")
    payload = row["payload"]
    if payload.get("kind") != "levelized":
        raise HTTPException(404, "Scenario is not a levelized-cost scenario")
    result = _run_metric(payload["metric_id"], payload.get("values") or {}, False)
    return {"scenario_id": row["id"], "name": row["name"], "created_at": row["created_at"],
            "metric_id": payload["metric_id"], "values": payload.get("values") or {},
            "base_inputs": payload.get("base_inputs") or {}, "result": result}


@router.post("/api/v1/levelized/export")
def v1_levelized_export(body: LevelizedExportIn) -> FileResponse:
    """XLSX/PDF export of one levelized metric (trace + assumptions & citations)."""
    result = _run_metric(body.metric_id, body.values, True, scope="export")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    _metric_or_400(body.metric_id)  # validate metric_id before export
    if body.format == "xlsx":
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active or wb.create_sheet(); ws.title = "Levelized Result"
        ws.append(["EEFA Levelized Cost", result["display_name"], stamp])
        ws.append(["Value", result["value"], result["unit"]])
        ws.append(["Boundary", result["boundary"]])
        ws.append(["Selector", json.dumps(result.get("selector") or {})])
        ws.append([]); ws.append(["Alternative units", json.dumps(result.get("alternatives") or {})])
        ws.append(["Carbon ready", json.dumps(result.get("carbon_ready") or {})])
        ws.append(["Finance ready", json.dumps(result.get("finance_ready") or {})])
        ws.append(["Warnings", "; ".join(result["warnings"]) or "none"])
        ws2 = wb.create_sheet("Trace"); ws2.append(["intermediate", "value"])
        for k, val in (result.get("trace") or {}).items(): ws2.append([k, json.dumps(val) if isinstance(val, (dict, list)) else val])
        ws3 = wb.create_sheet("Assumptions & Citations"); ws3.append(["field", "value", "unit", "source"])
        for k, a in (result.get("assumptions") or {}).items():
            ws3.append([k, a.get("value"), a.get("unit"), a.get("source", "")])
        path = REPORTS_DIR / f"levelized_{body.metric_id}_{stamp}.xlsx"; wb.save(path)
        return FileResponse(path, filename=path.name,
                            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    if body.format == "pdf":
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        path = REPORTS_DIR / f"levelized_{body.metric_id}_{stamp}.pdf"; styles = getSampleStyleSheet()
        story = [Paragraph(f"EEFA \u2014 {result['display_name']}", styles["Title"]),
                 Paragraph(f"Value: <b>{result['value']} {result['unit']}</b> \u00b7 {datetime.now(timezone.utc).isoformat()}", styles["Normal"]),
                 Paragraph(f"Boundary: {result['boundary']}", styles["Normal"]), Spacer(1, 8)]
        rows = [["Intermediate", "Value"]] + [[str(k), str(val)[:90]] for k, val in (result.get("trace") or {}).items()]
        tbl = Table(rows); tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3864")),
                                                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                                    ("FONTSIZE", (0, 0), (-1, -1), 8)]))
        story.append(tbl); story.append(Spacer(1, 8))
        for w in result["warnings"]: story.append(Paragraph(f"Warning: {w}", styles["Normal"]))
        story.append(Paragraph("Assumptions appendix: every field value, unit and source is listed in the companion XLSX export (Assumptions & Citations sheet).", styles["Normal"]))
        SimpleDocTemplate(str(path), pagesize=A4).build(story)
        return FileResponse(path, filename=path.name, media_type="application/pdf")
    raise HTTPException(400, "format must be xlsx or pdf")
