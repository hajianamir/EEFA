#!/usr/bin/env python3
"""Per-package coverage bar (auditor Phase D / F6, DoD #5, full_strict).

Asserts that each calculation package under `backend/app/modules/` meets
>=85% lines and >=75% branches:
    finance, valuation, risk, carbon, carriers, levelized, savings
plus the platform layers (Phase D extension, user-approved):
    core (app/core/), routers (app/routers/), main (app/main.py)

Usage:
    python scripts/check_coverage.py [--json PATH]

Without --json, runs the backend pytest suite itself with branch coverage
and evaluates the resulting JSON. `evaluate(data)` is importable for tests:
it takes a coverage.py JSON report dict and returns the list of failures
(empty = bar met).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

PACKAGES = ("finance", "valuation", "risk", "carbon", "carriers", "levelized", "savings")
# Platform-layer buckets: bucket -> path predicate key in coverage JSON paths.
GROUPS = ("core", "routers", "main")
MIN_LINES = 85.0
MIN_BRANCHES = 75.0
REPO = Path(__file__).resolve().parent.parent
TESTPATHS = [
    "backend/tests",
    "backend/app/modules/finance/tests",
    "backend/app/modules/valuation/tests",
    "backend/app/modules/carbon/tests",
    "backend/app/modules/risk/tests",
]
PY = sys.executable


def _bucket(norm: str) -> str | None:
    """Map a coverage-JSON path to its bar bucket (None = not measured)."""
    if "/modules/" in norm:
        parts = norm.split("/modules/", 1)[1].split("/")
        pkg = parts[0]
        return pkg if pkg in PACKAGES and "tests" not in parts else None
    if "/tests/" in norm:
        return None
    if "/app/core/" in norm:
        return "core"
    if "/app/routers/" in norm:
        return "routers"
    if norm.endswith("/app/main.py"):
        return "main"
    return None


def evaluate(data: dict) -> list[str]:
    """Return failure strings for packages below the bar ([] = pass)."""
    agg: dict[str, list[int]] = {}
    for path, f in data.get("files", {}).items():
        norm = path.replace("\\", "/")
        pkg = _bucket(norm)
        if pkg is None:
            continue
        s = f["summary"]
        a = agg.setdefault(pkg, [0, 0, 0, 0])
        a[0] += int(s.get("covered_lines", 0))
        a[1] += int(s.get("num_statements", 0))
        a[2] += int(s.get("covered_branches", 0))
        a[3] += int(s.get("num_branches", 0))
    failures: list[str] = []
    for pkg in PACKAGES + GROUPS:
        cl, tl, cb, tb = agg.get(pkg, [0, 0, 0, 0])
        lp = 100.0 * cl / tl if tl else 100.0
        bp = 100.0 * cb / tb if tb else 100.0
        status = "OK" if lp >= MIN_LINES and bp >= MIN_BRANCHES else "FAIL"
        print(f"  {pkg:12} lines {lp:5.1f}% (>= {MIN_LINES:.0f})  branches {bp:5.1f}% (>= {MIN_BRANCHES:.0f})  [{status}]")
        if lp < MIN_LINES:
            failures.append(f"{pkg}: lines {lp:.1f}% < {MIN_LINES:.0f}%")
        if bp < MIN_BRANCHES:
            failures.append(f"{pkg}: branches {bp:.1f}% < {MIN_BRANCHES:.0f}%")
    return failures


def run_suite(report_path: Path) -> int:
    cmd = [PY, "-m", "pytest", *TESTPATHS, "-q", "--cov=backend/app", "--cov-branch",
           f"--cov-report=json:{report_path}"]
    print("running:", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=REPO).returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, default=None, help="existing coverage.py JSON report")
    args = parser.parse_args(argv)
    if args.json is not None:
        data = json.loads(args.json.read_text(encoding="utf-8"))
    else:
        with tempfile.TemporaryDirectory() as td:
            report = Path(td) / "coverage.json"
            rc = run_suite(report)
            if rc != 0:
                print(f"FAIL: pytest exited {rc}; coverage bar not evaluated")
                return 1
            data = json.loads(report.read_text(encoding="utf-8"))
    failures = evaluate(data)
    if failures:
        print("FAIL: coverage bar not met:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("PASS: all calculation packages + core/routers/main meet >=85% lines / >=75% branches")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
