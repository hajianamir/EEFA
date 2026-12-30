# Contributing — adding a module

EEFA is a modular monolith. Every module is a function family in `backend/app/engine.py`
(or a new file under `backend/app/modules/`) with a documented public API, tests in
`backend/tests/`, and a Help Center article in `frontend/lib/help.ts`.

## Recipe

1. **Engine**: add pure functions with explicit units in parameter names
   (`capex_usd_kw`, `cf`), raising `ValueError` on invalid input. Cite the standard or
   paper in the docstring; never fabricate a citation.
2. **Registry**: if it is a technology, add a row to `TECHNOLOGIES` with a `source`
   string (publisher, year, value); bump `ASSUMPTION_VERSION`.
3. **API**: add a thin route in `backend/app/main.py` delegating to the engine; writes
   that change state must call `emit()` (outbox + audit, same transaction).
4. **Tests**: unit test with a hand-computed or published reference value (state the
   tolerance); API test via TestClient.
5. **Help**: add an article (purpose, inputs/units, formula, standards, worked example,
   limitations) and glossary terms.
6. **Run**: `.venv/bin/python -m pytest backend/tests -q` and `npm --prefix frontend run build`.

## Module template (stub)

```python
# backend/app/modules/my_module.py
"""My module — implements <standard, edition>. Public API: compute_x()."""
def compute_x(rate: float, years: int) -> float:
    if years <= 0: raise ValueError("years must be positive")
    return rate * years  # replace with cited formula
```
Register it in `main.py`, add `test_my_module.py`, add its Help article — no core changes needed.
