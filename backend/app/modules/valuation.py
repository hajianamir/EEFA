"""Module: valuation. Core Energy Valuation: LCOE (screening & bankable), VALCOE, Firm LCOE, LCOS.

Phase-A remediation (D6/D7). Honesty rules enforced here:

* ``lcoe`` is the **screening** formula (discounted costs / discounted
  generation, pre-tax, pre-financing) and is labeled as such everywhere it is
  returned. It is *indicative*, not bankable.
* ``lcoe_bankable`` is the post-tax, levered LCOE: the level USD/MWh price
  (escalating only if an explicit revenue escalation is given) that sets
  levered equity NPV to zero at the equity discount rate, with corporate tax
  after interest, a tax-loss carryforward, depreciation, debt service
  (annuity), decommissioning and salvage. With tax=0, debt=0 and no
  escalations it reduces exactly to the screening LCOE (tested). Reference
  band: OECD-NEA/EPRI (2026) *The Costs of Generating Electricity 2025* —
  large nuclear NOAK overnight cost 5,502 USD/kW, median LCOE 81 USD/MWh
  (published range 56–87 USD/MWh across submissions/discount-rate cases).
* ``valcoe`` implements the IEA value-adjustment structure
  ``VALCOE = LCOE + (E_sys−E_x) + (C_sys−C_x) + (F_sys−F_x)``. Energy and
  capacity value adjustments are computed from supplied values. The
  flexibility adjustment is only standards-based when absolute flexibility
  values (USD/MWh, from a system/dispatch study) are supplied; otherwise the
  legacy peaking-plant derivation is used and the result is labeled
  ``indicative_heuristic`` with **no standards claim**.
* ``firm_lcoe`` either runs a documented simplified firming model
  (annual-energy balance with storage sized by cycles/duration — not a
  chronological dispatch optimisation) or, without firming inputs, returns
  the legacy adder labeled ``indicative_heuristic``.
* ``lcos`` is the discounted formulation (PV of costs / PV of discharged
  energy) including degradation, a replacement battery at a chosen year and
  augmentation O&M. With degradation=0 and no replacement it reduces to the
  previous annuity expression (tested via cycle monotonicity + identity).
"""
from __future__ import annotations
from typing import Any
from .assumptions import tech

OECD_NEA_EPRI_2025 = {
    "title": "OECD-NEA/EPRI, The Costs of Generating Electricity 2025 (10th edition)",
    "nuclear_noak_overnight_usd_kw": 5502.0,
    "nuclear_noak_lcoe_median_usd_mwh": 81.0,
    "nuclear_noak_lcoe_range_usd_mwh": [56.0, 87.0],
    "note": "Median across country submissions; LCOE range reflects discount-rate/submission spread. EEFA bankable test asserts the published range, not false precision.",
}

SCREENING_LABEL = "LCOE (screening) — indicative, pre-tax, pre-financing"
BANKABLE_LABEL = "LCOE (bankable, post-tax, levered)"


def crf(r: float, n: int) -> float:
    if n <= 0:
        raise ValueError("life must be positive")
    if abs(r) < 1e-12:
        return 1.0 / n
    if r <= -1:
        raise ValueError("discount rate must be > -1")
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


def annual_generation_mwh(capacity_kw: float, cf: float) -> float:
    if capacity_kw < 0:
        raise ValueError("capacity_kw must be >= 0")
    if not (0 < cf <= 1):
        raise ValueError("capacity factor must be in (0,1]")
    return capacity_kw * cf * 8760.0 / 1000.0


def _validate_common(capex_kw: Any, cf: Any, life: Any, discount_rate: Any, capacity_kw: Any) -> Any:
    if capex_kw < 0:
        raise ValueError("capex_kw must be >= 0")
    if not (0 < cf <= 1):
        raise ValueError("capacity factor must be in (0,1]")
    if int(life) < 1:
        raise ValueError("life must be >= 1 year")
    if discount_rate <= -1:
        raise ValueError("discount_rate must be > -1")
    if capacity_kw <= 0:
        raise ValueError("capacity_kw must be > 0")


