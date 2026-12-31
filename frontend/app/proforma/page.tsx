"use client";
import { useEffect, useMemo, useState } from "react";
import { errMsg, postJSON } from "@/lib/api";
import type { ProformaResult, ProformaYearRow } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, defaultsFor, fmtMoney } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell } from "@/components/ui";

type Stmt = "income" | "cashflow" | "balance";
export default function ProformaPage() {
  const { technology, carrier } = useStore();
  const tech = TECHNOLOGIES[technology];
  const d = useMemo(() => defaultsFor(technology, carrier), [technology, carrier]);
  const [stmt, setStmt] = useState<Stmt>("income");
  const [r, setR] = useState<ProformaResult | null>(null);
  const [err, setErr] = useState("");
  // Refetch on technology/carrier change: error cleared during render on
  // selection change; state set only in continuations; stale dropped (F10).
  const selectionKey = `${technology}|${carrier}`;
  const [prevSelectionKey, setPrevSelectionKey] = useState(selectionKey);
  if (prevSelectionKey !== selectionKey) {
    setPrevSelectionKey(selectionKey);
    if (err) setErr("");
  }
  useEffect(() => {
    let cancelled = false;
    postJSON<ProformaResult>("/api/proforma", {
      technology,
      capacity_kw: d.capacity_kw,
      electricity_price_usd_mwh: 80,
      discount_rate: 0.07,
      debt_fraction: 0.6,
      debt_rate: 0.05,
      debt_tenor_years: 15,
      tax_rate: 0.25,
    })
      .then((res) => {
        if (!cancelled) setR(res);
      })
      .catch((e: unknown) => {
        if (!cancelled) setErr(errMsg(e));
      });
    return () => {
      cancelled = true;
    };
  }, [technology, carrier]); // eslint-disable-line react-hooks/exhaustive-deps -- intentional selection-trigger deps; d derives from technology/carrier (listed)

  const cols: Record<Stmt, { head: string[]; rows: (y: ProformaYearRow) => (string | number)[]; caption: string }> = {
    income: {
      caption: `Projected income statement — ${tech.label} (USD)`,
      head: ["Year", "Revenue", "Cash opex", "Depreciation", "EBIT", "Interest", "Tax", "Net income"],
      rows: (y) => [
        y.year,
        fmtMoney(y.revenue),
        fmtMoney(y.opex_cash),
        fmtMoney(y.depreciation),
        fmtMoney(y.ebit),
        fmtMoney(y.interest),
        fmtMoney(y.tax),
        fmtMoney(y.net_income),
      ],
    },
    cashflow: {
      caption: `Cash-flow statement — ${tech.label} (USD)`,
      head: ["Year", "Net income", "+ Depreciation", "Working-capital change", "Principal repaid", "Net cash movement"],
      rows: (y) => [
        y.year,
        fmtMoney(y.net_income),
        fmtMoney(y.add_depreciation),
        fmtMoney(y.wc_change),
        fmtMoney(y.principal_repaid),
        fmtMoney(y.operating_and_financing_cashflow),
      ],
    },
    balance: {
      caption: `Balance sheet — ${tech.label} (USD); assets must equal debt + equity + retained earnings`,
      head: ["Year", "PP&E book", "Cash", "WC asset", "Total assets", "Debt outstanding"],
      rows: (y) => [
        y.year,
        fmtMoney(y.ppe_book),
        fmtMoney(y.cash_balance),
        fmtMoney(y.working_capital),
        fmtMoney(y.ppe_book + y.cash_balance + y.working_capital),
        fmtMoney(y.debt_balance),
      ],
    },
  };
  const c = cols[stmt];
  return (
    <ModuleShell
      title="Pro-Forma Statements"
      moduleCode="5.8"
      helpSlug="proforma"
      purpose={`Projected income statement, cash-flow statement and balance sheet for ${tech.label}, generated from the Finance module model. The balance sheet balances by construction (check value below) — switch statements with the tabs.`}
      standards={["EN 17463 VALERI", "IFRS presentation principles"]}
    >
      <ErrorNotice msg={err} />
      <div className="grid kpis">
        <KpiCard label="Balance check (last yr)" value={r ? `${fmtMoney(r.balance_check_usd)} USD` : "—"} tone="pos" sub="Must be ≈ 0" />
        <KpiCard label="CAPEX (USD)" value={r ? fmtMoney(defaultsFor(technology, carrier).capex_usd_kw * defaultsFor(technology, carrier).capacity_kw) : "—"} />
        <KpiCard label="Statement shown" value={stmt === "income" ? "Income statement" : stmt === "cashflow" ? "Cash flow" : "Balance sheet"} />
      </div>
      <div className="btnrow" role="tablist" aria-label="Statement selector">
        {(["income", "cashflow", "balance"] as Stmt[]).map((s) => (
          <button key={s} role="tab" aria-selected={stmt === s} className={stmt === s ? "" : "secondary"} onClick={() => setStmt(s)}>
            {s === "income" ? "Income statement" : s === "cashflow" ? "Cash-flow statement" : "Balance sheet"}
          </button>
        ))}
      </div>
      <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
        <table>
          <caption>{c.caption}</caption>
          <thead>
            <tr>
              {c.head.map((h) => (
                <th key={h} scope="col">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {((stmt === "income" ? r?.income_statement : stmt === "cashflow" ? r?.cash_flow_statement : r?.balance_sheet) ?? []).map((y, i) => (
              <tr key={i}>
                {c.rows(y).map((cell, j) =>
                  j === 0 ? (
                    <th key={j} scope="row">
                      {cell}
                    </th>
                  ) : (
                    <td key={j} className="num">
                      {cell}
                    </td>
                  ),
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint" style={{ marginTop: 8 }}>
        Side-by-side scenario effects on capital structure, tax and incentives are in the Scenarios module.
      </p>
    </ModuleShell>
  );
}
