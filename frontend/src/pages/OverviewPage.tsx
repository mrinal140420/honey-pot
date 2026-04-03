import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  Shield,
  Globe,
  Users,
  Server,
  Activity,
} from "lucide-react";
import { useOverview, useTimeline, useTopIps, useTopCountries, useTopServices } from "@/api";
import { PageHeader, KpiCard, ChartCard, PageLoader, ErrorState, EmptyState } from "@/components";
import { formatNumber } from "@/lib/utils";

const BASE = "/projects/honeyshield";
const PIE_COLORS = ["#3b82f6", "#8b5cf6", "#06b6d4", "#f59e0b", "#ef4444", "#10b981", "#ec4899", "#6366f1"];

export default function OverviewPage() {
  const overview = useOverview();
  const timeline = useTimeline("hour");
  const topIps = useTopIps(5);
  const topCountries = useTopCountries(5);
  const topServices = useTopServices(5);

  if (overview.isLoading) return <PageLoader />;
  if (overview.isError) return <ErrorState message={overview.error.message} />;

  const stats = overview.data!;

  return (
    <>
      <PageHeader title="Overview" subtitle="Real-time honeypot monitoring dashboard" />

      {/* KPI strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5 mb-8">
        <KpiCard title="Total Attacks" value={formatNumber(stats.total_attacks)} icon={<Shield className="h-6 w-6" />} to={`${BASE}/attacks`} />
        <KpiCard title="Unique IPs" value={formatNumber(stats.unique_ips)} icon={<Users className="h-6 w-6" />} to={`${BASE}/intelligence`} />
        <KpiCard title="Countries" value={formatNumber(stats.unique_countries)} icon={<Globe className="h-6 w-6" />} to={`${BASE}/intelligence`} />
        <KpiCard title="Sessions" value={formatNumber(stats.unique_sessions)} icon={<Activity className="h-6 w-6" />} to={`${BASE}/sessions`} />
        <KpiCard title="Services" value={formatNumber(stats.active_services)} icon={<Server className="h-6 w-6" />} to={`${BASE}/analytics`} />
      </div>

      {/* Timeline chart */}
      <ChartCard title="Attack Timeline (hourly)" className="mb-8">
        {timeline.isLoading ? (
          <div className="h-64 flex items-center justify-center"><PageLoader /></div>
        ) : !timeline.data?.length ? (
          <EmptyState message="No timeline data" />
        ) : (
          <ResponsiveContainer width="100%" height={280}>
            <AreaChart data={timeline.data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                dataKey="timestamp"
                tickFormatter={(t: string) => new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                tick={{ fontSize: 11 }}
              />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip
                labelFormatter={(t: string) => new Date(t).toLocaleString()}
                contentStyle={{ fontSize: 12, borderRadius: 8 }}
              />
              <Area type="monotone" dataKey="count" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.15} strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </ChartCard>

      {/* Bottom row: top IPs, countries, services */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Top IPs – bar chart */}
        <ChartCard title="Top Source IPs">
          {topIps.isLoading ? <PageLoader /> : !topIps.data?.length ? <EmptyState /> : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={topIps.data} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis dataKey="key" type="category" width={110} tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                <Bar dataKey="count" fill="#3b82f6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        {/* Top Countries – pie chart */}
        <ChartCard title="Top Countries">
          {topCountries.isLoading ? <PageLoader /> : !topCountries.data?.length ? <EmptyState /> : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={topCountries.data}
                  dataKey="count"
                  nameKey="key"
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  label={({ key }: { key: string }) => key}
                  labelLine={false}
                  fontSize={11}
                >
                  {topCountries.data.map((_, i) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        {/* Top Services – bar chart */}
        <ChartCard title="Top Services">
          {topServices.isLoading ? <PageLoader /> : !topServices.data?.length ? <EmptyState /> : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={topServices.data} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis dataKey="key" type="category" width={80} tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                <Bar dataKey="count" fill="#8b5cf6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>
      </div>
    </>
  );
}