def lcoe(*, capex_kw: Any, fixed_om_kw: Any=0.0, var_om_mwh: Any=0.0, fuel_mwh: Any=0.0, cf: Any, life: Any=25, discount_rate: Any=0.07,
         carbon_price_t: Any=0.0, emission_t_mwh: Any=0.0, decommissioning_kw: Any=0.0, degradation: Any=0.0, capacity_kw: Any=1000.0) -> float:
    """Screening LCOE (USD/MWh): OECD-NEA/EPRI discounted-cost / discounted-generation, pre-tax, pre-financing."""
    _validate_common(capex_kw, cf, life, discount_rate, capacity_kw)
    num = den = 0.0
    for t in range(0, int(life) + 1):
        df = 1.0 / (1 + discount_rate) ** t
        gen_mwh = 0.0 if t == 0 else capacity_kw * cf * 8760.0 / 1000.0 * (1 - degradation) ** (t - 1)
        cost = 0.0
        if t == 0:
            cost += capex_kw * capacity_kw
        else:
            cost += (fixed_om_kw * capacity_kw + (var_om_mwh + fuel_mwh + carbon_price_t * emission_t_mwh) * gen_mwh)
        if t == int(life):
            cost += decommissioning_kw * capacity_kw
        num += cost * df
        den += gen_mwh * df
    return num / den if den else float("nan")


def lcoe_screening(**kw: Any) -> float:
    """Explicit alias for the screening LCOE (same numerics as lcoe())."""
    return lcoe(**kw)


def lcoe_for_technology(key: str, discount_rate: Any=0.07, carbon_price_t: Any=0.0, **over: Any) -> dict[str, Any]:
    d = tech(key)
    d.update(over)
    v = lcoe(capex_kw=d["capex_kw"], fixed_om_kw=d["fixed_om_kw"], var_om_mwh=d["var_om_mwh"], fuel_mwh=d["fuel_mwh"],
             cf=d["cf"], life=d["life"], discount_rate=discount_rate, carbon_price_t=carbon_price_t,
             emission_t_mwh=d["emission_t_mwh"], degradation=d.get("degradation", 0.0),
             decommissioning_kw=d.get("decommissioning_kw", 0.0))
    return {"technology": key, "name": d["name"], "lcoe_usd_mwh": round(v, 3), "inputs": d, "source": d["source"],
            "mode": "screening", "label": SCREENING_LABEL,
            "disclaimer": "Indicative screening LCOE: pre-tax, pre-financing, no inflation or degradation tax shield. Use lcoe_bankable for post-tax levered appraisal.",
            "standards_claim": None}


