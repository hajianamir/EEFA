"""Carbon service (Phase-A enforcement split, N5/D16): carbon_credits with
ICVCM CCP guardrails resolved against the registry repository.
"""
from __future__ import annotations
from typing import Any

from .repository import CCP_APPROVED_METHODOLOGIES, _load_registry, _methodology_record


EEFA_DEFAULT_BUFFER_PCT = 5.0  # percent (converted to fraction at resolution; API buffer_pct is a fraction)


def carbon_credits(*, generation_mwh: Any, baseline_ef_t_mwh: Any, project_ef_t_mwh: Any=0.0, leakage_t: Any=0.0, additionality: Any=True,
                   uncertainty_pct: Any=0.0, buffer_pct: Any=None, methodology: Any="VMR0017", removal_type: Any="reduction",
                   direct_measurement: Any=None, removal_t: Any=0.0) -> dict[str, Any]:
    """Net creditable tCO2e (ICVCM CCP-aligned guardrails).

    ``direct_measurement`` must be explicit (True/False) — None is blocked for
    removal-type claims. ``buffer_pct=None`` resolves to the methodology's
    registry buffer, else the documented EEFA default of 5% with a warning.
    Uncertainty deductions are capped at the registry cap (default 30%)
    with a warning when exceeded.
    """
    from .schemas import CarbonCreditsInput  # local: boundary contract (see schemas.py)
    CarbonCreditsInput(generation_mwh=generation_mwh, baseline_ef_t_mwh=baseline_ef_t_mwh,
                       project_ef_t_mwh=project_ef_t_mwh, leakage_t=leakage_t, additionality=additionality,
                       uncertainty_pct=uncertainty_pct, buffer_pct=buffer_pct, methodology=methodology,
                       removal_type=removal_type, direct_measurement=direct_measurement, removal_t=removal_t)
    errors, warnings = [], []
    record = _methodology_record(methodology)
    ccp_approved = bool(record and record.get("ccp_listed"))
    if not ccp_approved:
        errors.append(f"Methodology '{methodology}' is not ICVCM CCP-approved (not in docs/carbon/methodologies.yaml). "
                      f"Approved: {sorted(CCP_APPROVED_METHODOLOGIES)}")
    if removal_type in ("daccu", "nature-based", "removal"):
        if direct_measurement is None:
            errors.append("direct_measurement must be explicitly set (True or False) for DACCU / nature-based / removal "
                          "methodologies; no default is assumed (Phase-A safety fix).")
        elif not direct_measurement:
            errors.append("Direct measurement is required for DACCU and nature-based removals (Verra/Gold Standard).")
    if not additionality:
        warnings.append("Additionality not demonstrated: credits would not be CCP-eligible.")
    # buffer resolution (methodology-specific where transcribed).
    # API convention (legacy, kept): buffer_pct is a FRACTION in [0,1]
    # (0.05 = 5%). The registry file stores percent; converted here.
    if buffer_pct is not None:
        eff_buffer = float(buffer_pct)
        if not (0.0 <= eff_buffer <= 1.0):
            raise ValueError("buffer_pct must be a fraction in [0,1] (e.g. 0.05 for 5%).")
        buffer_source = "user-supplied buffer_pct"
    elif record is not None and record.get("buffer_pct") is not None:
        eff_buffer = float(record["buffer_pct"]) / 100.0
        buffer_source = f"methodology registry buffer_pct for {methodology} (percent in registry file)"
    else:
        eff_buffer = EEFA_DEFAULT_BUFFER_PCT / 100.0
        buffer_source = "EEFA default 5% (no methodology-specific buffer transcribed in registry)"
        warnings.append(f"No methodology-specific buffer_pct in the registry for '{methodology}': applying the EEFA "
                        "default buffer of 5%. Cite the methodology's own buffer requirement in project documentation.")
    # uncertainty resolution (cap + warn outside published range)
    cap = None
    if record is not None and record.get("uncertainty_cap_pct") is not None:
        cap = float(record["uncertainty_cap_pct"])
    if cap is None:
        cap = float(_load_registry().get("uncertainty_deduction_cap_pct") or 30.0)
    unc_in = float(uncertainty_pct)
    if unc_in > cap:
        warnings.append(f"uncertainty_pct={unc_in} exceeds the published deduction cap of {cap}% for methodology "
                        f"'{methodology}'; deduction capped at {cap}% (warning recorded, not an error).")
    eff_unc = min(unc_in, cap)
    gross = generation_mwh * (baseline_ef_t_mwh - project_ef_t_mwh) - leakage_t + removal_t
    after_unc = gross * (1 - eff_unc / 100.0)
    net = after_unc * (1 - eff_buffer) if additionality else 0.0
    return {"gross_tco2e": gross, "net_credits_tco2e": max(0.0, net), "uncertainty_deduction_pct": eff_unc,
            "uncertainty_pct_supplied": unc_in, "uncertainty_cap_pct": cap,
            "buffer_pct": eff_buffer, "buffer_pct_percent": eff_buffer * 100.0, "buffer_source": buffer_source,
            "ccp_approved": ccp_approved, "additional": additionality,
            "errors": errors, "warnings": warnings, "methodology": methodology,
            "methodology_title": CCP_APPROVED_METHODOLOGIES.get(methodology),
            "methodology_record": record, "direct_measurement": direct_measurement,
            "registry_version": _load_registry().get("registry_version")}
