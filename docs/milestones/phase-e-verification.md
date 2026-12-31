# Phase E milestone — defensibility re-audit (2026-12-30)

Scope (approved `proceed_e`): re-verify every verdict in
`docs/VERIFICATION_REPORT.md` against current code; drive NOT FIXED and CLAIM
FALSE (open) to zero; clear `docs/BLOCKERS.md` (gate D33 → 29/29).

## Code fixes (failing-before → passing-after)

New suite `backend/tests/test_phase_e_enforcement.py`: **12 failed pre-fix →
15 passed post-fix**.

- **D10 boundary validation:** secondary calc endpoints (`/api/rov`,
  `/api/mcda`, `/api/portfolio`, `/api/forecast`, `/api/narrative`,
  `/api/environmental`, `/api/climate`, `/api/dispatch`) returned unhandled
  HTTP 500 (KeyError/TypeError) on payloads missing required keys. Added
  `_require()` guards in `routers/calc.py` (+ TypeError→422 adapters for the
  kwargs-forwarding endpoints): missing keys and unknown kwargs now return
  the 422 validation envelope. Valid payloads still 200 (pinned by test).
- **D33 dead code:**
  - `modules/rov.py`: removed dead `... if False else ...` conditional in
    chance-node EV (the untaken branch was never evaluated; semantics pinned
    by `test_rov_chance_ev_semantics_pinned`).
  - `modules/finance/service.py`: removed the `_last_draws_by`
    try/except NameError band-aid (`# noqa: F821`) — the debt loop
    (`range(8)`) always assigns `draws_by`/`fees_by`; direct assignment now.
  - `proj_cfs`: placeholder-`0.0` pass + overwrite replaced by a single-pass
    build (identical values; construction-period t=0 seed retained).
- Goldens unchanged: NPV 4444961.09, minDSCR 2.1580460687691394, balance 0.0.

## Re-audit results

Final dispositions are tabulated in `docs/VERIFICATION_REPORT.md`
("Phase E re-verification — final dispositions"):

- **NOT FIXED: 0** (N5 fixed by Phase A module packages).
- **CLAIM FALSE (open): 0** — N1/N3 and the §2.1 audit claims confirmed false
  against current code and closed without code change; N3 additionally has
  Windows CI execution evidence.
- **PARTIALLY FIXED remaining: 0** — all 17 partials resolved in Phases A–E;
  five carry documented asterisked residuals (D16 centralized migrations,
  D23 approved Clerk deviation, D30 code→YAML citation direction, N6
  screenshots retained as CI artifacts, N7 pre-convention CHANGELOG entries).
- `docs/DEFECTS.md`: closure notes recorded for F2–F5 (deps declared;
  correlations forwarded; vestigial `x_actor`/`x_user_role` params removed,
  JWT-claims-only authz; `technology` required on levelized payloads).
  F9 (explicit-`any` typing debt) and F10 (set-state-in-effect refactors)
  remain open Low — user-deferred.

## Evidence runs

- Full suite: **243 passed** (228 + 15 Phase E).
- Coverage gate PASS, all 10 buckets ≥85 lines / ≥75 branches: finance
  91.5/77.4, valuation 94.1/84.4, risk 90.5/79.1, carbon 95.7/81.8, carriers
  95.6/88.8, levelized 97.0/88.3, savings 100/100, core 99.2/91.4, routers
  98.5/95.8, main 96.9/83.3.
- CI (pre-Phase-E commits, same tree semantics): runs 53024794056,
  53025966329, 53034893159 — both jobs GREEN (ubuntu verify incl.
  PostgreSQL 16 + Playwright/axe; Windows `start.bat` smoke).
- CI on the Phase E tree itself (`b791bef`): run **53036453171** —
  both jobs GREEN (ubuntu verify incl. PostgreSQL 16 + Playwright/axe;
  Windows `start.bat` smoke).
- Compliance gate: **29/29 PASS** (D33 cleared with `docs/BLOCKERS.md`).
