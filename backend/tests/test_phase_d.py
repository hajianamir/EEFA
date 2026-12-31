"""Phase-D compliance tests (remediation D29-D33).

D29: structured assumptions registry (docs/assumptions/assumptions.yaml)
schema-validates and is in exact parity with the code registries — every
default in the engine maps to a cited value, and no value drifts silently.
Environment gates (D32/D31) are exercised by scripts/check_compliance.py;
this module covers the registry itself.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

import yaml

REPO = Path(__file__).resolve().parents[2]
REG_PATH = REPO / "docs" / "assumptions" / "assumptions.yaml"
SCHEMA_PATH = REPO / "docs" / "assumptions" / "assumptions.schema.json"


def _load():
    return yaml.safe_load(REG_PATH.read_text(encoding="utf-8"))


def test_d29_registry_validates_against_schema():
    import jsonschema

    doc = _load()
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(doc, schema)


def test_d29_registry_version_matches_code():
    from app.modules.assumptions import ASSUMPTION_VERSION

    assert _load()["version"] == ASSUMPTION_VERSION


def test_d29_registry_technology_parity_with_code():
    from app.modules.assumptions import TECHNOLOGIES

    doc = _load()
    entries = {e["key"]: e for e in doc["technologies"]}
    assert set(entries) == set(TECHNOLOGIES), "registry must cover exactly the code technologies"
    field_map = {
        "capex_kw": "capex_kw", "fixed_om_kw": "fixed_om_kw", "var_om_mwh": "var_om_mwh",
        "fuel_mwh": "fuel_mwh", "capacity_factor": "cf", "life_years": "life",
        "capacity_credit": "capacity_credit", "flexibility": "flexibility",
        "emission_t_mwh": "emission_t_mwh", "water_m3_mwh": "water_m3_mwh",
        "gwp_kg_mwh": "gwp_kg_mwh",
    }
    for key, entry in entries.items():
        code = TECHNOLOGIES[key]
        for reg_field, code_field in field_map.items():
            assert entry["values"][reg_field] == code[code_field], f"{key}.{reg_field} drifted from code"


def test_d29_every_entry_has_complete_citation():
    doc = _load()
    for entry in doc["technologies"]:
        cit = entry["citation"]
        for field in ("standard", "edition", "locator", "retrieved", "verification_status"):
            assert cit[field], f"{entry['key']} citation missing {field}"
        assert entry["name"]
    gc = doc["global_constants"]
    for section in ("hours_per_year", "reference_environment", "chemical_exergy_szargut_model_ii"):
        cit = gc[section]["citation"]
        assert all(cit[f] for f in ("standard", "edition", "locator")), section


def test_d29_szargut_exergy_parity_with_code():
    from app.modules.levelized.formulas.lcoex import _SZARGUT, CHEMICAL_EXERGY_KWH_PER_KG

    subs = _load()["global_constants"]["chemical_exergy_szargut_model_ii"]["substances"]
    assert set(subs) == set(_SZARGUT)
    for name, (kj_kmol, molar) in _SZARGUT.items():
        entry = subs[name]
        assert entry["chemical_exergy_kj_per_kmol"] == kj_kmol, name
        assert entry["molar_mass_kg_per_kmol"] == molar, name
        assert abs(entry["chemical_exergy_kwh_per_kg"] - CHEMICAL_EXERGY_KWH_PER_KG[name]) < 1e-9, name
    # documented anchors (Szargut Model II basis)
    assert abs(CHEMICAL_EXERGY_KWH_PER_KG["hydrogen"] - 32.532) < 0.01
    assert abs(CHEMICAL_EXERGY_KWH_PER_KG["methane"] - 14.40) < 0.01
    assert abs(CHEMICAL_EXERGY_KWH_PER_KG["ammonia"] - 5.511) < 0.01


def test_d29_reference_environment_matches_code_defaults():
    gc = _load()["global_constants"]["reference_environment"]
    assert gc["t0_k"] == 298.15
    assert gc["p0_bar"] == 1.01325
    # code defaults agree (levelized LCOEx schema default T0)
    import inspect

    from app.modules.levelized.formulas.lcoex import exergy_factor

    sig = inspect.signature(exergy_factor)
    assert sig.parameters["t0_k"].default == 298.15


def test_d29_carbon_registry_cross_reference_exists():
    doc = _load()
    assert "docs/carbon/methodologies.yaml" in doc["carbon_methodologies_ref"]
    assert (REPO / "docs" / "carbon" / "methodologies.yaml").exists()
