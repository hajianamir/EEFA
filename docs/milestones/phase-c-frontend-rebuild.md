# Phase C milestone — frontend rebuild (remediation D23–D28)

Date: 2026-12-30 · Version: 1.5.0 · Build: `next build` 26 routes OK · `tsc --noEmit` clean ·
Full-stack smoke green (login via proxy → cashflow NPV 4,444,961.09 = Phase-A golden).

## What changed

| Defect | Fix | Evidence |
|---|---|---|
| D23 mandated stack | Tailwind CSS v4 (PostCSS) + shadcn-style components on Radix primitives (`Slot`, `Label`, `Select`, `Switch`, `Tabs`) with CVA variants; TanStack Query (health/me/projects/audit/outbox data, no-retry on 4xx); TanStack Table v8 (`useReactTable`) for Scenarios + Governance; **Plotly replaces Recharts** (6 chart pages migrated, dependency removed); react-hook-form + zod (login, LCOE form mirroring backend ranges) | `frontend/components/ui/*`, `components/Chart.tsx`, `components/Providers.tsx`; grep: zero `recharts` references |
| D24 design tokens | shadcn token set (`--background/-foreground/-card/-primary/-border/-ring/...`) as CSS variables, light/dark via `[data-theme]`; `@theme inline` Tailwind mapping; legacy module classes restyled on the same tokens | `app/globals.css` |
| D25 WCAG 2.2 AA | Skip link, 3px `:focus-visible` rings, ≥40px targets, explicit `htmlFor` labels, `aria-describedby` hint wiring (fixed dead `aria-describedby={hint ? undefined : undefined}`), `role="img"` + text alternatives on every Plotly chart, `aria-current="page"`, error `role="alert"`, reduced-motion support | `components/ui.tsx` (NumField), `components/Chart.tsx`; axe spec in CI (below) |
| D26 traceability in UI | Every calculation page keeps its formula strip + standards badges; KPI cards unchanged; dashboard now surfaces API version + DB + outbox lag from `/api/v1/health` (response-shape transparency) | dashboard health chip; finance/LCOE formula strips retained |
| D27 auth UX | `/login` page (RHF+zod, server-error alert, dev-account disclosure); JWT stored client-side, attached by `lib/api.ts`; 401 → session clear + redirect; route guard in `Chrome`; current user + role from `/api/v1/me` (TanStack Query); **client role switcher removed** — the old top-bar role select (which lied about authority) is gone; Scenarios approve explains token-role denial in plain English; SSE Monte Carlo passes `?access_token=` (EventSource cannot send headers) | `app/login/page.tsx`, `lib/api.ts`, `components/Chrome.tsx`; live: unauthenticated proxy call → 401 |
| D28 axe in CI | `@axe-core/playwright` + `@playwright/test` (devDeps), `playwright.config.ts` (webServer or `E2E_BASE_URL`), spec rewritten for the JWT flow: redirect, wrong-password alert, analyst-approve-denied, axe scans (wcag2a/aa) on login/dashboard/finance/LCOE/governance + savings/levelized journeys | `frontend/tests/e2e.spec.ts`, `frontend/playwright.config.ts`, `npm run e2e` |

Untouched module pages (assumptions, climate, data, decision, environmental,
proforma, carbon, savings logic, levelized logic, valuation honesty labels,
help) keep their verified logic; they inherit the new token styling, the
auth-aware `apiFetch`, and the envelope-based error messages. All raw
`fetch` + `x-user-role` call sites were migrated to the token client.

## Notes / honest residuals

- The axe/Playwright spec **cannot execute in this sandbox** (no browser):
  it is the CI gate; execution evidence lands with Phase D's
  `scripts/check_compliance.py` wiring (recorded as pending-execution, not
  claimed as passing).
- `@tanstack/react-table` was pinned to v8: the v9 major changed the table
  API (`createCoreRowModel` etc.); v8 is the stable line this codebase
  targets. Recorded here so the pin is a decision, not an accident.
- `@radix-ui/react-dialog` was evaluated and removed (unused) rather than
  shipped dead.
- Plotly is loaded client-only (`next/dynamic`, `ssr: false`) — charts
  render after hydration; KPI/table text alternatives carry the same data
  for assistive tech and no-JS contexts.