def lcoe_bankable(*, capex_kw: Any, fixed_om_kw: Any=0.0, var_om_mwh: Any=0.0, fuel_mwh: Any=0.0, cf: Any, life: Any=25, discount_rate: Any=0.07,
                  tax_rate: Any=0.0, depreciation_years: Any=None, debt_fraction: Any=0.0, debt_rate: Any=0.05, debt_tenor_years: Any=15,
                  cost_escalation: Any=0.0, fuel_escalation: Any=None, revenue_escalation: Any=0.0,
                  carbon_price_t: Any=0.0, emission_t_mwh: Any=0.0, decommissioning_kw: Any=0.0, salvage_pct_capex: Any=0.0,
                  degradation: Any=0.0, capacity_kw: Any=1000.0, construction_years: Any=0) -> dict[str, Any]:
    """Post-tax, levered (bankable) LCOE in USD/MWh (year-1 price basis).

    Solves for the energy price p such that levered equity NPV at
    ``discount_rate`` is zero. Corporate tax is charged on EBT (after interest)
    with an indefinite loss carryforward (documented generic assumption;
    jurisdiction expiry is a finance.build_cashflow input). Depreciation is
    straight-line over ``depreciation_years`` (default = life) on overnight
    CAPEX. Debt is an annuity facility ``debt_fraction × CAPEX`` at
    ``debt_rate`` over ``debt_tenor_years``. Construction-period timing is
    represented only through the note in citations (no IDC schedule here —
    use finance.build_cashflow for construction/IDC modelling); this keeps
    the screening↔bankable reduction exact in the no-tax/no-debt case.
    """
    _validate_common(capex_kw, cf, life, discount_rate, capacity_kw)
    if not (0 <= tax_rate <= 1):
        raise ValueError("tax_rate must be in [0,1]")
    if not (0 <= debt_fraction <= 1):
        raise ValueError("debt_fraction must be in [0,1]")
    if int(life) < 1:
        raise ValueError("life must be >= 1 year")
    life_i = int(life)
    dep_years = int(depreciation_years or life_i)
    if dep_years < 1:
        raise ValueError("depreciation_years must be >= 1")
    r_fuel = cost_escalation if fuel_escalation is None else fuel_escalation
    capex_total = capex_kw * capacity_kw
    debt0 = debt_fraction * capex_total
    # annuity debt schedule (local implementation to avoid a circular import)
    sched = []
    bal = debt0
    if debt0 > 0 and debt_tenor_years > 0:
        pmt = bal * crf(debt_rate, int(debt_tenor_years)) if debt_rate > 0 else bal / int(debt_tenor_years)
        for y in range(1, life_i + 1):
            interest = bal * debt_rate
            princ = min(bal, max(0.0, pmt - interest))
            if y == int(debt_tenor_years):
                princ = bal
            bal = max(0.0, bal - princ)
            sched.append((interest, princ))
            if bal <= 1e-9:
                break
    dep_annual = capex_total / dep_years

    def equity_npv(price: float) -> float:
        losses = 0.0
        npv_eq = -(capex_total - debt0)
        for y in range(1, life_i + 1):
            gen = capacity_kw * cf * 8760.0 / 1000.0 * (1 - degradation) ** (y - 1)
            rev = price * (1 + revenue_escalation) ** (y - 1) * gen
            opex = (fixed_om_kw * capacity_kw * (1 + cost_escalation) ** (y - 1)
                    + (var_om_mwh + carbon_price_t * emission_t_mwh) * gen
                    + fuel_mwh * gen * (1 + r_fuel) ** (y - 1))
            dep = dep_annual if y <= dep_years else 0.0
            interest, princ = sched[y - 1] if y - 1 < len(sched) else (0.0, 0.0)
            ebt = rev - opex - dep - interest
            if y == life_i:
                ebt += salvage_pct_capex * capex_total - decommissioning_kw * capacity_kw
            if ebt < 0:
                losses += -ebt
                tax = 0.0
            else:
                use = min(losses, ebt)
                losses -= use
                tax = (ebt - use) * tax_rate
            eq_cf = rev - opex - tax - interest - princ
            if y == life_i:
                eq_cf += salvage_pct_capex * capex_total - decommissioning_kw * capacity_kw
            npv_eq += eq_cf / (1 + discount_rate) ** y
        return float(npv_eq)

    lo, hi = 0.0, 1.0
    flo = equity_npv(lo)
    while equity_npv(hi) < 0 and hi < 1e7:
        hi *= 2.0
    if flo > 0:
        price = 0.0
    else:
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if equity_npv(mid) < 0:
                lo = mid
            else:
                hi = mid
        price = 0.5 * (lo + hi)
    return {
        "lcoe_bankable_usd_mwh": round(price, 4),
        "lcoe_usd_mwh": round(price, 4),
        "mode": "bankable_post_tax_levered",
        "label": BANKABLE_LABEL,
        "standards_claim": "OECD-NEA/EPRI methodology (post-tax levered equity-NPV-zero price); reference band test vs OECD-NEA/EPRI 2025 NOAK nuclear.",
        "citations": {"oecd_nea_epri_2025": OECD_NEA_EPRI_2025,
                      "note": "Construction/IDC scheduling: use finance.build_cashflow for explicit construction-period modelling; here debt is drawn at t=0."},
        "trace": {"debt_usd": round(debt0, 2), "equity_usd": round(capex_total - debt0, 2),
                  "dep_annual_usd": round(dep_annual, 2),
                  "assumptions": {"tax_rate": tax_rate, "debt_fraction": debt_fraction, "debt_rate": debt_rate,
                                  "debt_tenor_years": debt_tenor_years, "cost_escalation": cost_escalation,
                                  "revenue_escalation": revenue_escalation, "discount_rate_equity": discount_rate,
                                  "loss_carryforward": "indefinite (generic assumption)"}},
        "warnings": (["construction_years>0 supplied but bankable LCOE draws debt at t=0; use finance.build_cashflow for IDC-accurate appraisal."] if construction_years else []),
    }


