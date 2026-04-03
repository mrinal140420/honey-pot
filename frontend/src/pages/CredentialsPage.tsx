import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { useTopUsernames, useTopPasswords, useTopCombinations } from "@/api";
import type { CredentialPair } from "@/api";
import { PageHeader, ChartCard, DataTable, PageLoader, ErrorState, EmptyState } from "@/components";

export default function CredentialsPage() {
  const usernames = useTopUsernames(15);
  const passwords = useTopPasswords(15);
  const combos = useTopCombinations(20);

  return (
    <>
      <PageHeader title="Credentials" subtitle="Most targeted credential data from honeypot captures" />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2 mb-8">
        {/* Top Usernames */}
        <ChartCard title="Top Usernames">
          {usernames.isLoading ? <PageLoader /> : usernames.isError ? <ErrorState /> : !usernames.data?.length ? <EmptyState /> : (
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={usernames.data} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis dataKey="key" type="category" width={120} tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                <Bar dataKey="count" fill="#3b82f6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        {/* Top Passwords */}
        <ChartCard title="Top Passwords">
          {passwords.isLoading ? <PageLoader /> : passwords.isError ? <ErrorState /> : !passwords.data?.length ? <EmptyState /> : (
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={passwords.data} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis dataKey="key" type="category" width={120} tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                <Bar dataKey="count" fill="#8b5cf6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>
      </div>

      {/* Top Combinations table */}
      <div className="card p-0 overflow-hidden">
        <div className="px-6 py-4 border-b">
          <h3 className="text-sm font-semibold text-surface-700">Top Credential Combinations</h3>
        </div>
        {combos.isLoading ? (
          <PageLoader />
        ) : combos.isError ? (
          <ErrorState />
        ) : !combos.data?.length ? (
          <EmptyState />
        ) : (
          <DataTable
            columns={[
              { key: "username", header: "Username", render: (r: CredentialPair) => <code className="text-xs">{r.username}</code> },
              { key: "password", header: "Password", render: (r: CredentialPair) => <code className="text-xs">{r.password}</code> },
              { key: "count", header: "Count", render: (r: CredentialPair) => r.count },
            ]}
            data={combos.data}
            keyFn={(r) => `${r.username}:${r.password}`}
          />
        )}
      </div>
    </>
  );
}
