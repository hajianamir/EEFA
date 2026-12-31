"""Report rendering + endpoint (Phase-B enforcement split, D21).
"""
from __future__ import annotations

from typing import Any

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from .. import engine as eng
from .. import repositories
from .deps import emit, require_role

router = APIRouter()
logger = logging.getLogger("eefa.routers.reports")
ROOT = Path(__file__).resolve().parent.parent.parent
REPORTS_DIR = ROOT / "reports"; REPORTS_DIR.mkdir(exist_ok=True)


def _report_rows(project: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    inp = project["inputs"]; cf = eng.build_cashflow(inp)
    # Phase-A (D14): sensitivity validates parameters; the report only varies
    # parameters resolvable from the stored inputs / technology defaults.
    _tech = eng.TECHNOLOGIES.get(inp.get("technology", ""), {})
    _resolvable = {"capex_usd_kw", "capacity_factor"} if _tech else set()
    _params = {k: v for k, v in {"capex_usd_kw": (-0.2, 0.2), "electricity_price_usd_mwh": (-0.2, 0.2),
                                 "capacity_factor": (-0.15, 0.15)}.items()
               if k in inp or k in _resolvable}
    sens = eng.sensitivity(inp, _params) if _params else {"base": cf["indicators"].get("npv_usd"), "metric": "npv_usd", "tornado": []}
    env = eng.environmental(technology=inp.get("technology", "solar_pv"), capacity_kw=inp.get("capacity_kw", 1000))
    return cf, sens, env


def _levelized_block(project: dict[str, Any]) -> tuple[list[Any], list[str]]:
    """Levelized Costs section rows: (metric, unit, value, carbon intensity, warnings)."""
    inp = project.get("inputs") or {}
    items = inp.get("levelized_items") or []
    rows, warnings = [], []
    if items:
        from ..modules.levelized import get_metric as _gm
        for it in items:
            try:
                r = _gm(it["metric_id"]).run(it.get("values") or {})
                ci = (r.get("carbon_ready") or {}).get("emission_intensity_kg_per_t_nh3") or \
                     (r.get("carbon_ready") or {}).get("emission_intensity_kg_per_kwh_th") or \
                     (r.get("carbon_ready") or {}).get("emission_intensity_kg_per_kg_h2") or \
                     (r.get("carbon_ready") or {}).get("emission_intensity_kg_per_m3") or "—"
                rows.append((r["display_name"], r["unit"], r["value"], ci))
                warnings += [f"{r['metric_id']}: {w}" for w in r["warnings"]]
            except Exception as ex:
                warnings.append(f"{it.get('metric_id')}: {ex}")
    return rows, warnings


def _carrier_savings_block(project: dict[str, Any]) -> tuple[list[Any], dict[str, Any], list[Any]]:
    """Multi-Carrier Savings section data: never conflates carriers (A11)."""
    inp = project.get("inputs") or {}
    items = inp.get("carrier_savings_items") or []
    if items:
        from ..modules.savings import aggregate_savings as _agg
        try:
            agg = _agg(items, carbon_price_usd_t=float(inp.get("carbon_price_usd_t", 50.0)))
            rows = [(r["display_name"], r["unit_canonical"], r["baseline_consumption"], r["project_consumption"],
                     r["net_savings"], r["year1_savings_usd"], r["co2e_avoided_t"]) for r in agg["carriers"]]
            return rows, agg["totals"], agg["warnings"]
        except Exception:
            logger.debug("carrier-savings aggregation skipped in report rows; falling back to raw carrier_savings inputs", exc_info=True)
    cs = inp.get("carrier_savings") or {}
    if isinstance(cs, dict) and cs:
        rows = []
        for k, v in cs.items():
            if isinstance(v, dict):
                rows.append((k, "—", v.get("baseline_qty", "—"), "—", v.get("qty_saved", "—"),
                             v.get("annual_money_saved", "—"), "—"))
        return rows, {}, []
    return [], {}, []


def _citation_block(project: dict[str, Any]) -> tuple[list[str], list[tuple[str, Any]]]:
    """D29: assumptions & citations appendix — structured citation lines plus
    key inputs (never a raw JSON dump of the full inputs dict)."""
    inp = project.get("inputs") or {}
    tech_key = str(inp.get("technology", ""))
    row = eng.TECHNOLOGIES.get(tech_key, {})
    cit = eng.CITATIONS.get(tech_key, {})
    lines = [f"Assumption registry version: {eng.ASSUMPTION_VERSION}",
             f"Technology: {row.get('name', tech_key)} ({tech_key})"]
    if cit:
        lines.append(f"Citation: {cit.get('standard', '')} — {cit.get('edition', '')} "
                     f"(retrieved {cit.get('retrieved', '')}; status {cit.get('verification_status', '')}). "
                     f"Locator: {cit.get('locator', '')}")
    elif row.get("source"):
        lines.append(f"Source: {row['source']}")
    key_inputs = [(k, inp[k]) for k in ("technology", "capacity_kw", "electricity_price_usd_mwh",
                                        "discount_rate", "tax_rate", "debt_fraction", "debt_rate",
                                        "debt_tenor_years") if inp.get(k) is not None]
    return lines, key_inputs


def generate_report(project: dict[str, Any], fmt: str) -> Path:
    name = project["name"].replace(" ", "_"); cf, sens, env = _report_rows(project)
    mc_rows, mc_totals, mc_warnings = _carrier_savings_block(project)
    lv_rows, lv_warnings = _levelized_block(project)
    lv_html = ("<p>No levelized-cost metrics recorded for this project.</p>" if not lv_rows else
               "<table><tr><th>Metric</th><th>Unit</th><th>Value</th><th>Carbon intensity</th></tr>" +
               "".join(f"<tr><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td></tr>" for r in lv_rows) +
               "</table>" + ("<p>Warnings:</p><ul>" + "".join(f"<li>{w}</li>" for w in lv_warnings) + "</ul>" if lv_warnings else ""))
    mc_html = ("<p>No carrier savings recorded for this project.</p>" if not mc_rows else
               "<table><tr><th>Carrier</th><th>Unit</th><th>Baseline</th><th>Project</th><th>Net saved/yr</th><th>Year-1 USD</th><th>tCO2e/yr</th></tr>" +
               "".join(f"<tr><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td><td>{r[4]}</td><td>{r[5]}</td><td>{r[6]}</td></tr>" for r in mc_rows) +
               f"</table><p>Totals: year-1 savings USD {mc_totals.get('year1_savings_usd','—')}; PV USD {mc_totals.get('pv_savings_usd','—')}; "
               f"CO2e avoided {mc_totals.get('co2e_avoided_t_per_year','—')} t/yr.</p>" +
               ("<p>Warnings (assumptions appendix):</p><ul>" + "".join(f"<li>{w}</li>" for w in mc_warnings) + "</ul>" if mc_warnings else ""))
    ind = cf["indicators"]; narrative = eng.driver_narrative(cf, sens)
    cit_lines, key_inputs = _citation_block(project)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    if fmt == "html":
        rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in ind.items() if isinstance(v, (int, float)))
        body = f"<h1>{project['name']} — EEFA Investment Report</h1><p>Generated {datetime.now(timezone.utc).isoformat()} · Assumption version {eng.ASSUMPTION_VERSION}</p>" \
               f"<h2>Key indicators</h2><table>{rows}</table><h2>Driver analysis</h2><ul>{''.join('<li>'+n+'</li>' for n in narrative)}</ul>" \
               f"<h2>Assumptions &amp; citations</h2><p>{'<br/>'.join(cit_lines)}</p><table>{''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k, v in key_inputs)}</table>" \
               f"<h2>Multi-Carrier Savings</h2>{mc_html}<h2>Levelized Costs</h2>{lv_html}<h2>Environmental</h2><pre>{json.dumps(env, indent=2)}</pre><p>IFRS 9/7 nature-dependent PPA disclosures: see docs/STANDARDS.md §IFRS.</p>"
        path = REPORTS_DIR / f"{name}_{stamp}.html"; path.write_text(body, encoding="utf-8"); return path
    if fmt == "xlsx":
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active or wb.create_sheet(); ws.title = "Indicators"
        ws.append(["EEFA report", project["name"]]); ws.append(["Assumption version", eng.ASSUMPTION_VERSION])
        for k, v in ind.items(): ws.append([k, json.dumps(v) if isinstance(v, (list, dict)) else v])
        ws2 = wb.create_sheet("Cashflow")
        for r in cf["years"]: ws2.append([r["year"], r["revenue"], r["ebitda"], r["net_income"], r["dscr"]])
        ws3 = wb.create_sheet("Assumptions&Env")
        for line in cit_lines: ws3.append(["citation", line])
        for k, v in key_inputs: ws3.append(["input", k, v])
        for k, v in env.items(): ws3.append(["environment", k, json.dumps(v) if isinstance(v, (list, dict)) else v])
        ws4 = wb.create_sheet("CarrierSavings")
        ws4.append(["carrier", "unit", "baseline/yr", "project/yr", "net_saved/yr", "year1_usd", "co2e_avoided_t_yr"])
        for r in mc_rows: ws4.append(list(r))
        ws4.append([]); ws4.append(["year1_savings_usd_total", mc_totals.get("year1_savings_usd", "")])
        ws4.append(["pv_savings_usd_total", mc_totals.get("pv_savings_usd", "")])
        ws4.append(["co2e_avoided_t_per_year", mc_totals.get("co2e_avoided_t_per_year", "")])
        for w in mc_warnings: ws4.append(["warning", w])
        ws5 = wb.create_sheet("LevelizedCosts"); ws5.append(["metric", "unit", "value", "carbon_intensity"])
        for r in lv_rows: ws5.append(list(r))
        for w in lv_warnings: ws5.append(["warning", w])
        path = REPORTS_DIR / f"{name}_{stamp}.xlsx"; wb.save(path); return path
    if fmt == "docx":
        from docx import Document
        doc = Document(); doc.add_heading(f"{project['name']} — EEFA Investment Report", 0)
        doc.add_paragraph(f"Generated {datetime.now(timezone.utc).isoformat()} · Assumption version {eng.ASSUMPTION_VERSION}")
        doc.add_heading("Key indicators", 1)
        for k, v in ind.items():
            if isinstance(v, (int, float)): doc.add_paragraph(f"{k}: {v}")
        doc.add_heading("Driver analysis", 1)
        for n in narrative: doc.add_paragraph(n, style="List Bullet")
        doc.add_heading("Assumptions & citations (ISO/TS 14076)", 1)
        for line in cit_lines: doc.add_paragraph(line)
        for k, v in key_inputs: doc.add_paragraph(f"{k}: {v}")
        doc.add_heading("Environmental indicators", 1); doc.add_paragraph(json.dumps(env, indent=2))
        doc.add_heading("Multi-Carrier Savings", 1)
        if not mc_rows: doc.add_paragraph("No carrier savings recorded for this project.")
        for r in mc_rows: doc.add_paragraph(f"{r[0]} ({r[1]}): baseline {r[2]} -> project {r[3]}; net saved {r[4]}/yr; year-1 USD {r[5]}; avoided {r[6]} tCO2e/yr.")
        if mc_totals: doc.add_paragraph(f"Totals: year-1 USD {mc_totals.get('year1_savings_usd','-')}; PV USD {mc_totals.get('pv_savings_usd','-')}; CO2e avoided {mc_totals.get('co2e_avoided_t_per_year','-')} t/yr.")
        for w in mc_warnings: doc.add_paragraph(f"Warning: {w}", style="List Bullet")
        doc.add_heading("Levelized Costs", 1)
        if not lv_rows: doc.add_paragraph("No levelized-cost metrics recorded for this project.")
        for r in lv_rows: doc.add_paragraph(f"{r[0]}: {r[2]} {r[1]} (carbon intensity {r[3]}).")
        for w in lv_warnings: doc.add_paragraph(f"Warning: {w}", style="List Bullet")
        doc.add_paragraph("IFRS 9/IFRS 7 nature-dependent electricity contract disclosures are structured per IASB December 2024 amendments (effective 1 Jan 2026).")
        path = REPORTS_DIR / f"{name}_{stamp}.docx"; doc.save(str(path)); return path
    if fmt == "pdf":
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
        path = REPORTS_DIR / f"{name}_{stamp}.pdf"; styles = getSampleStyleSheet()
        story = [Paragraph(f"{project['name']} \u2014 EEFA Investment Report", styles["Title"]),
                 Paragraph(f"Generated {datetime.now(timezone.utc).isoformat()} \u00b7 Assumption version {eng.ASSUMPTION_VERSION}", styles["Normal"]), Spacer(1, 12),
                 Paragraph("Key indicators", styles["Heading1"]),
                 Table([[k, str(v)] for k, v in ind.items() if isinstance(v, (int, float))]),
                 Paragraph("Driver analysis", styles["Heading1"])]
        story += [Paragraph(n, styles["Normal"]) for n in narrative]
        story.append(Paragraph("Multi-Carrier Savings", styles["Heading1"]))
        if not mc_rows:
            story.append(Paragraph("No carrier savings recorded for this project.", styles["Normal"]))
        else:
            for r in mc_rows:
                story.append(Paragraph(f"{r[0]} ({r[1]}): baseline {r[2]} -> project {r[3]}; net saved {r[4]}/yr; year-1 USD {r[5]}; avoided {r[6]} tCO2e/yr.", styles["Normal"]))
            story.append(Paragraph(f"Totals: year-1 USD {mc_totals.get('year1_savings_usd','-')}; PV USD {mc_totals.get('pv_savings_usd','-')}; CO2e {mc_totals.get('co2e_avoided_t_per_year','-')} t/yr.", styles["Normal"]))
            for w in mc_warnings:
                story.append(Paragraph(f"Warning: {w}", styles["Normal"]))
        story.append(Paragraph("Levelized Costs", styles["Heading1"]))
        if not lv_rows:
            story.append(Paragraph("No levelized-cost metrics recorded for this project.", styles["Normal"]))
        else:
            for r in lv_rows:
                story.append(Paragraph(f"{r[0]}: {r[2]} {r[1]} (carbon intensity {r[3]}).", styles["Normal"]))
            for w in lv_warnings:
                story.append(Paragraph(f"Warning: {w}", styles["Normal"]))
        from html import escape as _esc
        story.append(Paragraph("Assumptions &amp; citations", styles["Heading1"]))
        for line in cit_lines: story.append(Paragraph(_esc(line), styles["Normal"]))
        for k, v in key_inputs: story.append(Paragraph(f"{_esc(k)}: {_esc(str(v))}", styles["Normal"]))
        SimpleDocTemplate(str(path), pagesize=A4).build(story); return path
    raise HTTPException(400, "format must be html, xlsx, docx or pdf")


@router.post("/api/projects/{pid}/report")
@router.post("/api/v1/projects/{pid}/report")
def report(pid: str, fmt: str = "html") -> FileResponse:
    require_role(["analyst", "reviewer", "manager"])
    proj = repositories.get_project(pid)
    if proj is None: raise HTTPException(404, "Project not found")
    path = generate_report(proj["payload"], fmt)
    emit("report.generated", {"project_id": pid, "format": fmt, "file": path.name}, "generate_report", pid)
    return FileResponse(path, filename=path.name)
