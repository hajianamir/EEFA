"use client";
import { useQuery } from "@tanstack/react-query";
import { flexRender, getCoreRowModel, useReactTable, type ColumnDef } from "@tanstack/react-table";
import { getJSON } from "@/lib/api";
import { useStore } from "@/lib/store";
import { ErrorNotice, ModuleShell } from "@/components/ui";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

type AuditRow = { id: string; actor: string; action: string; entity: string; created_at: string };
type OutboxRow = { id: string; event_type: string; payload: string; created_at: string; published: number | boolean; status?: string };

function fmtTime(v: string) {
  return String(v).replace("T", " ").slice(0, 19);
}

const auditColumns: ColumnDef<AuditRow>[] = [
  { accessorKey: "created_at", header: "When (UTC)", cell: ({ getValue }) => fmtTime(getValue() as string) },
  { accessorKey: "actor", header: "Actor" },
  { accessorKey: "action", header: "Action" },
  { accessorKey: "entity", header: "Entity", cell: ({ getValue }) => `${String(getValue()).slice(0, 8)}…` },
];

const outboxColumns: ColumnDef<OutboxRow>[] = [
  { accessorKey: "created_at", header: "When (UTC)", cell: ({ getValue }) => fmtTime(getValue() as string) },
  { accessorKey: "event_type", header: "Event type" },
  { accessorKey: "status", header: "Delivery status", cell: ({ row }) => row.original.status || (row.original.published ? "published" : "pending") },
  {
    accessorKey: "payload",
    header: "Payload",
    cell: ({ getValue }) => (
      <span className="block max-w-[420px] overflow-hidden text-ellipsis whitespace-nowrap" title={String(getValue())}>
        {String(getValue())}
      </span>
    ),
  },
];

function DataTable<T>({ caption, columns, data, emptyText }: { caption: string; columns: ColumnDef<T>[]; data: T[]; emptyText: string }) {
  // eslint-disable-next-line react-hooks/incompatible-library -- TanStack useReactTable instance is not memoizable; React Compiler is not enabled
  const table = useReactTable({ data, columns, getCoreRowModel: getCoreRowModel() });
  return (
    <div className="tablewrap" tabIndex={0} role="region" aria-label="Scrollable table region">
      <table>
        <caption>{caption}</caption>
        <thead>
          {table.getHeaderGroups().map((hg) => (
            <tr key={hg.id}>
              {hg.headers.map((h) => (
                <th key={h.id} scope="col">
                  {flexRender(h.column.columnDef.header, h.getContext())}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row) => (
            <tr key={row.id}>
              {row.getVisibleCells().map((c, i) =>
                i === 0 ? (
                  <th key={c.id} scope="row">
                    {flexRender(c.column.columnDef.cell, c.getContext())}
                  </th>
                ) : (
                  <td key={c.id}>{flexRender(c.column.columnDef.cell, c.getContext())}</td>
                ),
              )}
            </tr>
          ))}
          {!data.length && (
            <tr>
              <th scope="row" colSpan={columns.length}>
                {emptyText}
              </th>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

export default function GovernancePage() {
  const user = useStore((s) => s.user);
  const role = user?.role || "analyst";

  const auditQuery = useQuery({
    queryKey: ["audit"],
    queryFn: async () => (await getJSON<{ audit: AuditRow[] }>("/api/audit?limit=50")).audit,
  });
  const outboxQuery = useQuery({
    queryKey: ["outbox"],
    queryFn: async () => (await getJSON<{ outbox: OutboxRow[] }>("/api/outbox?limit=50")).outbox,
  });

  function refresh() {
    auditQuery.refetch();
    outboxQuery.refetch();
  }

  const loadError = (auditQuery.error || outboxQuery.error) as Error | null;

  return (
    <ModuleShell
      title="Governance — Audit Trail & Outbox Events"
      moduleCode="5.19 / 4.3"
      helpSlug="governance"
      purpose="Every project, scenario, approval and report action writes an Audit row (who, when, what) and an Outbox event in the same database transaction — the backbone for collaboration, commentary history and reproducible reporting."
      standards={["ISO/IEC 25010 (maintainability/auditability)", "ISO/TS 14076 documentation"]}
    >
      <p className="lead" style={{ marginTop: -8 }}>
        Signed in as <strong>{user?.username || "…"}</strong> ({role}). Analysts create/edit, Reviewers comment and generate reports, Managers approve —
        enforced by the server from your login token. Try approving in Scenarios to see a 403 recorded.
      </p>
      <ErrorNotice msg={loadError ? `Could not load governance data: ${loadError.message}` : ""} />
      <div className="btnrow">
        <Button variant="outline" onClick={refresh} disabled={auditQuery.isFetching || outboxQuery.isFetching}>
          {auditQuery.isFetching || outboxQuery.isFetching ? "Refreshing…" : "Refresh audit & outbox"}
        </Button>
      </div>
      <Tabs defaultValue="audit" className="mt-3">
        <TabsList aria-label="Governance records">
          <TabsTrigger value="audit">Audit trail</TabsTrigger>
          <TabsTrigger value="outbox">Outbox events</TabsTrigger>
        </TabsList>
        <TabsContent value="audit">
          <DataTable
            caption="Audit trail (latest first)"
            columns={auditColumns}
            data={auditQuery.data || []}
            emptyText={auditQuery.isPending ? "Loading audit trail…" : "No events yet — save a project in Scenarios."}
          />
        </TabsContent>
        <TabsContent value="outbox">
          <DataTable
            caption="Outbox events (reliable cross-module notifications; status: pending → published, or dead-letter)"
            columns={outboxColumns}
            data={outboxQuery.data || []}
            emptyText={outboxQuery.isPending ? "Loading outbox…" : "No events yet."}
          />
        </TabsContent>
      </Tabs>
    </ModuleShell>
  );
}
