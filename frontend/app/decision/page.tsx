"use client";
import { useEffect, useState } from "react";
import { errMsg, postJSON } from "@/lib/api";
import type { McdaResult, PortfolioResult } from "@/lib/types";
import { useStore } from "@/lib/store";
import { TECHNOLOGIES, fmtMoney, fmt2 } from "@/lib/techMeta";
import { ErrorNotice, KpiCard, ModuleShell } from "@/components/ui";

const CRITERIA = ["Economic", "Environmental", "Social", "Technical"];
export default function DecisionPage() {
  const { technology } = useStore();
  const tech = TECHNOLOGIES[technology];
  const [scores, setScores] = useState<Record<string, Record<string, number>>>({
    "Selected technology": { Economic: 80, Environmental: 85, Social: 70, Technical: 75 },
    "Alternative A": { Economic: 65, Environmental: 90, Social: 80, Technical: 60 },
    "Alternative B (do nothing)": { Economic: 30, Environmental: 40, Social: 50, Technical: 90 },
  });
  const [weights, setWeights] = useState({ Economic: 0.4, Environmental: 0.25, Social: 0.15, Technical: 0.2 });
  const [r, setR] = useState<McdaResult | null>(null);
  const [err, setErr] = useState("");
  const [projects, setProjects] = useState([
    { name: "Selected tech plant", npv: 4200000, capex: 6900000 },
    { name: "Storage add-on", npv: 900000, capex: 1800000 },
    { name: "Efficiency retrofit", npv: 650000, capex: 900000 },
  ]);
  const [budget, setBudget] = useState(9000000);
  const [port, setPort] = useState<PortfolioResult | null>(null);

  // Adjust the selected-technology Economic score during render when the
  // technology changes (render-phase adjustment per React docs; F10).
  const [prevTechnology, setPrevTechnology] = useState(technology);
  if (prevTechnology !== technology) {
    setPrevTechnology(technology);
    setScores((s) => ({ ...s, "Selected technology": { ...s["Selected technology"], Economic: technology === "battery_storage" ? 60 : 80 } }));
  }
  async function fetchMcda() {
    return postJSON<McdaResult>("/api/mcda", { criteria_scores: scores, weights });
  }
  async function fetchPort() {
    return postJSON<PortfolioResult>("/api/portfolio", {
      projects: projects.map((p) => ({ name: p.name, npv_usd: p.npv, capex_usd: p.capex })),
      budget_usd: budget,
    });
  }
  async function runMcda() {
    setErr("");
    try {
      setR(await fetchMcda());
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }
  async function runPort() {
    try {
      setPort(await fetchPort());
    } catch (e: unknown) {
      setErr(errMsg(e));
    }
  }
  // Mount-only initial fetch (recalculations are button-triggered above):
  // state set only in continuations; stale responses dropped (F10).
  useEffect(() => {
    let cancelled = false;
    fetchMcda()
      .then((res) => {
        if (!cancelled) setR(res);
      })
      .catch((e: unknown) => {
        if (!cancelled) setErr(errMsg(e));
      });
    fetchPort()
      .then((res) => {
        if (!cancelled) setPort(res);
      })
      .catch((e: unknown) => {
        if (!cancelled) setErr(errMsg(e));
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- mount-only initial fetch by design; buttons refetch via runMcda/runPort
  }, []);
  const setScore = (alt: string, crit: string, v: number) => setScores((s) => ({ ...s, [alt]: { ...s[alt], [crit]: v } }));

  return (
    <ModuleShell
      title="Policy, Market & Decision-Making (MCDA · Portfolio)"
      moduleCode="5.11"
      helpSlug="decision"
      purpose={`Multi-criteria ranking of alternatives for ${tech.label} (0–100 scores × weights) and exact budget-constrained portfolio selection maximising total NPV.`}
      standards={["MCDA practice (weighted-sum)", "Knapsack portfolio optimisation (exact ≤20 projects)"]}
    >
      <ErrorNotice msg={err} />
      <KpiCard label="MCDA winner" value={r?.ranking?.[0]?.alternative || "—"} sub={r ? `score ${fmt2(r.ranking[0].score)} / 100` : ""} tone="pos" />
      <div className="card" style={{ marginTop: 12 }}>
        <h3 style={{ marginTop: 0 }}>MCDA — score each alternative 0–100</h3>
        <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
          <table>
            <caption>Criteria scores and weights</caption>
            <thead>
              <tr>
                <th scope="col">Alternative</th>
                {CRITERIA.map((c) => (
                  <th key={c} scope="col">
                    {c}
                  </th>
                ))}
                <th scope="col">Weighted score</th>
              </tr>
            </thead>
            <tbody>
              {Object.keys(scores).map((alt) => (
                <tr key={alt}>
                  <th scope="row">{alt}</th>
                  {CRITERIA.map((c) => (
                    <td key={c}>
                      <label aria-label={`${alt} ${c} score`}>
                        <input type="number" min={0} max={100} value={scores[alt][c]} onChange={(e) => setScore(alt, c, +e.target.value)} />
                      </label>
                    </td>
                  ))}
                  <td className="num">{r ? fmt2(r.scores[alt]) : "—"}</td>
                </tr>
              ))}
              <tr>
                <th scope="row">Weight</th>
                {CRITERIA.map((c) => (
                  <td key={c}>
                    <label aria-label={`${c} weight`}>
                      <input
                        type="number"
                        step="any"
                        min={0}
                        value={weights[c as keyof typeof weights]}
                        onChange={(e) => setWeights((w) => ({ ...w, [c]: +e.target.value }))}
                      />
                    </label>
                  </td>
                ))}
                <td className="hint">auto-normalised</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div className="btnrow">
          <button onClick={runMcda}>Recalculate ranking</button>
        </div>
        {r?.ranking && (
          <ol>
            {r.ranking.map((x) => (
              <li key={x.rank}>
                <strong>
                  #{x.rank} {x.alternative}
                </strong>{" "}
                — {fmt2(x.score)}
              </li>
            ))}
          </ol>
        )}
      </div>

      <div className="card" style={{ marginTop: 12 }}>
        <h3 style={{ marginTop: 0 }}>Portfolio optimisation under a capital budget</h3>
        <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
          <table>
            <caption>Candidate projects (edit NPV / CAPEX)</caption>
            <thead>
              <tr>
                <th scope="col">Project</th>
                <th scope="col">NPV (USD)</th>
                <th scope="col">CAPEX (USD)</th>
              </tr>
            </thead>
            <tbody>
              {projects.map((p, i) => (
                <tr key={i}>
                  <th scope="row">{p.name}</th>
                  <td>
                    <label aria-label={`${p.name} NPV`}>
                      <input
                        type="number"
                        value={p.npv}
                        onChange={(e) => setProjects((ps) => ps.map((x, j) => (j === i ? { ...x, npv: +e.target.value } : x)))}
                      />
                    </label>
                  </td>
                  <td>
                    <label aria-label={`${p.name} CAPEX`}>
                      <input
                        type="number"
                        value={p.capex}
                        onChange={(e) => setProjects((ps) => ps.map((x, j) => (j === i ? { ...x, capex: +e.target.value } : x)))}
                      />
                    </label>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <label className="field" style={{ maxWidth: 320, marginTop: 10 }}>
          Capital budget (USD)
          <input type="number" value={budget} onChange={(e) => setBudget(+e.target.value)} />
        </label>
        <div className="btnrow">
          <button onClick={runPort}>Optimise portfolio</button>
        </div>
        {port && (
          <p>
            Selected ({port.method}): <strong>{port.selected.join(", ") || "none"}</strong> — total NPV{" "}
            <strong className="num">{fmtMoney(port.total_npv_usd)} USD</strong>, CAPEX <strong className="num">{fmtMoney(port.total_capex_usd)} USD</strong> of{" "}
            {fmtMoney(budget)} budget.
          </p>
        )}
      </div>
    </ModuleShell>
  );
}
