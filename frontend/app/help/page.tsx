"use client";
import { useState } from "react";
import Link from "next/link";
import { GLOSSARY, HELP_FULL } from "@/lib/helpFull";

export default function HelpIndex() {
  const [q, setQ] = useState("");
  const filtered = HELP_FULL.filter((h) => !q || `${h.title} ${h.module} ${h.purpose}`.toLowerCase().includes(q.toLowerCase()));
  const cats = [...new Set(filtered.map((h) => h.category))];
  return (
    <section aria-labelledby="help-h">
      <p className="crumb">EEFA · Help Center</p>
      <h1 id="help-h">Help Center — every module, fully documented</h1>
      <p className="lead">
        Each article covers purpose &amp; scope, inputs with units and defaults, every formula, the international standards applied (with links), a worked
        example, interpretation guidance and known limitations. A downloadable manual is generated at <code>docs/USER_MANUAL.pdf</code> in the repository. Use
        the <strong>?</strong> button on any module screen for context-sensitive help.
      </p>
      <p>
        <Link href="/help/assumptions">Assumptions &amp; citations registry</Link> — every technology default with its standard, edition, locator and retrieval
        date.
      </p>
      <label className="field">
        Search help
        <input
          className="search"
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="e.g. DSCR, VALCOE, carbon, tornado"
          aria-describedby="help-count"
        />
        <span className="hint" id="help-count">
          {filtered.length} of {HELP_FULL.length} articles
        </span>
      </label>
      {cats.map((c) => (
        <div key={c}>
          <h2>{c}</h2>
          <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(280px,1fr))" }}>
            {filtered
              .filter((h) => h.category === c)
              .map((h) => (
                <Link key={h.slug} href={`/help/${h.slug}`} className="card" style={{ textDecoration: "none", color: "inherit" }}>
                  <h3 style={{ marginTop: 0 }}>{h.title}</h3>
                  <p className="hint">{h.module}</p>
                  <p style={{ color: "var(--muted)" }}>{h.purpose.slice(0, 160)}…</p>
                  <span style={{ fontWeight: 700, color: "var(--brand)" }}>Open full article →</span>
                </Link>
              ))}
          </div>
        </div>
      ))}
      <div className="card" style={{ marginTop: 16 }}>
        <h2 style={{ marginTop: 0 }}>Glossary</h2>
        <dl>
          {Object.entries(GLOSSARY).map(([k, v]) => (
            <div key={k}>
              <dt style={{ fontWeight: 700 }}>{k}</dt>
              <dd style={{ margin: "0 0 6px" }}>{v}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}