def capacity_value_mwh(capacity_credit: Any, capacity_price_kw_yr: Any, cf: Any) -> float:
    if not (0 < cf <= 1):
        raise ValueError("capacity factor must be in (0,1]")
    return float(capacity_credit * capacity_price_kw_yr / (cf * 8760.0 / 1000.0))


def valcoe(lcoe_value: Any, *, energy_value_x: Any, energy_value_system: Any, capacity_credit_x: Any, capacity_credit_system: Any,
           capacity_price_kw_yr: Any, cf: Any, flexibility_x: Any=None, flexibility_system: Any=None,
           flexibility_value_x_usd_mwh: Any=None, flexibility_value_system_usd_mwh: Any=None,
           renewable_share: Any=0.3, peaking_capex_kw: Any=800.0, peaking_life: Any=25, discount_rate: Any=0.07) -> dict[str, Any]:
    """IEA VALCOE structure: LCOE + (E_sys−E_x) + (C_sys−C_x) + (F_sys−F_x).

    If absolute flexibility values (USD/MWh from a system study) are supplied
    both flexibility terms are used directly (``iea_valcoe_from_system_values``).
    Otherwise the legacy peaking-plant proxy is applied and flagged
    ``indicative_heuristic`` — no standards claim is made for that component.
    Legacy fraction inputs ``flexibility_x/flexibility_system`` are accepted
    for backwards compatibility but treated as the heuristic path.
    """
    cap_x = capacity_value_mwh(capacity_credit_x, capacity_price_kw_yr, cf)
    cap_sys = capacity_value_mwh(capacity_credit_system, capacity_price_kw_yr, cf)
    warnings: list[str] = []
    if flexibility_value_x_usd_mwh is not None and flexibility_value_system_usd_mwh is not None:
        flex_x = float(flexibility_value_x_usd_mwh)
        flex_sys = float(flexibility_value_system_usd_mwh)
        method = "iea_valcoe_from_system_values"
        standards_claim = "IEA VALCOE (Projected Costs of Generating Electricity): energy + capacity + flexibility value adjustments vs system average."
    else:
        fx = 0.0 if flexibility_x is None else float(flexibility_x)
        fs = 0.0 if flexibility_system is None else float(flexibility_system)
        flex_base = renewable_share * crf(discount_rate, peaking_life) * peaking_capex_kw / (0.15 * 8.76)
        flex_x, flex_sys = fx * flex_base, fs * flex_base
        method = "indicative_heuristic"
        standards_claim = None
        warnings.append("Flexibility adjustment uses the legacy peaking-plant proxy (no system dispatch values supplied): "
                        "treat the flexibility component as an indicative heuristic, not an IEA VALCOE flexibility value. "
                        "Supply flexibility_value_x_usd_mwh / flexibility_value_system_usd_mwh from a system study for the standards-based path.")
    adj_e, adj_c, adj_f = energy_value_system - energy_value_x, cap_sys - cap_x, flex_sys - flex_x
    return {"lcoe_usd_mwh": lcoe_value, "energy_adjustment": adj_e, "capacity_adjustment": adj_c,
            "flexibility_adjustment": adj_f, "valcoe_usd_mwh": lcoe_value + adj_e + adj_c + adj_f,
            "capacity_value_x_usd_mwh": cap_x, "flexibility_value_x_usd_mwh": flex_x,
            "flexibility_value_system_usd_mwh": flex_sys,
            "method": method, "label": "VALCOE" if method != "indicative_heuristic" else "VALCOE (indicative heuristic — flexibility proxy)",
            "standards_claim": standards_claim, "warnings": warnings,
            "citations": {"iea_valcoe": "IEA/OECD-NEA, Projected Costs of Generating Electricity (VALCOE methodology): https://www.iea.org/reports/projected-costs-of-generating-electricity-2020"}}


