# BLOCKERS

Open items from the 2026-12-30 independent verification audit
(`docs/VERIFICATION_REPORT.md`). The compliance gate's D33 check fails while
any item below is open — by design. Items are cleared only by the evidence
standard in `docs/REMEDIATION_PLAN.md` (failing-before/passing-after test +
full-suite re-run + log line), then moved to `docs/milestones/`.

- [ ] APPROVAL: enforcement remediation (Phases A–E in docs/REMEDIATION_PLAN.md) paused pending approver sign-off, incl. decisions Q-Clerk / Q-Packages / Q-Coverage / Q-WindowsCI. Unblocks: approver answer.
- [ ] D9/N5/D16 + F6(part): finance/valuation/carbon/risk package split, carrier_savings registry validation, F6 coverage tests. Unblocks: Phase A milestone.
- [ ] D10/D20/D21 + F2/F3/F4/F5: router split, strict HTTP-boundary schemas, JWT-only actor attribution, declared dependencies, correlations forwarding, explicit technology. Unblocks: Phase B milestone + check_wired.py.
- [ ] D23/D24/D25/D28: ESLint/Prettier, aria-invalid + NaN guards, npm test script, Clerk deviation decision. Unblocks: Phase C milestone.
- [ ] D29/D30/D31/D32/N2/N6/N7/F1/F6/F7/F8: ci.yml (incl. Playwright/axe + Windows start.bat jobs), 85/75 coverage gate, compliance-gate claim parsing, README truth fixes, CLAIMS_MATRIX naming, changelog hashes, screenshots. Unblocks: Phase D milestone.
- [ ] Phase E defensibility re-audit: VERIFICATION_REPORT must show zero NOT FIXED / zero CLAIM FALSE. Unblocks: final approval.
- [ ] Environment-bound evidence (no sandbox substitute): live PostgreSQL server run; browser execution until CI job exists. Unblocks: Phase D CI service container / Playwright job.
