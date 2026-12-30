"use client";
import { useEffect, useState } from "react";
import { getJSON } from "@/lib/api";
import { useStore } from "@/lib/store";
import { ErrorNotice, ModuleShell } from "@/components/ui";

export default function GovernancePage() {
  const { role } = useStore();
  const [audit, setAudit] = useState<any[]>([]); const [outbox, setOutbox] = useState<any[]>([]); const [err, setErr] = useState("");
  async function load() {
    setErr("");
    try { const [a, o] = await Promise.all([getJSON("/api/audit?limit=50"), getJSON("/api/outbox?limit=50")]); setAudit(a.audit || []); setOutbox(o.outbox || []); }
    catch (e: any) { setErr(String(e.message || e)); }
  }
  useEffect(() => { load(); }, []);
  return (
    <ModuleShell title="Governance — Audit Trail & Outbox Events" moduleCode="5.19 / 4.3" helpSlug="governance"
      purpose="Every project, scenario, approval and report action writes an Audit row (who, when, what) and an Outbox event in the same database transaction — the backbone for collaboration, commentary history and reproducible reporting. Current role: "
      standards={["ISO/IEC 25010 (maintainability/auditability)", "ISO/TS 14076 documentation"]}>
      <p className="lead" style={{ marginTop: -8 }}>Current role: <strong>{role}</strong>. Analysts create/edit, Reviewers comment and generate reports, Managers approve. Switch role in the top bar and try approving in Scenarios.</p>
      <ErrorNotice msg={err} />
      <div className="btnrow"><button className="secondary" onClick={load}>Refresh audit &amp; outbox</button></div>
      <div className="tablewrap"><table><caption>Audit trail (latest first)</caption>
        <thead><tr><th scope="col">When (UTC)</th><th scope="col">Actor</th><th scope="col">Action</th><th scope="col">Entity</th></tr></thead>
        <tbody>{audit.map((a: any, i: number) => <tr key={i}><th scope="row">{String(a.created_at).replace("T", " ").slice(0, 19)}</th><td>{a.actor}</td><td>{a.action}</td><td className="num">{String(a.entity).slice(0, 8)}…</td></tr>)}
          {!audit.length && <tr><th scope="row" colSpan={4}>No events yet — save a project in Scenarios.</th></tr>}</tbody></table></div>
      <div className="tablewrap"><table><caption>Outbox events (reliable cross-module notifications)</caption>
        <thead><tr><th scope="col">When (UTC)</th><th scope="col">Event type</th><th scope="col">Published</th><th scope="col">Payload</th></tr></thead>
        <tbody>{outbox.map((o: any, i: number) => <tr key={i}><th scope="row">{String(o.created_at).replace("T", " ").slice(0, 19)}</th><td>{o.event_type}</td><td className="num">{o.published}</td><td style={{ textAlign: "left", maxWidth: 420, overflow: "hidden", textOverflow: "ellipsis" }}>{o.payload}</td></tr>)}
          {!outbox.length && <tr><th scope="row" colSpan={4}>No events yet.</th></tr>}</tbody></table></div>
    </ModuleShell>
  );
}
