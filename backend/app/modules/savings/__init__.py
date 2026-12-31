"""Savings aggregation & integration (Addendum A4).

aggregate_savings() runs every selected carrier's professional calculation and
produces: (1) per-carrier breakdown with traces/citations/warnings, (2) a
finance-ready carrier_savings mapping that build_cashflow() consumes directly
(so NPV/IRR/DSCR/VALCOE reflect ALL carriers), and (3) a carbon-coupling block
(total tCO2e avoided + revenue at a carbon price) feeding the carbon module.
Each calculation publishes a `savings.completed` Outbox event (wired in main.py).
"""
from __future__ import annotations
from typing import Any
from ..carriers import get_carrier

# --- legacy simple savings (kept for backward compatibility) ----------------
CARRIERS = ["water", "electricity", "gas", "heat", "cooling"]
def carrier_savings(baseline: dict[str, Any], project: dict[str, Any], prices: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    total = 0.0
    for c in CARRIERS:
        b, p, pr = float(baseline.get(c, 0)), float(project.get(c, 0)), float(prices.get(c, 0))
        saved = b - p; money = saved * pr; total += money
        out[c] = {"baseline_qty": b, "project_qty": p, "qty_saved": saved, "unit_price": pr,
                  "annual_money_saved": money, "pct_saved": (saved / b * 100 if b else 0.0)}
    out["total_annual_money_saved"] = total
    return out

def _finance_key(carrier_id: str) -> str:
    # D9 (enforcement): the finance-ready key IS the carrier id. The pre-split
    # aliases ("water", "gas") conflated distinct registered carriers (e.g.
    # water_seawater + water_well) into one finance line and produced keys
    # that are not carrier ids at all. Per-carrier lines keep every carrier
    # separate; the merge branch below then only combines duplicate items of
    # the SAME carrier (same driver/unit, money reconciles exactly).
    return carrier_id

def aggregate_savings(items: list[dict[str, Any]], carbon_price_usd_t: float = 50.0) -> dict[str, Any]:
    """items: [{carrier_id, values:{...}}]. Returns breakdown + finance/carbon/VALCOE coupling."""
    results: list[Any] = []
    finance_ready: dict[str, Any] = {}
    total_pv = total_year1 = total_capex = total_co2e_t = 0.0
    elec_saved_mwh = elec_kwh_saved = 0.0
    max_years = 0
    for it in items:
        carrier = get_carrier(it["carrier_id"])
        r = carrier.calculate(it.get("values") or {})
        r["finance_carrier_key"] = _finance_key(it["carrier_id"])
        results.append(r)
        total_pv += r["pv_savings_usd"]; total_year1 += r["year1_savings_usd"]; total_capex += r["capex_measure_usd"]
        total_co2e_t += r["co2e_avoided_t"]; max_years = max(max_years, len(r["annual_savings_series_usd"]))
        elec_kwh_saved += r["energy_intensity"]["energy_saved_kwh"]
        if it["carrier_id"] == "electricity": elec_saved_mwh += r["net_savings"]
        key = r["finance_carrier_key"]
        esc = float((it.get("values") or {}).get("escalation_rate", 0.02) or 0.02)
        # D9: finance lines carry the carrier's own savings driver. qty_saved /
        # unit_price are always a dimensionally consistent pair (driver qty x
        # driver price = year-1 USD); canonical-unit quantities are kept in
        # separate explicit fields so nothing conflates e.g. Nm3 with kWh.
        drv = r.get("driver_saved") or {"driver": r.get("savings_driver", "canonical_unit"),
                                        "quantity": r["net_savings"], "unit": r["unit_canonical"]}
        dqty = float(drv.get("quantity") or 0.0)
        price = (r["year1_savings_usd"] / dqty) if dqty else 0.0
        if key in finance_ready:  # multiple carriers/sources under one finance key (e.g. water sources)
            prev = finance_ready[key]
            if prev.get("driver") != drv.get("driver") or prev.get("driver_unit") != drv.get("unit"):
                raise ValueError(f"Cannot merge carrier '{it['carrier_id']}' into finance line '{key}': driver "
                                 f"{drv.get('driver')}/{drv.get('unit')} differs from existing line driver "
                                 f"{prev.get('driver')}/{prev.get('driver_unit')}.")
            money = prev["annual_money_saved"] + r["year1_savings_usd"]
            qty = prev["qty_saved"] + dqty
            finance_ready[key] = {"qty_saved": qty,
                                  "unit_price": (money / qty) if qty else 0.0,  # qty x price reconciles to annual money
                                  "driver": drv.get("driver"), "driver_unit": drv.get("unit"),
                                  "canonical_qty_saved": prev.get("canonical_qty_saved", 0.0) + r["net_savings"],
                                  "canonical_unit": r["unit_canonical"],
                                  "escalation": esc, "annual_money_saved": money,
                                  "capex_measure_usd": prev.get("capex_measure_usd", 0.0) + r["capex_measure_usd"],
                                  "baseline_qty": prev.get("baseline_qty", 0) + r["baseline_consumption"]}
        else:
            finance_ready[key] = {"qty_saved": dqty, "unit_price": price, "driver": drv.get("driver"),
                                  "driver_unit": drv.get("unit"),
                                  "canonical_qty_saved": r["net_savings"], "canonical_unit": r["unit_canonical"],
                                  "escalation": esc, "annual_money_saved": r["year1_savings_usd"],
                                  "capex_measure_usd": r["capex_measure_usd"],
                                  "baseline_qty": r["baseline_consumption"]}
    series = [sum(r["annual_savings_series_usd"][t] for r in results if t < len(r["annual_savings_series_usd"])) for t in range(max_years)]
    return {
        "carriers": results,
        "totals": {"year1_savings_usd": round(total_year1, 2), "pv_savings_usd": round(total_pv, 2),
                   "capex_measure_usd": round(total_capex, 2), "npv_measures_usd": round(total_pv - total_capex, 2),
                   "co2e_avoided_t_per_year": round(total_co2e_t, 4), "annual_savings_series_usd": [round(x, 2) for x in series]},
        "finance_ready_carrier_savings": finance_ready,
        "carbon_coupling": {"additional_tco2e_per_year": round(total_co2e_t, 4), "carbon_price_usd_t": carbon_price_usd_t,
                            "carbon_revenue_usd_per_year": round(total_co2e_t * carbon_price_usd_t, 2),
                            "note": "Feed additional_tco2e_per_year into the carbon module / Finance carbon_credits_t_per_year."},
        "valcoe_coupling": {"electricity_net_saving_mwh": round(elec_saved_mwh, 3),
                            "pumping_and_compressor_electricity_saved_kwh": round(elec_kwh_saved, 1),
                            "note": "Electricity-carrier savings reduce net demand (capture-price uplift in VALCOE); pumping/compressor kWh savings from water/air carriers are monetised inside each carrier's own year-1 USD (driver-consistent finance_ready lines). Measure CAPEX per finance line flows into Finance project CAPEX (D1)."},
        "warnings": [f"{r['carrier_id']}: {w}" for r in results for w in r["warnings"]],
    }
