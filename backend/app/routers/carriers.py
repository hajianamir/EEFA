"""Multi-carrier savings routes, Addendum A (Phase-B enforcement split, D21).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .. import repositories
from ..modules.carriers import get_carrier as _get_carrier
from ..modules.carriers.base import CarrierBase
from ..modules.carriers import list_carriers as _list_carriers
from ..modules.savings import aggregate_savings as _aggregate_savings
from .deps import actor_name, emit
from .reports import REPORTS_DIR

router = APIRouter()


class CarrierCalcIn(BaseModel):
    values: dict[str, Any] = {}


class SavingsAggregateIn(BaseModel):
    items: list[dict[str, Any]] = []
    carbon_price_usd_t: float = 50.0


class SaveScenarioIn(BaseModel):
    name: str = Field(..., min_length=1)
    project_id: str | None = None
    items: list[dict[str, Any]] = []
    carbon_price_usd_t: float = 50.0
    base_inputs: dict[str, Any] = {}


def _carrier_or_400(carrier_id: str) -> CarrierBase:
    try: return _get_carrier(carrier_id)
    except KeyError as ex: raise HTTPException(400, str(ex))


@router.get("/api/v1/carriers")
def v1_carriers() -> dict[str, Any]:
    summaries = []
    for c in _list_carriers():
        summaries.append({"carrier_id": c["carrier_id"], "display_name": c["display_name"], "icon": c["icon"],
                          "group": c["group"], "description": c["description"], "unit_canonical": c["unit_canonical"],
                          "standards": c["standards"], "field_count": len(c["fields"])})
    groups: dict[str, list[str]] = {}
    for s in summaries: groups.setdefault(s["group"], []).append(s["carrier_id"])
    return {"carriers": summaries, "count": len(summaries), "groups": groups,
            "water_note": "Water is registered per source type (water_seawater, water_wastewater, water_well, water_river, water_brackish, water_rain); generic 'water' is rejected — source selection is mandatory."}


@router.get("/api/v1/carriers/{carrier_id}/schema")
def v1_carrier_schema(carrier_id: str) -> dict[str, Any]:
    return _carrier_or_400(carrier_id).describe()


def _run_carrier(carrier_id: str, values: dict[str, Any], emit_event: bool) -> dict[str, Any]:
    carrier = _carrier_or_400(carrier_id)
    try:
        result = carrier.calculate(values or {})
    except ValueError as ex:
        raise HTTPException(422, {"carrier_id": carrier_id, "error": str(ex)})
    result["warnings"] = result.get("warnings", [])
    if emit_event:
        emit("savings.completed", {"carrier_id": carrier_id, "year1_savings_usd": result["year1_savings_usd"],
                                   "pv_savings_usd": result["pv_savings_usd"], "co2e_avoided_t": result["co2e_avoided_t"],
                                   "warnings": result["warnings"]}, "carrier_calculate", carrier_id)
    return result


@router.post("/api/v1/carriers/{carrier_id}/preview")
def v1_carrier_preview(carrier_id: str, body: CarrierCalcIn) -> dict[str, Any]:
    """Live preview — side-effect free (no Outbox event)."""
    return _run_carrier(carrier_id, body.values, False)


@router.post("/api/v1/carriers/{carrier_id}/calculate")
def v1_carrier_calculate(carrier_id: str, body: CarrierCalcIn) -> dict[str, Any]:
    """Professional calculation — publishes savings.completed to the Outbox."""
    return _run_carrier(carrier_id, body.values, True)


@router.post("/api/v1/savings/aggregate")
def v1_savings_aggregate(body: SavingsAggregateIn) -> dict[str, Any]:
    try:
        agg = _aggregate_savings(body.items, carbon_price_usd_t=body.carbon_price_usd_t)
    except KeyError as ex: raise HTTPException(400, str(ex))
    except ValueError as ex: raise HTTPException(422, str(ex))
    emit("savings.completed", {"scope": "aggregate", "carriers": [r["carrier_id"] for r in agg["carriers"]],
                               "year1_savings_usd": agg["totals"]["year1_savings_usd"], "pv_savings_usd": agg["totals"]["pv_savings_usd"],
                               "co2e_avoided_t_per_year": agg["totals"]["co2e_avoided_t_per_year"], "warnings": agg["warnings"]},
         "savings_aggregate", "multi-carrier")
    return agg


@router.post("/api/v1/savings/save-as-scenario", status_code=201)
def v1_save_as_scenario(body: SaveScenarioIn) -> dict[str, Any]:
    try:
        agg = _aggregate_savings(body.items, carbon_price_usd_t=body.carbon_price_usd_t)
    except KeyError as ex: raise HTTPException(400, str(ex))
    except ValueError as ex: raise HTTPException(422, str(ex))
    sid = str(uuid.uuid4()); actor = actor_name()
    payload = {"kind": "carrier_savings", "items": body.items, "carbon_price_usd_t": body.carbon_price_usd_t, "base_inputs": body.base_inputs}
    try:
        pid, sid = repositories.create_scenario_with_project(
            body.project_id, body.name + " (carriers)", {"inputs": body.base_inputs},
            body.name, payload, actor,
            events=[("savings.completed", {"scope": "save-as-scenario", "scenario_id": sid, "project_id": body.project_id,
                                           "year1_savings_usd": agg["totals"]["year1_savings_usd"], "warnings": agg["warnings"]},
                     "savings_save_as_scenario", sid),
                    ("scenario.created", {"scenario": body.name, "kind": "carrier_savings"}, "add_scenario", "carrier_savings")],
            scenario_id=sid)
    except LookupError:
        raise HTTPException(404, "Project not found")
    return {"scenario_id": sid, "project_id": pid, "name": body.name, "aggregate": agg}


@router.get("/api/v1/savings/{scenario_id}")
def v1_get_savings_scenario(scenario_id: str) -> dict[str, Any]:
    row = repositories.get_scenario(scenario_id)
    if not row: raise HTTPException(404, "Savings scenario not found")
    payload = row["payload"]
    if payload.get("kind") != "carrier_savings":
        raise HTTPException(404, "Scenario is not a carrier-savings scenario")
    agg = _aggregate_savings(payload.get("items") or [], carbon_price_usd_t=float(payload.get("carbon_price_usd_t", 50.0)))
    return {"scenario_id": row["id"], "name": row["name"], "project_id": row["project_id"], "created_at": row["created_at"],
            "items": payload.get("items") or [], "base_inputs": payload.get("base_inputs") or {}, "aggregate": agg}


class SavingsExportIn(BaseModel):
    items: list[dict[str, Any]] = []
    carbon_price_usd_t: float = 50.0
    format: str = "xlsx"


@router.post("/api/v1/savings/export")
def v1_savings_export(body: SavingsExportIn) -> FileResponse:
    """Excel/PDF export of a multi-carrier savings calculation (Addendum A6)."""
    try:
        agg = _aggregate_savings(body.items, carbon_price_usd_t=body.carbon_price_usd_t)
    except KeyError as ex: raise HTTPException(400, str(ex))
    except ValueError as ex: raise HTTPException(422, str(ex))
    emit("savings.completed", {"scope": "export", "format": body.format,
                               "year1_savings_usd": agg["totals"]["year1_savings_usd"]}, "savings_export", "multi-carrier")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    head = ["Carrier", "Unit", "Baseline/yr", "Project/yr", "Net saved/yr", "Year-1 savings USD",
            "PV savings USD", "tCO2e avoided/yr", "Payback yrs", "NPV measure USD"]
    rows = [[r["display_name"], r["unit_canonical"], r["baseline_consumption"], r["project_consumption"], r["net_savings"],
             r["year1_savings_usd"], r["pv_savings_usd"], r["co2e_avoided_t"], r["simple_payback_years"], r["npv_measure_usd"]] for r in agg["carriers"]]
    if body.format == "xlsx":
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active or wb.create_sheet(); ws.title = "Carrier Savings"
        ws.append(["EEFA Multi-Carrier Savings", stamp]); ws.append(head)
        for row in rows: ws.append(row)
        ws.append([]); ws.append(["Year-1 savings USD (total)", agg["totals"]["year1_savings_usd"]])
        ws.append(["PV savings USD (total)", agg["totals"]["pv_savings_usd"]])
        ws.append(["tCO2e avoided/yr (total)", agg["totals"]["co2e_avoided_t_per_year"]])
        ws.append(["Warnings", "; ".join(agg["warnings"]) or "none"])
        ws2 = wb.create_sheet("Assumptions & Citations")
        ws2.append(["carrier_id", "field", "value", "unit", "source"])
        for it in body.items:
            car = _get_carrier(it["carrier_id"]); vals = it.get("values") or {}
            for f in car.fields:
                ws2.append([it["carrier_id"], f["key"], vals.get(f["key"], f.get("default")), f.get("unit", ""), f.get("source", "")])
        path = REPORTS_DIR / f"savings_{stamp}.xlsx"; wb.save(path)
        return FileResponse(path, filename=path.name,
                            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    if body.format == "pdf":
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        path = REPORTS_DIR / f"savings_{stamp}.pdf"; styles = getSampleStyleSheet()
        story = [Paragraph("EEFA \u2014 Multi-Carrier Savings", styles["Title"]),
                 Paragraph(f"Generated {datetime.now(timezone.utc).isoformat()} \u00b7 Carriers are reported separately and never conflated.", styles["Normal"]), Spacer(1, 10)]
        tbl = Table([head] + rows)
        tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3864")),
                                 ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                 ("FONTSIZE", (0, 0), (-1, -1), 7.5)]))
        story.append(tbl); story.append(Spacer(1, 8))
        story.append(Paragraph(f"Totals \u2014 Year-1 savings USD {agg['totals']['year1_savings_usd']}; PV USD {agg['totals']['pv_savings_usd']}; CO2e avoided {agg['totals']['co2e_avoided_t_per_year']} t/yr.", styles["Normal"]))
        for w in agg["warnings"]: story.append(Paragraph(f"Warning: {w}", styles["Normal"]))
        story.append(Paragraph("Assumptions appendix: every field value, unit and source is listed in the companion XLSX export (Assumptions & Citations sheet) and in the calculation trace.", styles["Normal"]))
        SimpleDocTemplate(str(path), pagesize=A4).build(story)
        return FileResponse(path, filename=path.name, media_type="application/pdf")
    raise HTTPException(400, "format must be xlsx or pdf")
