import { useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { useTopCommands, useSessions, useSession } from "@/api";
import type { SessionSummary } from "@/api";
import {
  PageHeader,
  ChartCard,
  DataTable,
  Pagination,
  Drawer,
  PageLoader,
  ErrorState,
  EmptyState,
} from "@/components";
import { formatDate } from "@/lib/utils";

export default function SessionsPage() {
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const commands = useTopCommands(15);
  const sessions = useSessions({ page, page_size: 25 });
  const detail = useSession(selectedId ?? "");

  const sessionColumns = [
    { key: "session_id", header: "Session", render: (r: SessionSummary) => <span className="font-mono text-xs">{r.session_id.slice(0, 12)}…</span> },
    { key: "source_ip", header: "Source IP", render: (r: SessionSummary) => <span className="font-mono text-xs">{r.source_ip}</span> },
    { key: "protocol", header: "Protocol", render: (r: SessionSummary) => r.protocol ?? "—" },
    { key: "start_time", header: "Started", render: (r: SessionSummary) => <span className="text-xs">{formatDate(r.start_time)}</span> },
    { key: "duration", header: "Duration", render: (r: SessionSummary) => r.duration_seconds != null ? `${r.duration_seconds.toFixed(1)}s` : "—" },
    { key: "event_count", header: "Events", render: (r: SessionSummary) => r.event_count },
    { key: "country", header: "Country", render: (r: SessionSummary) => r.country ?? "—" },
  ];

  return (
    <>
      <PageHeader title="Commands & Sessions" subtitle="Executed commands and attacker session analysis" />

      {/* Top commands chart */}
      <ChartCard title="Top Commands" className="mb-8">
        {commands.isLoading ? <PageLoader /> : commands.isError ? <ErrorState /> : !commands.data?.length ? <EmptyState /> : (
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={commands.data} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" tick={{ fontSize: 11 }} />
              <YAxis dataKey="key" type="category" width={200} tick={{ fontSize: 10 }} />
              <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
              <Bar dataKey="count" fill="#06b6d4" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </ChartCard>

      {/* Sessions table */}
      <div className="card p-0 overflow-hidden">
        <div className="px-6 py-4 border-b">
          <h3 className="text-sm font-semibold text-surface-700">Sessions</h3>
        </div>
        {sessions.isLoading ? (
          <PageLoader />
        ) : sessions.isError ? (
          <ErrorState message={sessions.error.message} />
        ) : !sessions.data?.items.length ? (
          <EmptyState message="No sessions recorded" />
        ) : (
          <>
            <DataTable
              columns={sessionColumns}
              data={sessions.data.items}
              keyFn={(r) => r.session_id}
              onRowClick={(r) => setSelectedId(r.session_id)}
            />
            <div className="border-t px-4 py-3">
              <Pagination page={page} pages={sessions.data.pages} onPageChange={setPage} />
            </div>
          </>
        )}
      </div>

      {/* Session detail drawer */}
      <Drawer
        open={!!selectedId}
        onClose={() => setSelectedId(null)}
        title={`Session: ${selectedId?.slice(0, 16)}…`}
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
                "Session ID": detail.data.session_id,
                "Source IP": detail.data.source_ip,
                "Protocol": detail.data.protocol,
                "Start": formatDate(detail.data.start_time),
                "End": formatDate(detail.data.end_time),
                "Duration": detail.data.duration_seconds != null ? `${detail.data.duration_seconds.toFixed(1)}s` : "—",
                "Events": detail.data.event_count,
                "Country": detail.data.country,
              }).map(([label, value]) => (
                <div key={label} className="flex justify-between border-b pb-2">
                  <dt className="font-medium text-surface-500">{label}</dt>
                  <dd className="text-right font-mono">{String(value ?? "—")}</dd>
                </div>
              ))}
            </dl>

            {detail.data.commands.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold uppercase text-surface-500 mb-2">Commands</h4>
                <div className="space-y-1 rounded-lg bg-surface-900 p-3">
                  {detail.data.commands.map((cmd, i) => (
                    <div key={i} className="font-mono text-xs text-green-400">
                      <span className="text-surface-500 mr-2">$</span>{cmd}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {detail.data.credentials_attempted.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold uppercase text-surface-500 mb-2">Credentials Attempted</h4>
                <div className="space-y-1">
                  {detail.data.credentials_attempted.map((c, i) => (
                    <div key={i} className="flex gap-2 text-xs">
                      <code className="badge bg-surface-100">{Object.keys(c)[0]}</code>
                      <span className="text-surface-400">→</span>
                      <code className="badge bg-surface-100">{Object.values(c)[0]}</code>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : null}
      </Drawer>
    </>
  );
}
