"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { LogOut, Moon, Sun, Zap } from "lucide-react";
import { useStore } from "@/lib/store";
import { fetchMe } from "@/lib/api";
import { CARRIER_LIST, TECHNOLOGIES, type CarrierKey } from "@/lib/techMeta";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const NAV: { group: string; items: { href: string; label: string }[] }[] = [
  { group: "Overview", items: [{ href: "/", label: "Dashboard" }] },
  {
    group: "Core Valuation (§5.1)",
    items: [
      { href: "/valuation/lcoe", label: "LCOE" },
      { href: "/valuation/valcoe", label: "VALCOE" },
      { href: "/valuation/firm-lcos", label: "Firm LCOE & LCOS" },
    ],
  },
  { group: "Carrier Savings (§5.2)", items: [{ href: "/savings", label: "Water · Electricity · Gas · Heat · Cooling" }] },
  { group: "Levelized Costs (Addendum B)", items: [{ href: "/levelized", label: "LCOH Heat/H₂ · LCOF · LCOW · LCOA · LCOEx" }] },
  { group: "Carbon & CBDC (§5.3)", items: [{ href: "/carbon", label: "Credits · MRV · CBDC Settlement" }] },
  {
    group: "Finance (§5.4–5.9)",
    items: [
      { href: "/finance", label: "Investment Appraisal & Project Finance" },
      { href: "/proforma", label: "Pro-Forma Statements" },
      { href: "/environmental", label: "Environmental & Social LCOE" },
    ],
  },
  {
    group: "Risk & Options (§5.6–5.7)",
    items: [
      { href: "/risk/sensitivity", label: "Sensitivity (Tornado)" },
      { href: "/risk/monte-carlo", label: "Monte Carlo · VaR/CVaR" },
      { href: "/risk/rov", label: "Real Options (ENPV)" },
    ],
  },
  {
    group: "System & Operations (§5.10–5.14)",
    items: [
      { href: "/operations/dispatch", label: "Hourly Dispatch & Storage" },
      { href: "/operations/forecast", label: "Forecasting & Maintenance" },
      { href: "/climate", label: "Climate Resilience & Supply Chain" },
    ],
  },
  { group: "Decision (§5.11)", items: [{ href: "/decision", label: "MCDA & Portfolio Optimisation" }] },
  {
    group: "Data (§5.15–5.17)",
    items: [
      { href: "/data", label: "Connectors (NASA POWER/PVGIS) & GIS" },
      { href: "/assumptions", label: "Assumption Library & Module Registry" },
    ],
  },
  {
    group: "Collaboration (§5.18–5.19)",
    items: [
      { href: "/scenarios", label: "Scenarios & Approval Workflow" },
      { href: "/governance", label: "Audit Trail & Outbox" },
    ],
  },
  { group: "Reporting (§6)", items: [{ href: "/reports", label: "Reports (DOCX/PDF/XLSX/HTML)" }] },
];

