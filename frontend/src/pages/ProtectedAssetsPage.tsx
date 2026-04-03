import { useMemo, useState } from "react";
import {
  useAssets,
  useCreateAsset,
  useUpdateAsset,
  useDeleteAsset,
} from "@/api";
import type {
  ProtectedAsset,
  ProtectedAssetCreate,
  ProtectedAssetUpdate,
} from "@/api";
import {
  PageHeader,
  DataTable,
  Pagination,
  PageLoader,
  ErrorState,
  EmptyState,
} from "@/components";
import { formatDate } from "@/lib/utils";

type AssetStatus = "active" | "paused" | "decommissioned";

const STATUSES: AssetStatus[] = ["active", "paused", "decommissioned"];

export default function ProtectedAssetsPage() {
  const [page, setPage] = useState(1);
  const [showForm, setShowForm] = useState(false);
  const [statusFilter, setStatusFilter] = useState<string | undefined>(undefined);
  const [protectedPortsInput, setProtectedPortsInput] = useState("22");

  function parseProtectedPorts(value: string): number[] {
    const ports = value
      .split(",")
      .map((port) => Number.parseInt(port.trim(), 10))
      .filter((port) => Number.isFinite(port) && port > 0 && port <= 65535);
    return ports.length ? ports : [22];
  }

  const [form, setForm] = useState<ProtectedAssetCreate>({
    name: "",
    server_ip: "",
    honeypot_ip: "",
    protected_ports: [22],
    environment: "production",
    status: "active",
    notes: "",
  });

  const assets = useAssets(
    { page, page_size: 20 },
    statusFilter ? { status: statusFilter } : {}
  );
  const createAsset = useCreateAsset();
  const updateAsset = useUpdateAsset();
  const deleteAsset = useDeleteAsset();

  const columns = useMemo(
    () => [
      {
        key: "name",
        header: "Asset",
        render: (r: ProtectedAsset) => (
          <div>
            <div className="font-medium">{r.name}</div>
            <div className="text-xs text-surface-500">{r.environment}</div>
          </div>
        ),
      },
      {
        key: "server_ip",
        header: "Server IP",
        render: (r: ProtectedAsset) => (
          <span className="font-mono text-xs">{r.server_ip}</span>
        ),
      },
      {
        key: "honeypot_ip",
        header: "Honeypot IP",
        render: (r: ProtectedAsset) => (
          <span className="font-mono text-xs">{r.honeypot_ip || "—"}</span>
        ),
      },
      {
        key: "ports",
        header: "Ports",
        render: (r: ProtectedAsset) => r.protected_ports.join(", "),
      },
      {
        key: "status",
        header: "Status",
        render: (r: ProtectedAsset) => {
          const style =
            r.status === "active"
              ? "bg-green-100 text-green-800"
              : r.status === "paused"
              ? "bg-amber-100 text-amber-800"
              : "bg-surface-200 text-surface-700";
          return <span className={`badge ${style}`}>{r.status}</span>;
        },
      },
      {
        key: "updated_at",
        header: "Updated",
        render: (r: ProtectedAsset) => (
          <span className="text-xs">{formatDate(r.updated_at)}</span>
        ),
      },
      {
        key: "actions",
        header: "Actions",
        render: (r: ProtectedAsset) => (
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => {
                const next: AssetStatus =
                  r.status === "active" ? "paused" : "active";
                updateAsset.mutate({
                  assetId: r.asset_id,
                  req: { status: next } as ProtectedAssetUpdate,
                });
              }}
              disabled={updateAsset.isPending}
              className="rounded border px-2 py-1 text-xs hover:bg-surface-50 disabled:opacity-50"
            >
              {r.status === "active" ? "Pause" : "Activate"}
            </button>
            <button
              type="button"
              onClick={() => deleteAsset.mutate(r.asset_id)}
              disabled={deleteAsset.isPending}
              className="rounded border border-red-200 px-2 py-1 text-xs text-red-700 hover:bg-red-50 disabled:opacity-50"
            >
              Remove
            </button>
          </div>
        ),
      },
    ],
    [deleteAsset, updateAsset]
  );

  function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    createAsset.mutate(
      {
        ...form,
        protected_ports: parseProtectedPorts(protectedPortsInput),
        honeypot_ip: form.honeypot_ip || null,
        notes: form.notes || null,
      },
      {
        onSuccess: () => {
          setPage(1);
          setShowForm(false);
          setForm({
            name: "",
            server_ip: "",
            honeypot_ip: "",
            protected_ports: [22],
            environment: "production",
            status: "active",
            notes: "",
          });
          setProtectedPortsInput("22");
        },
      }
    );
  }

  return (
    <>
      <PageHeader
        title="Protected Assets"
        subtitle="Register real servers and attach honeypot monitoring dynamically"
        action={
          <div className="flex items-center gap-2">
            <select
              value={statusFilter ?? ""}
              onChange={(e) => {
                setStatusFilter(e.target.value || undefined);
                setPage(1);
              }}
              className="rounded-lg border px-3 py-2 text-xs"
            >
              <option value="">All statuses</option>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <button
              onClick={() => {
                setShowForm((v) => {
                  const next = !v;
                  if (next) {
                    setProtectedPortsInput("22");
                  }
                  return next;
                });
              }}
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-700"
            >
              {showForm ? "Cancel" : "Add Asset"}
            </button>
          </div>
        }
      />

      {showForm && (
        <form onSubmit={handleCreate} className="card mb-6 space-y-4">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            <div>
              <label className="text-xs font-medium text-surface-500">Asset Name</label>
              <input
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="mt-1 block w-full rounded-lg border px-3 py-2 text-sm"
                placeholder="Payments SSH Gateway"
              />
            </div>
            <div>
              <label className="text-xs font-medium text-surface-500">Server IP</label>
              <input
                required
                type="text"
                inputMode="decimal"
                value={form.server_ip}
                onChange={(e) => setForm({ ...form, server_ip: e.target.value })}
                className="mt-1 block w-full rounded-lg border px-3 py-2 font-mono text-sm"
                placeholder="10.10.1.24"
                pattern="^(?:\d{1,3}\.){3}\d{1,3}$|^(?:[A-Fa-f0-9]{1,4}:){1,7}[A-Fa-f0-9]{1,4}$"
                title="Enter a valid IPv4 or IPv6 address"
              />
              <p className="mt-1 text-xs text-surface-400">IPv4 or IPv6 address</p>
            </div>
            <div>
              <label className="text-xs font-medium text-surface-500">Honeypot IP</label>
              <input
                type="text"
                inputMode="decimal"
                value={form.honeypot_ip ?? ""}
                onChange={(e) => setForm({ ...form, honeypot_ip: e.target.value })}
                className="mt-1 block w-full rounded-lg border px-3 py-2 font-mono text-sm"
                placeholder="10.10.1.50"
                pattern="^(?:\d{1,3}\.){3}\d{1,3}$|^(?:[A-Fa-f0-9]{1,4}:){1,7}[A-Fa-f0-9]{1,4}$"
                title="Enter a valid IPv4 or IPv6 address"
              />
              <p className="mt-1 text-xs text-surface-400">IPv4 or IPv6 address, optional</p>
            </div>
            <div>
              <label className="text-xs font-medium text-surface-500">Protected Ports</label>
              <input
                value={protectedPortsInput}
                onChange={(e) => setProtectedPortsInput(e.target.value)}
                className="mt-1 block w-full rounded-lg border px-3 py-2 text-sm"
                placeholder="22,3389"
                title="Enter one or more ports separated by commas"
              />
              <p className="mt-1 text-xs text-surface-400">Comma-separated ports. Example: 22,3389,8080</p>
            </div>
            <div>
              <label className="text-xs font-medium text-surface-500">Environment</label>
              <input
                value={form.environment}
                onChange={(e) => setForm({ ...form, environment: e.target.value })}
                className="mt-1 block w-full rounded-lg border px-3 py-2 text-sm"
                placeholder="production"
              />
            </div>
            <div>
              <label className="text-xs font-medium text-surface-500">Status</label>
              <select
                value={form.status}
                onChange={(e) =>
                  setForm({ ...form, status: e.target.value as AssetStatus })
                }
                className="mt-1 block w-full rounded-lg border px-3 py-2 text-sm"
              >
                {STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="text-xs font-medium text-surface-500">Notes</label>
            <textarea
              value={form.notes ?? ""}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              rows={3}
              className="mt-1 block w-full rounded-lg border px-3 py-2 text-sm"
              placeholder="Any routing/firewall context for this protected server"
            />
          </div>
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={createAsset.isPending}
              className="rounded-lg bg-brand-600 px-5 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {createAsset.isPending ? "Saving…" : "Save Asset"}
            </button>
          </div>
        </form>
      )}

      {(createAsset.isError || updateAsset.isError || deleteAsset.isError) && (
        <div className="mb-4">
          <ErrorState
            message={
              createAsset.error?.message ||
              updateAsset.error?.message ||
              deleteAsset.error?.message ||
              "Asset operation failed"
            }
          />
        </div>
      )}

      {assets.isLoading ? (
        <PageLoader />
      ) : assets.isError ? (
        <ErrorState message={assets.error.message} />
      ) : !assets.data?.items.length ? (
        <EmptyState message="No protected assets registered yet" />
      ) : (
        <div className="card p-0 overflow-hidden">
          <DataTable columns={columns} data={assets.data.items} keyFn={(r) => r.asset_id} />
          <div className="border-t px-4 py-3">
            <Pagination page={page} pages={assets.data.pages} onPageChange={setPage} />
          </div>
        </div>
      )}
    </>
  );
}
