\---

name: eefa-frontend

description: Scaffolds the EEFA frontend with Next.js 16 App Router, React 19, TypeScript strict, shadcn/ui, Tailwind Design Tokens, WCAG 2.2 AA compliance, and professional enterprise-finance aesthetics.

\---



\# EEFA Frontend Scaffold



\## Purpose

Deliver a modern, accessible, enterprise-grade UI shell into which module UIs plug.



\## Stack (non-negotiable)

\- Next.js 16 (App Router), React 19, TypeScript \*\*strict\*\*

\- shadcn/ui (new-york) + Radix UI + Tailwind CSS

\- Design Token system: color, typography, spacing, radius, shadow, motion

\- Light + dark themes with verified WCAG contrast

\- Zustand (slice-based) + TanStack Query

\- TanStack Table (virtualized)

\- Recharts + Plotly

\- Web Workers for heavy aggregation

\- Clerk or Auth.js

\- WebSocket / SSE for live simulation progress

\- Playwright + axe-core for tests



\## Steps



\### Step 1 — Design system

\- Create `styles/tokens.css` with semantic color tokens (success/savings, danger/cost,

&#x20; warning, info, neutral scales) and typography tokens.

\- Install a geometric sans (e.g., Inter) + a tabular-numeral font (e.g., IBM Plex Mono

&#x20; or JetBrains Mono) via `next/font`.

\- Enforce `font-variant-numeric: tabular-nums` on all numeric displays.



\### Step 2 — App shell

\- Sidebar navigation, top bar with project/scenario switcher, theme toggle, help "?" button.

\- Auth guard via Clerk/Auth.js with roles (analyst, reviewer, manager).



\### Step 3 — Reusable components

KpiCard, DataTable (TanStack, virtualized), TornadoChart, WaterfallChart, SankeyChart,

ScenarioComparePanel, ProgressPanel (WebSocket-driven), WizardForm, EmptyState,

SkeletonLoader, ToastSystem.



\### Step 4 — Accessibility pass

\- Every interactive element keyboard-reachable, visible focus ring

\- Charts have accessible tables/aria-labels

\- Form errors are explicit and not placeholder-only

\- Run `axe-core` on every route; zero critical violations



\### Step 5 — Performance

\- Lazy-load heavy routes (dynamic imports)

\- Virtualize large tables

\- Move aggregation to Web Workers

\- Verify Core Web Vitals thresholds (LCP < 2.5s, INP < 200ms, CLS < 0.1)



\## Acceptance criteria

\- `npm run build` succeeds with zero TypeScript errors

\- `npm run test` (Playwright + axe-core) passes on all critical routes

\- Light and dark themes meet WCAG 2.2 AA contrast

\- Sidebar, top bar, help button, and theme toggle work

\- At least one demonstration of WebSocket-driven progress panel



\## Output artifacts

\- Full `frontend/` scaffold

\- `docs/ARCHITECTURE.md` updated with frontend diagrams

```



