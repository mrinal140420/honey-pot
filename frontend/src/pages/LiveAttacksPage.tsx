import { useState } from "react";
import { useAttacks, useAttacksLive, useAttack } from "@/api";
import type { AttackSummary } from "@/api";
import {
  PageHeader,
  DataTable,
  Pagination,
  Drawer,
  RiskBadge,
  PageLoader,
  ErrorState,
  EmptyState,
} from "@/components";
import { formatDate } from "@/lib/utils";

export default function LiveAttacksPage() {
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [mode, setMode] = useState<"live" | "all">("live");
  const [sourceIp, setSourceIp] = useState("");
  const [service, setService] = useState("");
  const [draftSourceIp, setDraftSourceIp] = useState("");
  const [draftService, setDraftService] = useState("");

  const filters = {
    source_ip: sourceIp.trim() || undefined,
    service: service.trim() || undefined,
  };

  const live = useAttacksLive(30, filters);
  const paginated = useAttacks({ page, page_size: 30 }, filters);
  const detail = useAttack(selectedId ?? "");

  const query = mode === "live" ? live : paginated;
  const data = mode === "live" ? (live.data ?? []) : (paginated.data?.items ?? []);

  const columns = [
    { key: "timestamp", header: "Time", render: (r: AttackSummary) => <span className="text-xs font-mono">{formatDate(r.timestamp)}</span> },
    { key: "source_ip", header: "Source IP", render: (r: AttackSummary) => <span className="font-mono text-xs">{r.source_ip}</span> },
    { key: "country", header: "Country", render: (r: AttackSummary) => r.country ?? "—" },
    { key: "service", header: "Service", render: (r: AttackSummary) => r.service ?? "—" },
    { key: "event_type", header: "Event", render: (r: AttackSummary) => r.event_type ?? "—" },
    { key: "username", header: "Username", render: (r: AttackSummary) => r.username ? <code className="text-xs">{r.username}</code> : "—" },
    { key: "command", header: "Command", render: (r: AttackSummary) => r.command ? <code className="text-xs truncate max-w-[180px] block">{r.command}</code> : "—" },
    { key: "risk", header: "Risk", render: (r: AttackSummary) => <RiskBadge level={r.ml?.risk_level} /> },
  ];

  function applyFilters(e: React.FormEvent) {
    e.preventDefault();
    setSourceIp(draftSourceIp);
    setService(draftService);
    setPage(1);
  }

  function resetFilters() {
    setDraftSourceIp("");
    setDraftService("");
    setSourceIp("");
    setService("");
    setPage(1);
  }

  return (
    <>
      <PageHeader
        title="Live Attacks"
        subtitle={mode === "live" ? "Auto-refreshes every 5s" : "All attack events"}
        action={
          <div className="flex flex-col gap-3 lg:items-end">
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setMode("live")}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${mode === "live" ? "bg-brand-600 text-white" : "border text-surface-700 hover:bg-surface-100"}`}
              >
                Live Feed
              </button>
              <button
                type="button"
                onClick={() => setMode("all")}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${mode === "all" ? "bg-brand-600 text-white" : "border text-surface-700 hover:bg-surface-100"}`}
              >
                All Events
              </button>
            </div>
            <form onSubmit={applyFilters} className="flex flex-wrap items-end gap-2 rounded-xl border bg-white p-3 shadow-sm">
              <label className="block">
                <span className="mb-1 block text-xs font-medium text-surface-500">Source IP</span>
                <input
                  value={draftSourceIp}
                  onChange={(e) => setDraftSourceIp(e.target.value)}
                  placeholder="185.220.101.77"
                  className="w-44 rounded-lg border px-3 py-2 font-mono text-sm"
                />
              </label>
              <label className="block">
                <span className="mb-1 block text-xs font-medium text-surface-500">Service</span>
                <input
                  value={draftService}
                  onChange={(e) => setDraftService(e.target.value)}
                  placeholder="ssh"
                  className="w-28 rounded-lg border px-3 py-2 text-sm"
                />
              </label>
              <button
                type="submit"
                className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-700"
              >
                Apply
              </button>
              <button
                type="button"
                onClick={resetFilters}
                className="rounded-lg border px-4 py-2 text-sm font-medium text-surface-700 transition hover:bg-surface-50"
              >
                Reset
              </button>
            </form>
          </div>
        }
      />

      {query.isLoading ? (
        <PageLoader />
      ) : query.isError ? (
        <ErrorState message={query.error?.message} />
      ) : !data.length ? (
        <EmptyState message="No attack events recorded yet" />
      ) : (
        <div className="card p-0 overflow-hidden">
          <DataTable
            columns={columns}
            data={data}
            keyFn={(r) => r.event_id}
            onRowClick={(r) => setSelectedId(r.event_id)}
          />
          {mode === "all" && paginated.data && (
            <div className="border-t px-4 py-3">
              <Pagination
                page={page}
                pages={paginated.data.pages}
                onPageChange={setPage}
              />
            </div>
          )}
        </div>
      )}

      {/* Detail drawer */}
      <Drawer
        open={!!selectedId}
        onClose={() => setSelectedId(null)}
        title="Attack Detail"
        wide
      >
        {detail.isLoading ? (
          <PageLoader />
        ) : detail.isError ? (
          <ErrorState message={detail.error.message} />
        ) : detail.data ? (
          <dl className="space-y-3 text-sm">
            {Object.entries({
              "Event ID": detail.data.event_id,
              "Timestamp": formatDate(detail.data.timestamp),
              "Source IP": detail.data.source_ip,
              "Source Port": detail.data.source_port,
              "Country": detail.data.country,
              "City": detail.data.city,
              "Service": detail.data.service,
              "Event Type": detail.data.event_type,
              "Username": detail.data.username,
              "Password": detail.data.password,
              "Command": detail.data.command,
              "Session ID": detail.data.session_id,
              "Risk Score": detail.data.ml?.risk_score,
              "Risk Level": detail.data.ml?.risk_level,
              "Attack Category": detail.data.ml?.attack_category,
              "Anomaly Score": detail.data.ml?.anomaly_score,
              "Cluster ID": detail.data.ml?.cluster_id,
            }).map(([label, value]) => (
              <div key={label} className="flex justify-between border-b pb-2">
                <dt className="font-medium text-surface-500">{label}</dt>
                <dd className="text-right font-mono">
                  {value !== null && value !== undefined ? String(value) : "—"}
                </dd>
              </div>
            ))}
          </dl>
        ) : null}
      </Drawer>
    </>
  );
}
