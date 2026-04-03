import {
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ScatterChart,
  Scatter,
  ZAxis,
} from "recharts";
import { useCategories, useRiskDistribution, useAnomalies, useClusters } from "@/api";
import type { AnomalyRecord, ClusterInfo } from "@/api";
import { PageHeader, ChartCard, DataTable, PageLoader, ErrorState, EmptyState, RiskBadge } from "@/components";
import { formatDate } from "@/lib/utils";

const CATEGORY_COLORS: Record<string, string> = {
  brute_force: "#ef4444",
  credential_spray: "#f59e0b",
  interactive_intrusion: "#dc2626",
  recon_like: "#8b5cf6",
  bot_noise: "#6b7280",
  unknown: "#94a3b8",
};

const RISK_COLORS: Record<string, string> = {
  critical: "#dc2626",
  high: "#ef4444",
  medium: "#f59e0b",
  low: "#22c55e",
};

export default function AnalyticsPage() {
  const categories = useCategories();
  const riskDist = useRiskDistribution();
  const anomalies = useAnomalies(0.7, 30);
  const clusters = useClusters();

  return (
    <>
      <PageHeader title="Analytics" subtitle="ML-driven attack classification, risk distribution, anomalies, and clustering" />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2 mb-8">
        {/* Attack Categories */}
        <ChartCard title="Attack Categories">
          {categories.isLoading ? <PageLoader /> : categories.isError ? <ErrorState /> : !categories.data?.length ? <EmptyState /> : (
            <ResponsiveContainer width="100%" height={280}>
              <PieChart>
                <Pie
                  data={categories.data}
                  dataKey="count"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  outerRadius={100}
                  label={({ category, percent }: { category: string; percent: number }) =>
                    `${category} (${(percent * 100).toFixed(0)}%)`
                  }
                  labelLine
                  fontSize={11}
                >
                  {categories.data.map((c) => (
                    <Cell key={c.category} fill={CATEGORY_COLORS[c.category] ?? "#94a3b8"} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        {/* Risk Distribution */}
        <ChartCard title="Risk Distribution">
          {riskDist.isLoading ? <PageLoader /> : riskDist.isError ? <ErrorState /> : !riskDist.data?.length ? <EmptyState /> : (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={riskDist.data}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="risk_level" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {riskDist.data.map((d) => (
                    <Cell key={d.risk_level} fill={RISK_COLORS[d.risk_level] ?? "#94a3b8"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>
      </div>

      {/* Anomalies scatter */}
      <ChartCard title="Anomalies (score ≥ 0.7)" className="mb-8">
        {anomalies.isLoading ? <PageLoader /> : anomalies.isError ? <ErrorState /> : !anomalies.data?.length ? <EmptyState message="No anomalies detected" /> : (
          <>
            <ResponsiveContainer width="100%" height={260}>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="timestamp"
                  name="Time"
                  tickFormatter={(t: string) => new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                  tick={{ fontSize: 11 }}
                />
                <YAxis dataKey="anomaly_score" name="Score" domain={[0.5, 1]} tick={{ fontSize: 11 }} />
                <ZAxis range={[40, 200]} />
                <Tooltip
                  content={({ payload }) => {
                    if (!payload?.length) return null;
                    const d = payload[0].payload as AnomalyRecord;
                    return (
                      <div className="rounded-lg border bg-white p-3 shadow-lg text-xs space-y-1">
                        <p><strong>IP:</strong> {d.source_ip}</p>
                        <p><strong>Score:</strong> {d.anomaly_score.toFixed(3)}</p>
                        <p><strong>Type:</strong> {d.event_type ?? "—"}</p>
                        <p><strong>Time:</strong> {formatDate(d.timestamp)}</p>
                      </div>
                    );
                  }}
                />
                <Scatter data={anomalies.data} fill="#ef4444" />
              </ScatterChart>
            </ResponsiveContainer>
            <div className="mt-4">
              <DataTable
                columns={[
                  { key: "timestamp", header: "Time", render: (r: AnomalyRecord) => <span className="text-xs">{formatDate(r.timestamp)}</span> },
                  { key: "source_ip", header: "Source IP", render: (r: AnomalyRecord) => <span className="font-mono text-xs">{r.source_ip}</span> },
                  { key: "anomaly_score", header: "Score", render: (r: AnomalyRecord) => <span className="font-mono text-xs font-bold text-red-600">{r.anomaly_score.toFixed(3)}</span> },
                  { key: "event_type", header: "Event Type", render: (r: AnomalyRecord) => r.event_type ?? "—" },
                  { key: "command", header: "Command", render: (r: AnomalyRecord) => r.command ? <code className="text-xs">{r.command}</code> : "—" },
                ]}
                data={anomalies.data}
                keyFn={(r) => r.event_id}
              />
            </div>
          </>
        )}
      </ChartCard>

      {/* Clusters */}
      <ChartCard title="Behavior Clusters">
        {clusters.isLoading ? <PageLoader /> : clusters.isError ? <ErrorState /> : !clusters.data?.length ? <EmptyState message="No clusters formed" /> : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
            {clusters.data.map((c: ClusterInfo) => (
              <div key={c.cluster_id} className="rounded-lg border p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold">Cluster {c.cluster_id}</span>
                  <RiskBadge level={c.label} />
                </div>
                <p className="text-xs text-surface-500">{c.size} events</p>
                {c.top_ips.length > 0 && (
                  <div>
                    <span className="text-xs font-medium text-surface-400">Top IPs:</span>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {c.top_ips.map((ip) => (
                        <code key={ip} className="text-xs bg-surface-100 rounded px-1.5 py-0.5">{ip}</code>
                      ))}
                    </div>
                  </div>
                )}
                {c.common_commands.length > 0 && (
                  <div>
                    <span className="text-xs font-medium text-surface-400">Common Commands:</span>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {c.common_commands.map((cmd) => (
                        <code key={cmd} className="text-xs bg-surface-100 rounded px-1.5 py-0.5">{cmd}</code>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </ChartCard>
    </>
  );
}
