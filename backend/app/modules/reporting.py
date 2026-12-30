"""Module: reporting. Reporting narrative/driver analysis (Sec 6).
Public API is importable from app.modules.reporting; cross-module calls use public functions only.
"""
from __future__ import annotations
from typing import Any

def driver_narrative(base_result: Any, sens_result: Any) -> list[str]:
    """Plain-English driver analysis for reports (Section 6.3)."""
    lines, base_npv = [], (base_result.get("indicators") or {}).get("npv_usd")
    tornado = (sens_result or {}).get("tornado", [])
    total_swing = sum(r["swing"] for r in tornado) or 1.0
    nice = {"capex_usd_kw": "CAPEX", "electricity_price_usd_mwh": "power price", "capacity_factor": "capacity factor",
            "fixed_om_usd_kw_yr": "fixed O&M", "fuel_usd_mwh": "fuel price", "discount_rate": "discount rate"}
    for r in tornado:
        share = r["swing"] / total_swing * 100
        if share >= 5:
            lines.append(f"About {share:.0f}% of NPV sensitivity is driven by {nice.get(r['parameter'], r['parameter'])} "
                         f"(NPV ranges from {r['value_low']:,.0f} to {r['value_high']:,.0f} USD across the tested range).")
    ind = base_result.get("indicators") or {}
    if base_npv is not None:
        lines.append(f"Base-case NPV is {base_npv:,.0f} USD at the stated discount rate; "
                     f"the project {'creates value (NPV > 0)' if base_npv > 0 else 'destroys value (NPV < 0)'} under EN 17463 VALERI criteria.")
    if ind.get("min_dscr") is not None:
        lines.append(f"Minimum DSCR is {ind['min_dscr']:.2f}x" + (" — below typical bankability thresholds (1.20x–1.30x), so debt sculpting or more equity should be considered." if ind["min_dscr"] < 1.2 else " — within typical bankability thresholds."))
    return lines