def firm_lcoe(base_lcoe_value: Any, *, storage_capex_kw: Any=0.0, storage_life: Any=15, overbuild_factor: Any=1.0,
              complementarity_discount: Any=0.0, discount_rate: Any=0.07, cf: Any=0.2,
              firm_energy_mwh_yr: Any=None, base_generation_mwh_yr: Any=None, residual_deficit_mwh_yr: Any=None,
              storage_capex_kwh: Any=None, storage_duration_h: Any=4.0, storage_cycles_per_year: Any=250.0,
              round_trip_efficiency: Any=0.85, charging_price_mwh: Any=None) -> dict[str, Any]:
    """Firm LCOE. With firming inputs, a simplified annual-energy firming model:
    storage energy capacity is sized to cycle the residual deficit energy
    (``residual_deficit_mwh_yr``) at ``storage_cycles_per_year``; storage CAPEX
    (per-kWh and/or per-kW power) is annualised with CRF and charging energy
    (deficit/RTE) is priced. This is an energy-balance model, **not** a
    chronological dispatch optimisation — labeled as such. Without firming
    inputs the legacy adder is returned as ``indicative_heuristic``.
    """
    if not (0 < round_trip_efficiency <= 1):
        raise ValueError("round_trip_efficiency must be in (0,1]")
    if firm_energy_mwh_yr is not None and residual_deficit_mwh_yr is not None and (storage_capex_kwh or storage_capex_kw):
        firm_e = float(firm_energy_mwh_yr)
        base_gen = float(base_generation_mwh_yr) if base_generation_mwh_yr is not None else firm_e
        deficit = float(residual_deficit_mwh_yr)
        if firm_e <= 0 or deficit < 0 or storage_cycles_per_year <= 0 or storage_duration_h <= 0:
            raise ValueError("firm_energy_mwh_yr must be > 0, residual_deficit_mwh_yr >= 0, storage_cycles_per_year and storage_duration_h must be > 0.")
        e_kwh = deficit * 1000.0 / storage_cycles_per_year
        p_kw = e_kwh / storage_duration_h
        capex_storage = (float(storage_capex_kwh or 0.0) * e_kwh) + (float(storage_capex_kw or 0.0) * p_kw)
        ann_storage = crf(discount_rate, storage_life) * capex_storage
        charge_price = float(charging_price_mwh) if charging_price_mwh is not None else float(base_lcoe_value)
        charging_energy = deficit / round_trip_efficiency if round_trip_efficiency > 0 else 0.0
        charging_cost = charging_energy * charge_price
        base_cost = float(base_lcoe_value) * base_gen
        firm = (base_cost + ann_storage + charging_cost) / firm_e if firm_e else float("nan")
        return {"base_lcoe_usd_mwh": base_lcoe_value, "firm_lcoe_usd_mwh": firm, "method": "simplified_firming_model",
                "label": "Firm LCOE (simplified annual-energy firming model — not chronological dispatch optimisation)",
                "base_cost_usd_yr": base_cost, "storage_capex_usd": capex_storage,
                "storage_energy_kwh": e_kwh, "storage_power_kw": p_kw,
                "annualised_storage_usd_yr": ann_storage, "charging_energy_mwh_yr": charging_energy,
                "charging_cost_usd_yr": charging_cost, "firm_energy_mwh_yr": firm_e,
                "residual_deficit_mwh_yr": deficit, "standards_claim": None,
                "warnings": ["Annual-energy-balance firming model: storage is sized by cycles/duration and charged at the assumed price; "
                             "a chronological dispatch model with a reliability constraint (LOLP/LOLE) is required for bankable firm-capacity certification."]}
    adder = 0.0
    if storage_capex_kw > 0:
        adder = crf(discount_rate, storage_life) * storage_capex_kw / (cf * 8.76)
    over = (overbuild_factor - 1.0) * base_lcoe_value
    benefit = complementarity_discount * base_lcoe_value
    return {"base_lcoe_usd_mwh": base_lcoe_value, "storage_adder_usd_mwh": adder, "overbuild_adder_usd_mwh": over,
            "complementarity_benefit_usd_mwh": benefit, "firm_lcoe_usd_mwh": base_lcoe_value + adder + over - benefit,
            "method": "indicative_heuristic",
            "label": "Firm LCOE (indicative heuristic — adder model, no firming optimisation)",
            "standards_claim": None,
            "warnings": ["Legacy adder heuristic: no storage dispatch, overbuild optimisation or reliability constraint is modelled. "
                         "Supply firm_energy_mwh_yr/residual_deficit_mwh_yr/storage_capex_kwh for the simplified firming model."]}