export default function Chrome({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { technology, carrier, user, token, dark, setTechnology, setCarrier, clearAuth, toggleDark } = useStore();
  const tech = TECHNOLOGIES[technology];
  const isLogin = pathname === "/login";

  // Auth guard (D27): every module page requires a verified JWT session.
  useEffect(() => {
    if (!token && !isLogin) router.replace("/login");
  }, [token, isLogin, router]);

  // Resolve/refresh the signed-in identity from the token (TanStack Query).
  const meQuery = useQuery({
    queryKey: ["me", token],
    queryFn: fetchMe,
    enabled: !!token && !isLogin,
  });
  useEffect(() => {
    if (meQuery.data && (meQuery.data.username !== user?.username || meQuery.data.role !== user?.role)) {
      useStore.setState({ user: meQuery.data });
    }
  }, [meQuery.data, user]);

  if (isLogin) {
    return <div data-theme={dark ? "dark" : "light"}>{children}</div>;
  }
  if (!token) {
    return (
      <div data-theme={dark ? "dark" : "light"} className="grid min-h-screen place-items-center bg-background">
        <p role="status" className="text-sm text-muted-foreground">
          Redirecting to sign-in…
        </p>
      </div>
    );
  }

  function logout() {
    clearAuth();
    router.push("/login");
    router.refresh();
  }

  return (
    <div data-theme={dark ? "dark" : "light"} className="shell bg-background text-foreground">
      <aside className="sidebar" aria-label="EEFA modules">
        <div className="brand">
          <span className="logo-mark" aria-hidden="true">
            <Zap className="h-6 w-6" />
          </span>
          <div>
            <strong>EEFA</strong>
            <small>Energy Economy &amp; Financial Analysis</small>
          </div>
        </div>
        {NAV.map((g) => (
          <details key={g.group} open>
            <summary>{g.group}</summary>
            <nav aria-label={g.group}>
              {g.items.map((it) => (
                <Link
                  key={it.href}
                  href={it.href}
                  aria-current={pathname === it.href ? "page" : undefined}
                  className={pathname === it.href ? "navlink active" : "navlink"}
                >
                  {it.label}
                </Link>
              ))}
            </nav>
          </details>
        ))}
        <details open>
          <summary>Help Center (§7)</summary>
          <nav aria-label="Help">
            <Link className="navlink" href="/help">
              All help articles &amp; glossary
            </Link>
            <Link className="navlink" href="/help/lcoe">
              Help: LCOE
            </Link>
            <Link className="navlink" href="/help/carbon">
              Help: Carbon &amp; CBDC
            </Link>
            <Link className="navlink" href="/help/finance">
              Help: Finance &amp; DSCR
            </Link>
          </nav>
        </details>
      </aside>
      <div className="maincol">
        <header className="topbar">
          <div className="space-y-1">
            <Label htmlFor="tech-select">Technology</Label>
            <Select value={technology} onValueChange={setTechnology}>
              <SelectTrigger id="tech-select" className="min-w-44" aria-label="Technology — changes fields, units and defaults">
                <SelectValue placeholder="Select technology" />
              </SelectTrigger>
              <SelectContent>
                {Object.values(TECHNOLOGIES).map((t) => (
                  <SelectItem key={t.key} value={t.key}>
                    {t.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1">
            <Label htmlFor="carrier-select">Energy carrier</Label>
            <Select value={carrier} onValueChange={(v) => setCarrier(v as CarrierKey)}>
              <SelectTrigger id="carrier-select" className="min-w-44" aria-label="Energy carrier — changes units">
                <SelectValue placeholder="Select carrier" />
              </SelectTrigger>
              <SelectContent>
                {CARRIER_LIST.map((c) => (
                  <SelectItem key={c.key} value={c.key}>
                    {c.label} ({c.qtyUnit})
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <span className="tech-context" role="status">
            {tech?.label} · {tech?.source} · carrier: {CARRIER_LIST.find((c) => c.key === carrier)?.label}
          </span>
          <div className="ml-auto flex items-center gap-4">
            <div className="flex items-center gap-2">
              {dark ? <Moon className="h-4 w-4" aria-hidden="true" /> : <Sun className="h-4 w-4" aria-hidden="true" />}
              <Label htmlFor="theme-switch">Dark theme</Label>
              <Switch id="theme-switch" aria-label="Dark theme" checked={dark} onCheckedChange={toggleDark} />
            </div>
            <span className="text-sm" role="status" aria-label="Signed in user">
              {user ? (
                <>
                  <strong>{user.username}</strong> · {user.role}
                </>
              ) : (
                "Signed in"
              )}
            </span>
            <Button variant="outline" size="sm" onClick={logout}>
              <LogOut className="h-4 w-4" aria-hidden="true" /> Sign out
            </Button>
            <Link className="helpq" href="/help" aria-label="Open Help Center">
              ?
            </Link>
          </div>
        </header>
        <main id="main" className="app-main">
          {children}
        </main>
        <footer className="app-footer">
          EEFA 1.7.0 · OECD-NEA/EPRI 2025 · IRENA 2024 · IEA VALCOE · EN 17463 · ISO/TS 14076:2025 · ICVCM CCP · WCAG 2.2 AA — CBDC/carbon settlement is
          simulated, never executed on a real ledger.
        </footer>
      </div>
    </div>
  );
}
