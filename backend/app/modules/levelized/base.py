"""LevelizedMetricBase (Addendum B4): shared interface for the six specialized
levelized-cost metrics. Every result carries value + unit, boundary, trace,
citations, warnings, assumptions (for the report appendix), carbon_ready and
finance_ready blocks (B8.2 integration). Currency: USD (EEFA-wide convention;
spec examples in EUR map 1:1 in structure)."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any

def F(key: Any, label: Any, unit: Any, section: Any, default: Any, hint: Any="", source: Any="", mn: Any=None, mx: Any=None, step: Any=None, options: Any=None, alt_units: Any=None) -> Any:
    d = {"key": key, "label": label, "unit": unit, "section": section, "default": default, "hint": hint, "source": source}
    if mn is not None: d["min"] = mn
    if mx is not None: d["max"] = mx
    if step is not None: d["step"] = step
    if options is not None: d["options"] = options
    if alt_units is not None: d["alt_units"] = alt_units
    return d

FIN = [
    F("capex_usd", "CAPEX (total installed, overnight)", "USD", "financial", 1000000, "Includes equipment, installation, EPC/contingency as per boundary note.", "User cost estimate"),
    F("opex_fixed_usd_yr", "Fixed O&M (non-energy)", "USD/yr", "financial", 20000, "Maintenance, labour, insurance excluding priced energy/feedstock lines.", "User estimate"),
    F("discount_rate", "Discount rate (real unless stated)", "/yr", "financial", 0.07, "WACC / EN 17463 calculation rate.", "EN 17463", 0, 0.5, 0.01),
    F("lifetime_years", "Analysis lifetime", "years", "financial", 20, "", "", 1, 60, 1),
]

class LevelizedMetricBase(ABC):
    metric_id: str = ""
    display_name: str = ""
    output_unit: str = ""          # canonical, e.g. USD/kWh_th
    boundary_default: str = ""
    description: str = ""
    standards: list[str] = []
    icon: str = "◈"
    fields: list[dict[str, Any]] = []
    presets: dict[str, dict[str, Any]] = {}   # technology/pathway -> field defaults
    formula_notes: list[str] = []
    range_checks: list[dict[str, Any]] = []
    # name of the mandatory selector field (pathway/technology/source_type/output_type)
    selector_key: str = "pathway"

    @abstractmethod
    def compute(self, v: dict[str, Any]) -> dict[str, Any]:
        """Returns {value, trace, extras?, carbon_ready?, finance_ready?, lcoex_usd_per_kwh_ex?}."""

    def merged_values(self, v: dict[str, Any]) -> dict[str, Any]:
        sel = (v or {}).get(self.selector_key)
        out = {f["key"]: f.get("default") for f in self.fields}  # schema defaults
        if sel and sel in self.presets:
            out.update(self.presets[sel])  # pathway/technology presets override generic defaults
        out.update({k: val for k, val in (v or {}).items() if val is not None})  # explicit user values win
        return out

    def validate(self, v: dict[str, Any]) -> tuple[list[str], list[str]]:
        errors, warnings = [], []
        sel = v.get(self.selector_key)
        if not sel:
            opts = sorted(self.presets) or [f["default"] for f in self.fields if f["key"] == self.selector_key and f.get("options")]
            errors.append(f"{self.selector_key} is mandatory for {self.display_name}: select one of {opts}. Calculation blocked (B10).")
        elif self.presets and sel not in self.presets:
            errors.append(f"Unknown {self.selector_key} '{sel}' for {self.display_name}. Available: {sorted(self.presets)}")
        def num(k: Any) -> Any:
            x = v.get(k); return float(x) if isinstance(x, (int, float)) else None
        for k in ("discount_rate",):
            x = num(k)
            if x is not None and not (0 <= x <= 0.5): errors.append(f"{k} must be in [0, 0.5] (got {x}).")
        for k in ("efficiency_lhv", "efficiency_or_cop", "eta_ex", "capacity_factor", "recovery_ratio"):
            x = num(k)
            if x is not None and k != "efficiency_or_cop" and not (0 < x <= 1):
                errors.append(f"{k} must be in (0,1] (got {x}).")
        for chk in self.range_checks:
            x = num(chk["field"])
            if x is not None and not (chk["min"] <= x <= chk["max"]):
                warnings.append(f"{chk['field']}={x} outside published range [{chk['min']}, {chk['max']}] {chk.get('unit','')}: {chk['message']}")
        return errors, warnings

    def assumptions_block(self, v: dict[str, Any]) -> dict[str, Any]:
        out = {}
        for f in self.fields:
            out[f["key"]] = {"value": v.get(f["key"], f.get("default")), "unit": f.get("unit"),
                             "source": f.get("source", ""), "section": f.get("section", "")}
        return out

    def describe(self) -> dict[str, Any]:
        return {"metric_id": self.metric_id, "display_name": self.display_name, "icon": self.icon,
                "output_unit": self.output_unit, "boundary": self.boundary_default,
                "description": self.description, "standards": self.standards,
                "selector_key": self.selector_key, "fields": self.fields, "presets": self.presets,
                "formulas": self.formula_notes, "range_checks": self.range_checks}

    def run(self, values: dict[str, Any]) -> dict[str, Any]:
        raw = values or {}
        errors, warnings = self.validate(raw)
        if errors: raise ValueError("; ".join(errors))
        v = self.merged_values(raw)
        res = self.compute(v)
        value = float(res["value"])
        trace = res.get("trace") or {}
        exergy_factor = trace.get("exergy_factor")
        return {
            "metric_id": self.metric_id, "display_name": self.display_name,
            "value": round(value, 6), "unit": self.output_unit,
            "boundary": res.get("boundary", self.boundary_default),
            "selector": {self.selector_key: v.get(self.selector_key)},
            "trace": trace, "extras": res.get("extras") or {},
            "alternatives": res.get("alternatives") or {},
            "carbon_ready": res.get("carbon_ready") or {},
            "finance_ready": res.get("finance_ready") or {},
            "exergy_factor": exergy_factor,
            "lcoex_usd_per_kwh_ex": res.get("lcoex_usd_per_kwh_ex"),
            "warnings": warnings,
            "citations": {f["key"]: f.get("source", "") for f in self.fields if f.get("source")},
            "assumptions": self.assumptions_block(v),
            "formulas": self.formula_notes,
        }