def lcos(*, capex_kwh: Any, fom_kwh_yr: Any=2.0, cycles_per_year: Any=300, depth_of_discharge: Any=0.9, round_trip_efficiency: Any=0.88,
         charging_price_mwh: Any=40.0, life: Any=15, discount_rate: Any=0.07, var_om_mwh: Any=1.0, augmentation_kwh_yr: Any=0.0,
         degradation_pct_yr: Any=0.0, replacement_year: Any=None, replacement_cost_usd_kwh: Any=0.0) -> dict[str, Any]:
    """LCOS (USD/MWh discharged), discounted formulation:
    PV(all costs per kWh of capacity) / PV(discharged energy per kWh), with
    annual throughput degradation, an optional full replacement battery in
    ``replacement_year`` (cost ``replacement_cost_usd_kwh`` per kWh) and
    augmentation/fixed O&M per kWh-year. Reduces to the previous annuity
    formula when degradation=0 and no replacement is specified.
    ``augmentation_kwh_yr`` is interpreted as USD per kWh-capacity per year
    (legacy parameter name retained for API compatibility).
    """
    if capex_kwh < 0:
        raise ValueError("capex_kwh must be >= 0")
    if cycles_per_year <= 0:
        raise ValueError("cycles_per_year must be > 0")
    if not (0 < depth_of_discharge <= 1):
        raise ValueError("depth_of_discharge must be in (0,1]")
    if not (0 < round_trip_efficiency <= 1):
        raise ValueError("round_trip_efficiency must be in (0,1]")
    if int(life) < 1:
        raise ValueError("life must be >= 1")
    if discount_rate <= -1:
        raise ValueError("discount_rate must be > -1")
    if not (0 <= degradation_pct_yr < 1):
        raise ValueError("degradation_pct_yr must be in [0,1)")
    if replacement_year is not None and not (1 <= int(replacement_year) <= int(life)):
        raise ValueError("replacement_year must be within [1, life]")
    life_i = int(life)
    pv_costs = float(capex_kwh)
    pv_energy = 0.0
    for y in range(1, life_i + 1):
        df = 1.0 / (1 + discount_rate) ** y
        discharged = cycles_per_year * depth_of_discharge / 1000.0 * (1 - degradation_pct_yr) ** (y - 1)  # MWh/kWh/yr
        pv_energy += discharged * df
        pv_costs += df * ((fom_kwh_yr + augmentation_kwh_yr) + discharged * (charging_price_mwh / round_trip_efficiency + var_om_mwh))
        if replacement_year is not None and y == int(replacement_year):
            pv_costs += df * float(replacement_cost_usd_kwh)
    lcos_v = pv_costs / pv_energy if pv_energy else float("inf")
    discharged0 = cycles_per_year * depth_of_discharge / 1000.0
    annual_fixed = crf(discount_rate, life_i) * capex_kwh + fom_kwh_yr + augmentation_kwh_yr
    fixed_mwh = annual_fixed / discharged0 if discharged0 else float("inf")
    return {"lcos_usd_mwh": lcos_v, "fixed_usd_mwh": (fixed_mwh if degradation_pct_yr == 0 and replacement_year is None else lcos_v - charging_price_mwh / round_trip_efficiency - var_om_mwh),
            "charging_usd_mwh": charging_price_mwh / round_trip_efficiency,
            "annual_discharged_mwh_per_kwh": discharged0,
            "pv_costs_usd_per_kwh": pv_costs, "pv_discharged_mwh_per_kwh": pv_energy,
            "degradation_pct_yr": degradation_pct_yr,
            "replacement": ({"year": int(replacement_year), "cost_usd_kwh": float(replacement_cost_usd_kwh)} if replacement_year is not None else None),
            "method": "discounted_pv_costs_over_pv_discharged_energy",
            "label": "LCOS (discounted, with degradation & replacement schedule)"}
