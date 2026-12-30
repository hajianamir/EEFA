\---

name: eefa-master

description: Master orchestrator for the Energy Economy \& Financial Analysis (EEFA) build. Coordinates all other EEFA skills, tracks milestones, and enforces the Definition of Done from PROMPT.md.

\---



\# EEFA Master Orchestrator



\## Purpose

Coordinate the autonomous build of \*\*EEFA\*\* (Energy Economy \& Financial Analysis) by

loading, sequencing, and verifying all subordinate EEFA skills.



\## When to use

This skill is the \*\*entry point\*\*. Always invoke it first; it will load the other

skills in the correct order.



\## Prerequisites

\- The full specification lives in `PROMPT.md` at repo root. Read it before doing anything.

\- Confirm `docs/` and `.claude/skills/` directories exist.



\## Execution sequence (mandatory order)



1\. \*\*`eefa-research`\*\* — run the deep-research loop; produce `docs/RESEARCH\_FOUNDATION.md`.

2\. \*\*`eefa-standards`\*\* — produce `docs/STANDARDS.md` mapping standards → modules.

3\. \*\*`eefa-backend`\*\* — scaffold the FastAPI modular monolith.

4\. \*\*`eefa-frontend`\*\* — scaffold the Next.js 16 / React 19 frontend.

5\. \*\*`eefa-calc-lcoe`\*\* — implement LCOE/VALCOE/LCOS + savings modules.

6\. \*\*`eefa-calc-carbon`\*\* — implement the carbon + CBDC module.

7\. \*\*`eefa-calc-finance`\*\* — implement NPV/IRR/DSCR/LLCR/tax/inflation modules.

8\. \*\*`eefa-calc-risk`\*\* — implement sensitivity, Monte Carlo, VaR/CVaR, ROV, pro-forma.

9\. \*\*`eefa-reporting`\*\* — implement the advanced reporting module.

10\. \*\*`eefa-help`\*\* — implement the Help Center and PDF User Manual.

11\. \*\*`eefa-testing`\*\* — run the continuous test + self-correction loop.

12\. \*\*`eefa-windows`\*\* — produce `start.bat`, `stop.bat`, and verify on clean Windows.



\## Milestone gates

After each skill completes, produce a \*\*Milestone Report\*\* in `docs/milestones/` with:

\- What was built

\- Tests run and results

\- Standards satisfied (link to `COMPLIANCE\_REPORT.md`)

\- Open questions / blockers

\- \*\*Pause and wait for approval\*\* before continuing to the next skill.



\## Definition of Done (enforce against PROMPT.md §12)

Do not mark the project complete until every one of the 10 items in PROMPT.md §12

is verified with evidence (passing tests, logs, screenshots, reports).



\## Output artifacts

\- `docs/milestones/` — one report per skill

\- `logs/build.log` — running build log

\- `CHANGELOG.md` — decisions and rationale



\## Failure handling

If any skill fails its own acceptance criteria, \*\*do not advance\*\*. Return to that

skill, fix, re-run its tests, and only then resume the sequence.

```



