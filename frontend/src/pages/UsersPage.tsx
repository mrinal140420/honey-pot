import { useMemo, useState } from "react";
import { useCreateUser, useResetUserPassword, useUsers } from "@/api";
import type { UserRole, UserSummary } from "@/api";
import { DataTable, Drawer, EmptyState, ErrorState, PageHeader, PageLoader } from "@/components";
import { formatDate } from "@/lib/utils";

const ROLES: UserRole[] = ["viewer", "analyst", "operator", "admin"];

export default function UsersPage() {
  const users = useUsers();
  const createUser = useCreateUser();
  const resetPassword = useResetUserPassword();
  const [resetUser, setResetUser] = useState<UserSummary | null>(null);
  const [resetPasswordValue, setResetPasswordValue] = useState("");
  const [form, setForm] = useState({
    username: "",
    password: "",
    role: "viewer" as UserRole,
  });

  const columns = useMemo(
    () => [
      {
        key: "username",
        header: "Username",
        render: (row: UserSummary) => <span className="font-medium">{row.username}</span>,
      },
      {
        key: "roles",
        header: "Roles",
        render: (row: UserSummary) => row.roles.join(", "),
      },
      {
        key: "status",
        header: "Status",
        render: (row: UserSummary) => (
          <div className="flex flex-wrap gap-2">
            <span className={`badge ${row.is_active ? "bg-green-100 text-green-800" : "bg-surface-200 text-surface-700"}`}>
              {row.is_active ? "active" : "inactive"}
            </span>
            {row.must_change_password && (
              <span className="badge bg-amber-100 text-amber-800">must change password</span>
            )}
          </div>
        ),
      },
      {
        key: "created_at",
        header: "Created",
        render: (row: UserSummary) => <span className="text-xs">{formatDate(row.created_at ?? null)}</span>,
      },
      {
        key: "last_login_at",
        header: "Last Login",
        render: (row: UserSummary) => <span className="text-xs">{formatDate(row.last_login_at ?? null)}</span>,
      },
      {
        key: "actions",
        header: "Actions",
        render: (row: UserSummary) => (
          <button
            type="button"
            onClick={() => {
              setResetUser(row);
              setResetPasswordValue("");
            }}
            disabled={resetPassword.isPending}
            className="rounded-lg border border-surface-300 px-3 py-1.5 text-xs font-medium hover:bg-surface-50 disabled:opacity-50"
          >
            Reset Password
          </button>
        ),
      },
    ],
    [resetPassword]
  );

  function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    createUser.mutate(
      {
        username: form.username.trim(),
        password: form.password,
        roles: [form.role],
      },
      {
        onSuccess: () => {
          setForm({ username: "", password: "", role: "viewer" });
        },
      }
    );
  }

  function handleResetPassword(e: React.FormEvent) {
    e.preventDefault();
    if (!resetUser) return;
    resetPassword.mutate(
      {
        username: resetUser.username,
        req: { password: resetPasswordValue },
      },
      {
        onSuccess: () => {
          setResetUser(null);
          setResetPasswordValue("");
        },
      }
    );
  }

  return (
    <>
      <PageHeader
        title="User Management"
        subtitle="Create accounts and manage user access and permissions"
      />

      {/* Create User Form */}
      <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-4 sm:p-6 mb-6">
        <h2 className="text-lg font-semibold text-slate-900 mb-4">Create New User</h2>
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">Username</label>
              <input
                required
                value={form.username}
                onChange={(e) => setForm((prev) => ({ ...prev, username: e.target.value }))}
                className="w-full px-4 py-2 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-transparent transition text-sm"
                placeholder="john.doe"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">Temporary Password</label>
              <input
                required
                type="password"
                minLength={8}
                value={form.password}
                onChange={(e) => setForm((prev) => ({ ...prev, password: e.target.value }))}
                className="w-full px-4 py-2 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-transparent transition text-sm"
                placeholder="Min. 8 chars"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">Role</label>
              <select
                value={form.role}
                onChange={(e) => setForm((prev) => ({ ...prev, role: e.target.value as UserRole }))}
                className="w-full px-4 py-2 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-transparent transition text-sm bg-white"
              >
                {ROLES.map((role) => (
                  <option key={role} value={role}>
                    {role.charAt(0).toUpperCase() + role.slice(1)}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex items-end">
              <button
                type="submit"
                disabled={createUser.isPending}
                className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-700 disabled:cursor-not-allowed text-white font-semibold rounded-lg transition text-sm"
              >
                {createUser.isPending ? "Creating..." : "Create User"}
              </button>
            </div>
          </div>
          <p className="text-xs text-slate-600">
            New users must change their password on first login.
          </p>
        </form>
      </div>

      {/* Error Messages */}
      {createUser.isError && (
        <div className="mb-4 p-4 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
          {createUser.error.message}
        </div>
      )}

      {resetPassword.isError && (
        <div className="mb-4 p-4 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
          {resetPassword.error.message}
        </div>
      )}

      {/* Users Table */}

      <Drawer
        open={!!resetUser}
        onClose={() => {
          setResetUser(null);
          setResetPasswordValue("");
        }}
        title={`Reset password${resetUser ? ` for ${resetUser.username}` : ""}`}
        wide
      >
        <form onSubmit={handleResetPassword} className="space-y-4">
          <div className="rounded-xl border border-brand-200 bg-brand-50 p-4 text-sm text-surface-700">
            This will issue a new temporary password and force a password change at the user’s next login.
          </div>
          <div>
            <label className="text-xs font-medium text-surface-500">Temporary Password</label>
            <input
              required
              type="password"
              minLength={8}
              value={resetPasswordValue}
              onChange={(e) => setResetPasswordValue(e.target.value)}
              className="mt-1 block w-full rounded-lg border px-3 py-2 text-sm"
              placeholder="At least 8 characters"
            />
          </div>
          <div className="flex items-center justify-end gap-3">
            <button
              type="button"
              onClick={() => {
                setResetUser(null);
                setResetPasswordValue("");
              }}
              className="rounded-lg border border-surface-300 px-4 py-2 text-sm font-medium hover:bg-surface-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={resetPassword.isPending}
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {resetPassword.isPending ? "Resetting..." : "Reset Password"}
            </button>
          </div>
        </form>
      </Drawer>

      {users.isLoading ? (
        <PageLoader />
      ) : users.isError ? (
        <ErrorState message={users.error.message} />
      ) : !users.data?.length ? (
        <EmptyState message="No users found" />
      ) : (
        <div className="card p-0 overflow-hidden">
          <DataTable columns={columns} data={users.data} keyFn={(row) => row.username} />
        </div>
      )}
    </>
  );
}
