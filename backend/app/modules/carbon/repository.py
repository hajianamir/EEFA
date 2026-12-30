"""Carbon methodology registry access (Phase-A enforcement split, N5/D16):
loads docs/carbon/methodologies.yaml (the versioned registry) and exposes
the CCP-approved view derived from it. No methodology data is hardcoded.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any

_REGISTRY_PATH = Path(__file__).resolve().parents[4] / "docs" / "carbon" / "methodologies.yaml"
_REGISTRY_CACHE: dict[str, Any] | None = None


def _load_registry() -> dict[str, Any]:
    global _REGISTRY_CACHE
    if _REGISTRY_CACHE is not None:
        return _REGISTRY_CACHE
    try:
        import yaml  # local import: PyYAML is a backend dependency
        with open(_REGISTRY_PATH, encoding="utf-8") as fh:
            _REGISTRY_CACHE = yaml.safe_load(fh) or {}
    except Exception:
        _REGISTRY_CACHE = {"registry_version": "unavailable", "uncertainty_deduction_cap_pct": 30, "methodologies": []}
    return _REGISTRY_CACHE


def methodology_registry() -> list[dict[str, Any]]:
    return list(_load_registry().get("methodologies") or [])


def _methodology_record(methodology: str) -> Any:
    for rec in methodology_registry():
        if rec.get("methodology_id") == methodology:
            return rec
    return None


# Backwards-compatible view (id -> display label) derived from the registry file.
CCP_APPROVED_METHODOLOGIES = {
    rec["methodology_id"]: f"{rec['name']} ({rec.get('approval_body', 'ICVCM CCP')})"
    for rec in methodology_registry() if rec.get("ccp_listed")
}
