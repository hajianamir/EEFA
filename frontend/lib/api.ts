export async function postJSON(url: string, payload: any) {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ payload }) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) {
    const d: any = (j as any)?.detail;
    throw new Error(typeof d === "string" ? d : d?.message ? `${d.message}: ${(d.errors || []).join("; ")}` : `Request failed (${r.status})`);
  }
  return j;
}
export async function getJSON(url: string) {
  const r = await fetch(url); const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`Request failed (${r.status})`);
  return j;
}
