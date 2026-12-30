"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useStore } from "@/lib/store";
import { CARRIER_LIST, TECHNOLOGIES, type CarrierKey } from "@/lib/techMeta";

const NAV: { group: string; items: { href: string; label: string }[] }[] = [
  { group: "Overview", items: [{ href: "/", label: "Dashboard" }] },
  { group: "Core Valuation (§5.1)", items: [
    { href: "/valuation/lcoe", label: "LCOE" }, { href: "/valuation/valcoe", label: "VALCOE" }, { href: "/valuation/firm-lcos", label: "Firm LCOE & LCOS" }] },
  { group: "Carrier Savings (§5.2)", items: [{ href: "/savings", label: "Water · Electricity · Gas · Heat · Cooling" }] },
  { group: "Levelized Costs (Addendum B)", items: [{ href: "/levelized", label: "LCOH Heat/H₂ · LCOF · LCOW · LCOA · LCOEx" }] },
  { group: "Carbon & CBDC (§5.3)", items: [{ href: "/carbon", label: "Credits · MRV · CBDC Settlement" }] },
  { group: "Finance (§5.4–5.9)", items: [
    { href: "/finance", label: "Investment Appraisal & Project Finance" }, { href: "/proforma", label: "Pro-Forma Statements" }, { href: "/environmental", label: "Environmental & Social LCOE" }] },
  { group: "Risk & Options (§5.6–5.7)", items: [
    { href: "/risk/sensitivity", label: "Sensitivity (Tornado)" }, { href: "/risk/monte-carlo", label: "Monte Carlo · VaR/CVaR" }, { href: "/risk/rov", label: "Real Options (ENPV)" }] },
  { group: "System & Operations (§5.10–5.14)", items: [
    { href: "/operations/dispatch", label: "Hourly Dispatch & Storage" }, { href: "/operations/forecast", label: "Forecasting & Maintenance" },
    { href: "/climate", label: "Climate Resilience & Supply Chain" }] },
  { group: "Decision (§5.11)", items: [{ href: "/decision", label: "MCDA & Portfolio Optimisation" }] },
  { group: "Data (§5.15–5.17)", items: [
    { href: "/data", label: "Connectors (NASA POWER/PVGIS) & GIS" }, { href: "/assumptions", label: "Assumption Library & Module Registry" }] },
  { group: "Collaboration (§5.18–5.19)", items: [
    { href: "/scenarios", label: "Scenarios & Approval Workflow" }, { href: "/governance", label: "Audit Trail & Outbox" }] },
  { group: "Reporting (§6)", items: [{ href: "/reports", label: "Reports (DOCX/PDF/XLSX/HTML)" }] },
];

export default function Chrome({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { technology, carrier, role, dark, setTechnology, setCarrier, setRole, toggleDark } = useStore();
  const tech = TECHNOLOGIES[technology];
  return (
    <div data-theme={dark ? "dark" : "light"} className="shell">
      <aside className="sidebar" aria-label="EEFA modules">
        <div className="brand"><span className="logo-mark" aria-hidden="true">⚡</span>
          <div><strong>EEFA</strong><small>Energy Economy &amp; Financial Analysis</small></div></div>
        {NAV.map(g => (
          <details key={g.group} open>
            <summary>{g.group}</summary>
            <nav aria-label={g.group}>
              {g.items.map(it => (
                <Link key={it.href} href={it.href} aria-current={pathname === it.href ? "page" : undefined}
                  className={pathname === it.href ? "navlink active" : "navlink"}>{it.label}</Link>
              ))}
            </nav>
          </details>
        ))}
        <details open><summary>Help Center (§7)</summary>
          <nav aria-label="Help">
            <Link className="navlink active" href="/help">All help articles &amp; glossary</Link>
            <Link className="navlink" href="/help/lcoe">Help: LCOE</Link>
            <Link className="navlink" href="/help/carbon">Help: Carbon &amp; CBDC</Link>
            <Link className="navlink" href="/help/finance">Help: Finance &amp; DSCR</Link>
          </nav></details>
      </aside>
      <div className="maincol">
        <header className="topbar">
          <label className="field inline">Technology
            <select aria-label="Technology (changes fields and units)" value={technology} onChange={e => setTechnology(e.target.value)}>
              {Object.values(TECHNOLOGIES).map(t => <option key={t.key} value={t.key}>{t.label}</option>)}
            </select></label>
          <label className="field inline">Energy carrier
            <select aria-label="Energy carrier (changes units)" value={carrier} onChange={e => setCarrier(e.target.value as CarrierKey)}>
              {CARRIER_LIST.map(c => <option key={c.key} value={c.key}>{c.label} ({c.qtyUnit})</option>)}
            </select></label>
          <label className="field inline">Role
            <select aria-label="Your role" value={role} onChange={e => setRole(e.target.value)}>
              <option value="analyst">Analyst</option><option value="reviewer">Reviewer</option><option value="manager">Manager</option>
            </select></label>
          <span className="tech-context" role="status">{tech?.label} · {tech?.source} · carrier: {CARRIER_LIST.find(c => c.key === carrier)?.label}</span>
          <button className="secondary" aria-pressed={dark} onClick={toggleDark}>{dark ? "Light theme" : "Dark theme"}</button>
          <Link className="helpq" href="/help" aria-label="Open Help Center" style={{ display: "grid", placeItems: "center", textDecoration: "none", background: "var(--brand)", color: "var(--brand-ink)", fontWeight: 800 }}>? </Link>
        </header>
        <main id="main">{children}</main>
        <footer>EEFA 1.0 · OECD-NEA/EPRI 2025 · IRENA 2024 · IEA VALCOE · EN 17463 · ISO/TS 14076:2025 · ICVCM CCP · WCAG 2.2 AA — CBDC/carbon settlement is simulated, never executed on a real ledger.</footer>
      </div>
    </div>
  );
}
