# EEFA claims matrix (remediation D30)

Every user-facing claim in the UI, API responses, reports and manuals maps to
exactly one of three evidence classes:

- **STD-IMPL** — a named standard/method is actually implemented in code
  (verified editions in `docs/STANDARDS.md` / `docs/assumptions/assumptions.yaml`).
- **LABELED-HEURISTIC** — a simplified method shown only with an on-screen /
  in-response disclaimer naming it heuristic or indicative.
- **SIMULATION** — explicitly labeled simulation; never presented as a real
  external system.

Anything not listed here must not be claimed. `scripts/check_compliance.py`
enforces the machine-checkable rows (labels present in responses, registry
parity, claim markers in UI text).

| # | Claim (where shown) | Class | Evidence |
|---|---|---|---|
| 1 | "LCOE (screening) — indicative, pre-tax, pre-financing" (`/api/lcoe`, `mode=screening`) | STD-IMPL (screening definition) | Discounted-cost/discounted-generation identity; inputs from IRENA RPGC 2024 / OECD-NEA-EPRI 2025 registry rows (D29 parity test) |
| 2 | "LCOE (bankable)" post-tax levered (`lcoe_bankable`) | STD-IMPL | Project-finance iteration (tax, sculpting-capable debt schedule); anchored to OECD-NEA/EPRI 2025 NOAK nuclear band 56–87 USD/MWh (computed 85.47 at reference inputs); reduces exactly to screening at tax=0/debt=0 (`test_d4_*`) |
| 3 | VALCOE / Firm-LCOE / LCOS `method=indicative_heuristic` when system values absent | LABELED-HEURISTIC | Response carries `method` + disclaimer; on-screen banners (Phase A). With supplied capture-price/capacity/flexibility values the standards-based forms are used (IEA VALCOE; task54 LCOS PV-cost/PV-discharge) |
| 4 | Technology defaults (14 technologies: CAPEX, CF, life, emissions…) | STD-IMPL | `docs/assumptions/assumptions.yaml` — every value cited (standard, edition, locator, retrieved 2026-12-30); marine = indicative (flagged in registry) |
| 5 | Carbon credit quantities per methodology | STD-IMPL (registry-driven) | `docs/carbon/methodologies.yaml` registry 2026.1 (`seed_unverified`, approval/validity null — never presented as approved); buffer/uncertainty caps per methodology with warnings; removals blocked without explicit `direct_measurement` |
| 6 | CBDC settlement states/lifecycle | SIMULATION | Response `simulation_label` ("CBDC settlement simulation (no real CBDC issued)"); state machine draft→validated→escrowed→settled→reconciled→audited modeled on BIS Genesis 2.0; atomic DvP in-model only |
| 7 | Levelized metrics LCOH-Heat/H₂, LCOF, LCOW, LCOA, LCOEx with units + boundaries | STD-IMPL | IEA SHC Task 54; IEA GHR; Kocher et al. EES 2026 (LCOEx); Szargut chemical exergy — mandatory selectors, output unit + boundary always displayed (Addendum B tests); H₂ exergy basis discrepancy documented, bases never mixed |
| 8 | Carrier savings (water/electricity/gas/heat/cooling/H₂/air/fuels) | STD-IMPL | Per-carrier driver modules; source type mandatory for water; emissions from kWh saved for water EI; driver-consistent finance lines (Addendum A tests) |
| 9 | Monte Carlo VaR95/CVaR95, min-DSCR distributions | STD-IMPL (definitions stated in responses) | Signed-loss convention documented in `risk.py` docstrings; seeded reproducible sampling (seed in trace); copula correlation; convergence diagnostics returned |
| 10 | Pro-forma IS/CF/BS "balances" | STD-IMPL | Three-statement model; balance-check == 0.0 every period asserted in tests incl. grant/ITC/monthly cases (Phase A D5) |
| 11 | "Role required" authorization (approve/report) | STD-IMPL (system behavior) | JWT claims only; header spoofing returns 403 (`test_role_header_spoofing_ignored`); unverified call → 401 |
| 12 | Version identity (UI footer, `/api/v1/health`, CLI) | STD-IMPL | Single truth: `backend/pyproject.toml`; frontend mirrors; `test_cli_version_matches_pyproject` |
| 13 | "WCAG 2.2 AA" (footer, help) | PARTIAL — implemented features, execution pending | Implemented (statically audited Phase E): skip link, focus-visible rings, labels/aria-describedby, chart `role="img"`+`aria-label` text alternatives, `aria-current`, ≥40px targets on nav/buttons/inputs/selects (switches meet WCAG 2.5.8's 24px AA minimum). Axe/Playwright spec exists (`frontend/tests/e2e.spec.ts`, strings verified against current UI in Phase E) but has **not executed**: sandbox egress blocks the Playwright browser CDN (verified: http=000) — claim stays downgraded here until CI evidence exists |
| 14 | Authentication provider (original brief mandated Clerk/Auth.js) | DEVIATION — mandate not implemented; tested substitute implemented | Formal deviation recorded in `docs/STANDARDS.md` (2026-12-30): self-issued JWT + PBKDF2 + RBAC (`backend/app/core/security.py`); no Clerk/Auth.js dependency exists and none must be claimed. Behavior evidence: `test_role_header_spoofing_ignored`, Phase B actor-invariant test (`test_d19_actor_header_spoof_not_in_audit`) |
| 14 | `start.bat` clean-machine bootstrap | PARTIAL — hardened statically, Windows execution pending | Phase E static audit found & fixed: missing `:refreshpath` subroutine (called after winget Node install), stale `requirements.lock` (pre-Phase-B — missing sqlalchemy/alembic/psycopg/pyjwt/typer; regenerated, 85 pins), Python ≥3.11 floor check added. Clean Win10/11 host execution still pending — cannot run on the Linux sandbox |
| 15 | "PostgreSQL primary" database | STD-IMPL (code path) | SQLAlchemy + Alembic; `postgres://`→`postgresql+psycopg://` normalization; SQLite fallback verified end-to-end in sandbox/tests; live PostgreSQL server not available in sandbox (driver installed; server-side run pending a PG host) |
| 16 | Outbox "reliable delivery" | STD-IMPL (system behavior) | Transactional outbox + dispatcher: idempotent subscribers, backoff, dead-letter surfaced in health; tested incl. forced-failure dead-letter path |
| 17 | Audit trail completeness | STD-IMPL (system behavior) | Every mutating endpoint emits audit+outbox in one transaction; secrets redacted; verified in Phase B tests |
| 18 | Assumption registry citations themselves | STD-IMPL (provenance) | Retrieved 2026-12-30 from primary publishers (IRENA, OECD-NEA/EPRI, IEA, Szargut/Kocher); T/SZFCC 013-2025 recorded as *pending verification* — never claimed anywhere in UI/API |

## Rules enforced by construction

1. No default parameter exists without a registry entry (D29 parity test fails
   CI otherwise for technology/global constants; calculation inputs are
   user-supplied and validated — missing required inputs are 422s with field
   errors, never silent defaults).
2. Heuristic methods always self-label in the API response (`mode` /
   `method` fields) — the UI banners are generated from these fields.
3. Simulation labels are embedded in responses (`simulation_label`), not
   only in documentation.
