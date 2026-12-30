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
def carrier_savings(baseline: dict, project: dict, prices: dict) -> dict[str, Any]:
    out, total = {}, 0.0
    for c in CARRIERS:
        b, p, pr = float(baseline.get(c, 0)), float(project.get(c, 0)), float(prices.get(c, 0))
        saved = b - p; money = saved * pr; total += money
        out[c] = {"baseline_qty": b, "project_qty": p, "qty_saved": saved, "unit_price": pr,
                  "annual_money_saved": money, "pct_saved": (saved / b * 100 if b else 0.0)}
    out["total_annual_money_saved"] = total
    return out

_FINANCE_KEY = {"electricity": "electricity", "gas_natural": "gas", "heat": "heat", "cooling": "cooling"}

def _finance_key(carrier_id: str) -> str:
    if carrier_id.startswith("water_"): return "water"
    if carrier_id.startswith("fuel_"): return carrier_id
    return _FINANCE_KEY.get(carrier_id, carrier_id)

def aggregate_savings(items: list[dict[str, Any]], carbon_price_usd_t: float = 50.0) -> dict[str, Any]:
    """items: [{carrier_id, values:{...}}]. Returns breakdown + finance/carbon/VALCOE coupling."""
    results, finance_ready = [], {}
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
        price = (r["year1_savings_usd"] / r["net_savings"]) if r["net_savings"] else float((it.get("values") or {}).get("tariff_year1", 0) or 0)
        if key in finance_ready:  # multiple water sources aggregate into one finance line
            prev = finance_ready[key]
            finance_ready[key] = {"qty_saved": prev["qty_saved"] + r["net_savings"], "unit_price": price,
                                  "escalation": esc, "annual_money_saved": prev["annual_money_saved"] + r["year1_savings_usd"],
                                  "baseline_qty": prev.get("baseline_qty", 0) + r["baseline_consumption"]}
        else:
            finance_ready[key] = {"qty_saved": r["net_savings"], "unit_price": price, "escalation": esc,
                                  "annual_money_saved": r["year1_savings_usd"], "baseline_qty": r["baseline_consumption"]}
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
                            "note": "Electricity-carrier savings reduce net demand (capture-price uplift in VALCOE); pumping/compressor kWh savings from water/air carriers monetise via the electricity tariff in finance_ready."},
        "warnings": [f"{r['carrier_id']}: {w}" for r in results for w in r["warnings"]],
    }
