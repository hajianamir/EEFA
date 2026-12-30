"""Risk parameter resolution (Phase-A enforcement split, N5/D16):
resolve a sensitivity parameter's effective base value from inputs or
cited technology defaults — never silently 0 (D14).
"""
from __future__ import annotations
from typing import Any

from ..assumptions import TECHNOLOGIES


_TECH_DEFAULT_KEYS = {
    "capex_usd_kw": "capex_kw", "capacity_factor": "cf", "fixed_om_usd_kw_yr": "fixed_om_kw",
    "var_om_usd_mwh": "var_om_mwh", "fuel_usd_mwh": "fuel_mwh", "life_years": "life",
}


def _effective_base(base_inp: dict[str, Any], param: str) -> Any:
    """Resolve the effective base value of `param` or raise (never default to 0)."""
    if param in base_inp and base_inp[param] is not None:
        val = base_inp[param]
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError(f"Sensitivity parameter '{param}' must be numeric (got {type(val).__name__}: {val!r}).")
        return float(val)
    tech_key = base_inp.get("technology")
    if tech_key in TECHNOLOGIES and param in _TECH_DEFAULT_KEYS:
        td = TECHNOLOGIES[tech_key].get(_TECH_DEFAULT_KEYS[param])
        if td is not None:
            return float(td)
    raise ValueError(f"Sensitivity parameter '{param}' was not found in the inputs and has no technology default; "
                     "supply it explicitly in the base inputs (refusing to treat a missing parameter as 0).")
