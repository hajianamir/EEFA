# Phase F milestone — frontend typing + effects hygiene (F9/F10) (2026-12-30)

Scope (approved after Phase E): close the two user-deferred Low defects —
F9 (143 explicit `any`) and F10 (18 `set-state-in-effect` sites).

## F9 — explicit-`any` eliminated (143 → 0)

- `frontend/lib/types.ts` (new): response/request interfaces mirroring backend
  JSON (cashflow, levelized, carriers/savings, carbon/CBDC, dispatch,
  forecast, sensitivity, MCDA/portfolio, health, assumptions registry, …),
  paired with index signatures so pages type what they consume.
- `frontend/lib/api.ts`: `postJSON<T>`/`getJSON<T>` made generic over
  `unknown` payloads; new `postRaw<T>`/`getRaw<T>` for the unwrapped v1
  levelized/carriers routers; `errMsg(e: unknown)` replaces
  `catch (e: any)` + `e.message` narrowing across pages; error-envelope
  parsing narrowed from unknown JSON.
- Duplicated local `fetchJSON`/`post` helpers in the levelized and savings
  pages deleted in favour of the shared typed helpers (error messages
  identical: ApiError composes the same envelope text).
- `lib/techMeta.ts` formatters take `unknown` (runtime guards unchanged).
- `eslint.config.mjs`: `@typescript-eslint/no-explicit-any` warn → **error**.

## F10 — set-state-in-effect restructured (18 sites → 0 directives)

Patterns applied per React docs guidance:
- Selection resets (technology/carrier/metric-keyed): render-phase state
  adjustment (`prev*` state compared during render) — dashboard, climate,
  environmental, decision, finance.
- Fetch-on-input effects (13 files): error cleared during render when inputs
  change; effect sets state only in promise continuations; a `cancelled`
  flag drops stale responses (last-requested inputs win — previously
  completion-order won). Button-triggered fetches keep synchronous clears
  in the event handler, the sanctioned pattern.
- Forecast validation message: derived state (`seriesInvalid`) instead of
  setState in effect.
- Climate page: removed dead `/api/portfolio` probe whose result was
  discarded by a setter-only state.
- Latent fixes surfaced by typing: proforma cash-flow tab no longer crashes
  before first fetch resolves; stale-response races eliminated.

## Evidence

- `npx eslint .` → **0 problems** (exit 0) with no-explicit-any at error level.
- `grep eslint-disable` for `set-state-in-effect` → **0 directives**.
- `tsc --noEmit` (strict) → **0 errors**; vitest → **7 passed**;
  `next build` → green; compliance gate 29/29 (see CI).
- Backend untouched; suite remains 243 passed. Playwright/axe in CI.
- CI run **53039729976** (`a5a3e11`): both jobs GREEN — ubuntu verify
  (gate + PostgreSQL + Playwright/axe over the restructured pages) and
  Windows `start.bat` smoke.
