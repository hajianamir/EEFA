# Phase C milestone — enforcement programme (auditor Phase C: D23-rest, D24-rest, D25, D26 nit, D28-execution, F8)

Date: 2026-12-30 · Base: `arena/f3e245a4-eefa` @ `6b60d3e` (post-Phase-B) ·
Unit tests: **7 passed** (new `frontend/components/ui.test.tsx`, vitest+jsdom) ·
Compliance gate: **24/25** (D33 fails by design — open blockers for Phases D–E
remain in `docs/BLOCKERS.md`).

## Scope executed (per docs/REMEDIATION_PLAN.md Phase C, approved by user)

### D23/F8 — ESLint + Prettier tooling
- ESLint 9 flat config (`frontend/eslint.config.mjs`): `eslint-config-next`
  core-web-vitals + typescript presets, `reportUnusedDisableDirectives`.
  Prettier config (`.prettierrc.json`, `.prettierignore`) matching codebase style.
- Scripts: `lint` (`eslint .`, exit 0 = 0 errors), `format`, `format:check`,
  `test:unit` (vitest), `test` (= `playwright test`, executes in CI — Phase D).
- All 30 blanket `// eslint-disable-line` comments (previously inert — ESLint
  was not installed) replaced with precise, reasoned directives
  (`react-hooks/exhaustive-deps` trigger-deps + `react-hooks/set-state-in-effect`
  where applicable). Two genuinely unused directives removed (proven by the
  unused-directive reporter). Making directives precise uncovered 18 real
  `set-state-in-effect` findings previously hidden; each now carries an inline
  justification (bounded trigger deps). Tracked refactor: F10 in `docs/DEFECTS.md`.
- `@typescript-eslint/no-explicit-any` downgraded to `warn` with documented
  rationale (143 API-boundary warnings kept visible; tracked as F9).
- Real fixes along the way: 3 unused vars removed, postcss anonymous-export
  fixed, 401 handler `location.assign` justified (non-React context).

### D25 — NaN guards (NumField)
`NumField` keeps raw edit text locally while editing: empty/invalid input
propagates `0` (never NaN) and sets `aria-invalid` until a valid number is
entered; blur resyncs to the controlled value. Previously `parseFloat("")`
propagated NaN into form state (display masked it with `0`).

### D24 — aria-invalid + field-level error association
`NumField` gains an optional `error` prop: renders `role="alert"` message,
sets `aria-invalid`, and joins `aria-describedby` (hint + error ids).
Transient invalid edits also set `aria-invalid` (D25).

### D26 nit — ResultTable empty state
Empty `rows` now renders a "No data" row (`colSpan` = head length) instead of
an empty `<tbody>`.

### D28-execution — Clerk deviation recorded (decision: deviation_jwt)
No Clerk/Auth.js adoption (offline single-machine Windows app; Clerk SaaS
contradicts offline-first design). Formal deviation recorded in
`docs/STANDARDS.md` (§ Formal deviations) and `docs/CLAIMS_MATRIX.md` row 14:
self-issued HS256 JWT + PBKDF2 + RBAC implemented instead, with revisit
trigger. No mandate language claiming Clerk/Auth.js exists in user-facing
docs (verified by grep; stale `recharts` entry removed from STANDARDS
license list — Recharts was removed in the v1.5.0 rebuild).

### Render-phase state-reset fixes (found via new lint rule)
Dashboard (`app/page.tsx`) and Finance (`app/finance/page.tsx`) technology/
carrier reset effects converted to React's render-phase adjustment pattern
with lazy state initializers. This also fixes a stale-closure quirk: the old
effects' `run()` fetch on selection change read pre-reset form state.

## Evidence
- Pre-fix (new vitest suite vs old `ui.tsx`): **4 failed / 3 passed** —
  failures were the defects (NaN propagation, missing aria-invalid/error
  association, missing "No data" row); passes were regression guards.
- Post-fix: **7/7 unit tests passed**; `npm run lint` **0 errors**
  (143 warnings, all F9 explicit-any debt); `tsc --noEmit` clean;
  production build clean (gate); backend suite unaffected (160 passed in gate).
- Compliance gate: new checks `Phase C npm lint`, `Phase C npm unit tests`,
  extended D23 required-stack list (eslint/eslint-config-next/prettier/vitest),
  enforcement milestone docs (phase-A/B/C) — all PASS; gate 24/25 with only
  D33 open by design. Browser e2e/axe execution remains CI-bound (Phase D).

## Deferred (recorded, not waived)
- F9: type the frontend API surface (143 explicit `any`) — Phase D candidate.
- F10: render-phase refactor of remaining 18 `set-state-in-effect` sites.
- Playwright+axe execution + screenshots artifact: Phase D CI workflow.
