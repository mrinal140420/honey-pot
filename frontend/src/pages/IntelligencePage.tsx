import { useState } from "react";
import { useProfiles, useProfile, useBlacklistMutation } from "@/api";
import type { AttackerProfile } from "@/api";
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

export default function IntelligencePage() {
  const [page, setPage] = useState(1);
  const [filterBl, setFilterBl] = useState<boolean | undefined>(undefined);
  const [selectedIp, setSelectedIp] = useState<string | null>(null);

  const list = useProfiles({ page, page_size: 30 }, filterBl !== undefined ? { blacklisted: filterBl } : {});
  const detail = useProfile(selectedIp ?? "");
  const blacklistMut = useBlacklistMutation();

  const columns = [
    { key: "source_ip", header: "IP Address", render: (r: AttackerProfile) => <span className="font-mono text-xs">{r.source_ip}</span> },
    { key: "total_attacks", header: "Attacks", render: (r: AttackerProfile) => r.total_attacks },
    { key: "total_sessions", header: "Sessions", render: (r: AttackerProfile) => r.total_sessions },
    { key: "countries", header: "Countries", render: (r: AttackerProfile) => r.countries.join(", ") || "—" },
    { key: "services", header: "Services", render: (r: AttackerProfile) => r.services_targeted.join(", ") || "—" },
    { key: "risk", header: "Risk", render: (r: AttackerProfile) => <RiskBadge level={r.risk_level} /> },
    {
      key: "blacklisted",
      header: "Blacklisted",
      render: (r: AttackerProfile) => (
        <span className={`badge ${r.blacklisted ? "bg-red-100 text-red-800" : "bg-surface-100 text-surface-500"}`}>
          {r.blacklisted ? "Yes" : "No"}
        </span>
      ),
    },
    { key: "last_seen", header: "Last Seen", render: (r: AttackerProfile) => <span className="text-xs">{formatDate(r.last_seen)}</span> },
  ];

  return (
    <>
      <PageHeader
        title="IP Intelligence"
        subtitle="Attacker profiles and blacklist management"
        action={
          <div className="flex gap-2">
            {([undefined, true, false] as const).map((v) => (
              <button
                key={String(v)}
                onClick={() => { setFilterBl(v); setPage(1); }}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${filterBl === v ? "bg-brand-600 text-white" : "border text-surface-700 hover:bg-surface-100"}`}
              >
                {v === undefined ? "All" : v ? "Blacklisted" : "Clean"}
              </button>
            ))}
          </div>
        }
      />

      {list.isLoading ? (
        <PageLoader />
      ) : list.isError ? (
        <ErrorState message={list.error.message} />
      ) : !list.data?.items.length ? (
        <EmptyState message="No attacker profiles found" />
      ) : (
        <div className="card p-0 overflow-hidden">
          <DataTable
            columns={columns}
            data={list.data.items}
            keyFn={(r) => r.source_ip}
            onRowClick={(r) => setSelectedIp(r.source_ip)}
          />
          <div className="border-t px-4 py-3">
            <Pagination page={page} pages={list.data.pages} onPageChange={setPage} />
          </div>
        </div>
      )}

      <Drawer
        open={!!selectedIp}
        onClose={() => setSelectedIp(null)}
        title={`Profile: ${selectedIp}`}
        wide
      >
        {detail.isLoading ? (
          <PageLoader />
        ) : detail.isError ? (
          <ErrorState message={detail.error.message} />
        ) : detail.data ? (
          <div className="space-y-6">
            <dl className="space-y-3 text-sm">
              {Object.entries({
                "IP": detail.data.source_ip,
                "First Seen": formatDate(detail.data.first_seen),
                "Last Seen": formatDate(detail.data.last_seen),
                "Total Attacks": detail.data.total_attacks,
                "Total Sessions": detail.data.total_sessions,
                "Risk Level": detail.data.risk_level ?? "—",
                "Countries": detail.data.countries.join(", ") || "—",
                "Services": detail.data.services_targeted.join(", ") || "—",
              }).map(([label, value]) => (
                <div key={label} className="flex justify-between border-b pb-2">
                  <dt className="font-medium text-surface-500">{label}</dt>
                  <dd className="text-right font-mono">{String(value)}</dd>
                </div>
              ))}
            </dl>

            {/* Usernames & Commands */}
            {detail.data.usernames_tried.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold uppercase text-surface-500 mb-2">Usernames Tried</h4>
                <div className="flex flex-wrap gap-1">
                  {detail.data.usernames_tried.slice(0, 20).map((u) => (
                    <code key={u} className="badge bg-surface-100 text-surface-700 text-xs">{u}</code>
                  ))}
                </div>
              </div>
            )}
            {detail.data.commands_executed.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold uppercase text-surface-500 mb-2">Commands Executed</h4>
                <div className="flex flex-wrap gap-1">
                  {detail.data.commands_executed.slice(0, 20).map((c) => (
                    <code key={c} className="badge bg-surface-100 text-surface-700 text-xs">{c}</code>
                  ))}
                </div>
              </div>
            )}

            {/* Blacklist toggle */}
            <div className="border-t pt-4">
              <button
                onClick={() => {
                  if (!detail.data) return;
                  blacklistMut.mutate({
                    ip: detail.data.source_ip,
                    update: { blacklisted: !detail.data.blacklisted },
                  });
                }}
                disabled={blacklistMut.isPending}
                className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
                  detail.data.blacklisted
                    ? "bg-green-600 text-white hover:bg-green-700"
                    : "bg-red-600 text-white hover:bg-red-700"
                } disabled:opacity-50`}
              >
                {detail.data.blacklisted ? "Remove from Blacklist" : "Add to Blacklist"}
              </button>
            </div>
          </div>
        ) : null}
      </Drawer>
    </>
  );
}
