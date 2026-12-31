#!/usr/bin/env python3
"""EEFA machine-verifiable compliance gate (remediation D31, DoD section 8).

Runs every check that can be verified mechanically and exits 0 only if all
pass. Run from anywhere with the project venv selected:

    .venv/bin/python scripts/check_compliance.py [--skip-frontend-build] [--skip-gates]

Checks: D29 assumptions-registry schema+parity, carbon registry, single
version truth (D22), BLOCKERS empty (D33), milestone docs, mandated frontend
stack present / Recharts absent (D23), backend Phase-B deps (D18), live API
probe via TestClient (health whitelist, JWT required, error envelope —
D19/D20), and the section-7 quality gates: pytest+coverage (D32), ruff,
mypy --strict (core + calculation modules), bandit, pip-audit (one
documented no-fix exception), npm audit + typecheck + production build,
import-linter contracts. Every FAIL prints the evidence needed to fix it;
nothing is silently skipped (skips require explicit CLI flags).
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BACKEND = REPO / "backend"
FRONTEND = REPO / "frontend"
PY = sys.executable

RESULTS: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))
    mark = "PASS" if ok else "FAIL"
    line = f"[{mark}] {name}"
    if detail:
        line += f" — {detail}"
    print(line, flush=True)


def run(cmd, cwd=None, timeout=600, env=None):
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    return subprocess.run(cmd, cwd=cwd or REPO, capture_output=True, text=True,
                          timeout=timeout, env=full_env)


def check_assumptions_registry() -> None:
    try:
        import yaml
        import jsonschema
    except ImportError as ex:
        record("D29 assumptions registry available", False, f"missing module {ex} (run with .venv python)")
        return
    reg_path = REPO / "docs" / "assumptions" / "assumptions.yaml"
    schema_path = REPO / "docs" / "assumptions" / "assumptions.schema.json"
    if not reg_path.exists() or not schema_path.exists():
        record("D29 assumptions registry exists", False, "docs/assumptions/assumptions.yaml|schema missing")
        return
    doc = yaml.safe_load(reg_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    try:
        jsonschema.validate(doc, schema)
        record("D29 assumptions registry schema-valid", True, f"{len(doc['technologies'])} technologies")
    except Exception as ex:
        record("D29 assumptions registry schema-valid", False, str(ex)[:300])
        return
    # parity with code registries
    sys.path.insert(0, str(BACKEND))
    try:
        from app.modules.assumptions import TECHNOLOGIES, ASSUMPTION_VERSION
        from app.modules.levelized.formulas.lcoex import _SZARGUT, CHEMICAL_EXERGY_KWH_PER_KG
    except Exception as ex:
        record("D29 registry parity (import code)", False, f"{type(ex).__name__}: {ex}")
        return
    entries = {e["key"]: e for e in doc["technologies"]}
    ok = set(entries) == set(TECHNOLOGIES) and doc["version"] == ASSUMPTION_VERSION
    field_map = {"capex_kw": "capex_kw", "fixed_om_kw": "fixed_om_kw", "var_om_mwh": "var_om_mwh",
                 "fuel_mwh": "fuel_mwh", "capacity_factor": "cf", "life_years": "life",
                 "capacity_credit": "capacity_credit", "flexibility": "flexibility",
                 "emission_t_mwh": "emission_t_mwh", "water_m3_mwh": "water_m3_mwh", "gwp_kg_mwh": "gwp_kg_mwh"}
    drift = []
    if ok:
        for key, entry in entries.items():
            for rf, cf in field_map.items():
                if entry["values"][rf] != TECHNOLOGIES[key][cf]:
                    drift.append(f"{key}.{rf}")
        subs = doc["global_constants"]["chemical_exergy_szargut_model_ii"]["substances"]
        if set(subs) != set(_SZARGUT):
            drift.append("szargut-substances")
        else:
            for name, (kj, molar) in _SZARGUT.items():
                if subs[name]["chemical_exergy_kj_per_kmol"] != kj or \
                   abs(subs[name]["chemical_exergy_kwh_per_kg"] - CHEMICAL_EXERGY_KWH_PER_KG[name]) > 1e-9:
                    drift.append(f"szargut.{name}")
    record("D29 registry parity with code (techs + Szargut exergy)", ok and not drift,
           f"drift: {drift}" if drift else "no drift")


def check_carbon_registry() -> None:
    try:
        import yaml
        import jsonschema
    except ImportError:
        record("D15 carbon registry", False, "yaml/jsonschema unavailable")
        return
    reg = REPO / "docs" / "carbon" / "methodologies.yaml"
    schema_p = REPO / "docs" / "carbon" / "methodologies.schema.json"
    doc = yaml.safe_load(reg.read_text(encoding="utf-8"))
    schema = json.loads(schema_p.read_text(encoding="utf-8"))
    try:
        jsonschema.validate(doc, schema)
        record("D15 carbon registry schema-valid", True, f"{len(doc['methodologies'])} methodologies")
    except Exception as ex:
        record("D15 carbon registry schema-valid", False, str(ex)[:300])


def check_version_truth() -> None:
    pyproj = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))
    v_py = pyproj["project"]["version"]
    v_fe = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))["version"]
    record("D22 single version truth (pyproject == frontend)", v_py == v_fe, f"backend={v_py} frontend={v_fe}")


def check_blockers() -> None:
    path = REPO / "docs" / "BLOCKERS.md"
    if not path.exists():
        record("D33 BLOCKERS.md present and empty of open items", False, "file missing")
        return
    text = path.read_text(encoding="utf-8")
    open_items = [ln.strip() for ln in text.splitlines()
                  if ln.strip().startswith("- [ ]") or ln.strip().upper().startswith("OPEN")]
    record("D33 BLOCKERS.md present and empty of open items", not open_items,
           f"open items: {open_items}" if open_items else "no open items")


def _defined_test_names() -> tuple[set[str], set[str]]:
    """All defined test function names + test file stems under backend/."""
    names: set[str] = set()
    files: set[str] = set()
    for base in (BACKEND / "tests", BACKEND / "app" / "modules"):
        for path in base.rglob("test_*.py"):
            files.add(path.stem)
            try:
                tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                    names.add(node.name)
    return names, files


def compliance_report_refs(text: str) -> list[str]:
    """D32: every `test_*` token referenced in COMPLIANCE_REPORT.md must resolve.

    Tokens ending in ``_`` are treated as glob prefixes (e.g. ``test_d1_*``);
    tokens matching a test file stem are file references; all other tokens
    must be defined test functions. Returns the unresolved tokens.
    """
    names, files = _defined_test_names()
    missing: list[str] = []
    for tok in sorted(set(re.findall(r"\b(test_[A-Za-z0-9_]+)", text))):
        if tok.endswith("_"):
            if not any(n.startswith(tok) for n in names):
                missing.append(tok)
        elif tok in files:
            continue
        elif tok not in names:
            missing.append(tok)
    return missing


def check_compliance_report_refs() -> None:
    path = REPO / "docs" / "COMPLIANCE_REPORT.md"
    if not path.exists():
        record("D32 COMPLIANCE_REPORT test refs resolve", False, "docs/COMPLIANCE_REPORT.md missing")
        return
    missing = compliance_report_refs(path.read_text(encoding="utf-8"))
    record("D32 COMPLIANCE_REPORT test refs resolve", not missing,
           f"phantom refs: {missing}" if missing else "")


def check_changelog_hashes() -> None:
    """N7: every Enforcement-programme CHANGELOG section carries a commit hash."""
    text = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    sections = re.split(r"(?m)^## ", text)
    bad = []
    for sec in sections:
        if sec.startswith("Enforcement programme"):
            title = sec.splitlines()[0]
            if not re.search(r"\b[0-9a-f]{7,40}\b", sec):
                bad.append(title)
    record("N7 CHANGELOG enforcement sections carry commit hashes", not bad,
           f"missing hash: {bad}" if bad else "")


def check_milestones() -> None:
    names = ["phase-a-financial-core", "phase-b-backend-hardening",
             "phase-c-frontend-rebuild", "phase-d-standards-compliance", "phase-e-verification",
             "phase-A", "phase-B", "phase-C"]
    missing = [n for n in names if not (REPO / "docs" / "milestones" / f"{n}.md").exists()]
    record("Milestone docs present (A-E + enforcement)", not missing, f"missing: {missing}" if missing else "all milestone docs present")


def check_claims_matrix() -> None:
    path = REPO / "docs" / "STANDARDS_CLAIMS_MATRIX.md"
    if not path.exists():
        record("D30 claims matrix present", False, "docs/STANDARDS_CLAIMS_MATRIX.md missing")
        return
    text = path.read_text(encoding="utf-8")
    ok = all(k in text for k in ("LABELED-HEURISTIC", "SIMULATION", "STD-IMPL"))
    record("D30 claims matrix present with evidence classes", ok)


def check_frontend_stack() -> None:
    pkg = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    required = ["tailwindcss", "@tailwindcss/postcss", "@radix-ui/react-select", "@radix-ui/react-switch",
                "@radix-ui/react-tabs", "@radix-ui/react-label", "@radix-ui/react-slot",
                "@tanstack/react-query", "@tanstack/react-table", "react-hook-form", "eslint",
                "eslint-config-next", "prettier", "vitest",
                "@hookform/resolvers", "zod", "plotly.js-dist-min", "react-plotly.js", "lucide-react"]
    missing = [d for d in required if d not in deps]
    record("D23 mandated frontend stack installed", not missing, f"missing: {missing}" if missing else "")
    record("D23 Recharts removed from dependencies", "recharts" not in deps)
    hits = []
    for sub in ("app", "lib", "components"):
        for f in (FRONTEND / sub).rglob("*"):
            if f.suffix in (".ts", ".tsx") and "recharts" in f.read_text(encoding="utf-8", errors="ignore"):
                hits.append(str(f.relative_to(REPO)))
    record("D23 no recharts imports in frontend sources", not hits, f"hits: {hits}" if hits else "")
    record("D23 Tailwind/PostCSS + Playwright configs present",
           (FRONTEND / "postcss.config.mjs").exists() and (FRONTEND / "playwright.config.ts").exists()
           and "tailwindcss" in (FRONTEND / "app" / "globals.css").read_text(encoding="utf-8"))


def check_backend_deps() -> None:
    pyproj = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))
    deps = " ".join(pyproj["project"]["dependencies"]).lower()
    required = ["sqlalchemy", "alembic", "psycopg", "pyjwt", "pydantic-settings", "typer", "fastapi"]
    missing = [d for d in required if d not in deps]
    record("D18 Phase-B backend dependencies declared", not missing, f"missing: {missing}" if missing else "")


def check_api_probe() -> None:
    """Live-contract probe via TestClient against a throwaway database."""
    tmpdb = tempfile.mktemp(suffix=".db")
    env = {"EEFA_DB": tmpdb, "EEFA_OUTBOX_WORKER": "0",
           "EEFA_JWT_SECRET": "check-compliance-probe-secret-0123456789"}
    code = (
        "import json\n"
        "from fastapi.testclient import TestClient\n"
        "from app.main import app\n"
        "c = TestClient(app)\n"
        "h = c.get('/api/v1/health')\n"
        "assert h.status_code == 200, h.text\n"
        "print('VERSION:' + h.json()['version'])\n"
        "r = c.post('/api/lcoe', json={'payload': {'technology': 'solar_pv'}})\n"
        "assert r.status_code == 401, r.status_code\n"
        "bad = c.post('/api/v1/auth/login', json={'username': 'analyst', 'password': 'nope'})\n"
        "assert bad.status_code == 401, bad.status_code\n"
        "ok = c.post('/api/v1/auth/login', json={'username': 'analyst', 'password': 'analyst123'})\n"
        "assert ok.status_code == 200, ok.text\n"
        "tok = ok.json()['access_token']\n"
        "auth = {'Authorization': 'Bearer ' + tok}\n"
        "me = c.get('/api/v1/me', headers=auth)\n"
        "assert me.status_code == 200 and me.json()['role'] == 'analyst', me.text\n"
        "nf = c.get('/api/v1/levelized/nope', headers=auth)\n"
        "body = nf.json()\n"
        "assert nf.status_code == 404 and body['error']['code'] == 'not_found', body\n"
        "assert body['detail'] == body['error']['message'] and body['error']['request_id'], body\n"
        "print('PROBE-OK')\n"
    )
    r = run([PY, "-c", code], cwd=BACKEND, timeout=300, env=env)
    version_line = next((ln for ln in r.stdout.splitlines() if ln.startswith("VERSION:")), "")
    pyproj = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))
    expected = pyproj["project"]["version"]
    ok = r.returncode == 0 and "PROBE-OK" in r.stdout and version_line == f"VERSION:{expected}"
    detail = (r.stderr.strip().splitlines() or [""])[-1][:300] if not ok else f"health version {expected}, 401 unauth, envelope ok"
    record("API probe (D19 JWT + D20 envelope + D22 version)", ok, detail)


def gate(name: str, cmd, cwd=None, timeout=900, env=None, expect_stdout_contains: str | None = None):
    try:
        r = run(cmd, cwd=cwd, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        record(name, False, f"timeout after {timeout}s")
        return
    ok = r.returncode == 0
    if expect_stdout_contains:
        ok = ok and expect_stdout_contains in (r.stdout + r.stderr)
    tail = (r.stdout + r.stderr).strip().splitlines()
    detail = tail[-1][:200] if tail and not ok else ""
    record(name, ok, detail)


# Documented pip-audit exception: pillow CVE-2026-137940 has no fixed release
# in the package index as of 2026-12-30 (13.0.0 is latest). Pillow is only
# reached transitively via reportlab for internally generated report images;
# EEFA never parses untrusted images. Re-check on every run: if a fixed
# pillow appears, this exception will (and must) be removed by upgrading.
PIP_AUDIT_EXCEPTIONS = {("pillow", "CVE-2026-137940")}


def check_pip_audit() -> None:
    r = run([PY, "-m", "pip_audit", "--format", "json"], timeout=600)
    try:
        data = json.loads(r.stdout)
    except Exception:
        record("D32 pip-audit", False, "could not parse pip-audit JSON output")
        return
    found, excepted = [], []
    for dep in data.get("dependencies", []):
        for vuln in dep.get("vulns", []):
            key = (dep["name"].lower(), vuln["id"])
            (excepted if key in PIP_AUDIT_EXCEPTIONS else found).append(f"{dep['name']} {vuln['id']}")
    if excepted:
        print(f"       [EXCEPTION] documented no-fix vulnerabilities waived: {sorted(set(excepted))}")
    record("D32 pip-audit (0 unfixed vulnerabilities)", not found,
           f"unexcepted: {sorted(set(found))}" if found else "clean (modulo documented exception above)")


def main() -> int:
    args = set(sys.argv[1:])
    skip_build = "--skip-frontend-build" in args
    skip_gates = "--skip-gates" in args
    print("EEFA compliance gate (D31) — repo:", REPO, flush=True)

    check_assumptions_registry()
    check_carbon_registry()
    check_version_truth()
    check_blockers()
    check_milestones()
    check_claims_matrix()
    check_compliance_report_refs()
    check_changelog_hashes()
    check_frontend_stack()
    check_backend_deps()
    check_api_probe()

    if not skip_gates:
        cov_json = REPO / "logs" / ".coverage-bar.json"
        gate("D32 pytest + coverage>=70 (pyproject fail_under)",
             [PY, "-m", "pytest", "backend/tests", "backend/app/modules/finance/tests",
             "backend/app/modules/valuation/tests", "backend/app/modules/carbon/tests",
             "backend/app/modules/risk/tests", "-q", "--cov=backend/app", "--cov-branch",
             "--cov-report=term", f"--cov-report=json:{cov_json}"])
        gate("F6 coverage bar >=85% lines / >=75% branches (calc packages)",
             [PY, "scripts/check_coverage.py", "--json", str(cov_json)])
        gate("D32 ruff F/E9 clean", [PY, "-m", "ruff", "check", "backend/app", "backend/tests"])
        gate("D32 mypy --strict (core + calculation modules)",
             [PY, "-m", "mypy", "--strict", "app/core", "app/repositories.py", "app/outbox.py", "app/cli.py",
              "app/engine.py", "app/modules/finance", "app/modules/valuation", "app/modules/risk",
              "app/modules/carbon", "app/modules/savings", "app/routers", "app/main.py"], cwd=BACKEND)
        # -x */tests/*: per-package enforcement tests live inside app/ now; asserts
        # there are the point of tests (B101), not production-code findings.
        gate("D32 bandit (0 findings)", [PY, "-m", "bandit", "-r", "app", "-q", "-x", "*/tests/*"], cwd=BACKEND)
        check_pip_audit()
        lint_bin = Path(PY).parent / "lint-imports"
        gate("D32 import-linter contracts KEPT", [str(lint_bin)], cwd=BACKEND,
             expect_stdout_contains="0 broken")
        gate("D-wired check_wired.py (no dead modules)", [PY, "scripts/check_wired.py"])
    else:
        print("[SKIP] D32 quality gates (--skip-gates given)")

    gate("D32 npm typecheck (tsc --noEmit)", ["npm", "run", "typecheck"], cwd=FRONTEND, timeout=600)
    gate("Phase C npm lint (eslint, 0 errors)", ["npm", "run", "lint"], cwd=FRONTEND, timeout=900)
    gate("Phase C npm unit tests (vitest)", ["npm", "run", "test:unit"], cwd=FRONTEND, timeout=900)
    gate("Phase C prettier format check", ["npm", "run", "format:check"], cwd=FRONTEND, timeout=600)
    r = run(["npm", "audit", "--json"], cwd=FRONTEND, timeout=600)
    try:
        total = json.loads(r.stdout)["metadata"]["vulnerabilities"]["total"]
    except Exception:
        total = -1
    record("D32 npm audit (0 vulnerabilities)", total == 0, f"total={total}" if total >= 0 else "npm audit output unparsable")
    if not skip_build:
        gate("D32 frontend production build (next build)", ["npm", "run", "build"], cwd=FRONTEND, timeout=1200)
    else:
        print("[SKIP] frontend production build (--skip-frontend-build given)")

    failed = [n for n, ok, _ in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed.")
    if failed:
        print("FAILED CHECKS:")
        for n in failed:
            print(f"  - {n}")
        return 1
    print("COMPLIANCE GATE: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
