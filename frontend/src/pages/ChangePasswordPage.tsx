import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useChangePassword } from "@/api";
import { useAuth } from "@/auth";
import { Lock } from "lucide-react";

const BASE = "/projects/honeyshield";

export default function ChangePasswordPage() {
  const auth = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const changePassword = useChangePassword();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (newPassword.length < 8) {
      setError("New password must be at least 8 characters");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("New password and confirmation do not match");
      return;
    }

    try {
      await changePassword.mutateAsync({
        current_password: currentPassword,
        new_password: newPassword,
      });
      await auth.refreshPrincipal();
      const state = location.state as { from?: string } | null;
      navigate(state?.from || BASE, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password change failed");
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 flex items-center justify-center px-4 sm:px-6 lg:px-8">
      <div className="w-full max-w-md">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="flex justify-center mb-4">
            <div className="flex items-center justify-center w-12 h-12 rounded-lg bg-blue-600">
              <Lock className="h-7 w-7 text-white" />
            </div>
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold text-white mb-2">
            Update Your Password
          </h1>
          <p className="text-slate-300">
            Your account requires a secure new password before continuing.
          </p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="bg-white rounded-lg shadow-md p-6 sm:p-8 space-y-5">
          {/* Current Password */}
          <div>
            <label htmlFor="current" className="block text-sm font-medium text-slate-900 mb-2">
              Current Password
            </label>
            <input
              id="current"
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="w-full px-4 py-3 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-transparent transition"
              autoComplete="current-password"
              required
            />
          </div>

          {/* New Password */}
          <div>
            <label htmlFor="new" className="block text-sm font-medium text-slate-900 mb-2">
              New Password (min. 8 characters)
            </label>
            <input
              id="new"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full px-4 py-3 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-transparent transition"
              autoComplete="new-password"
              minLength={8}
              required
            />
          </div>

          {/* Confirm Password */}
          <div>
            <label htmlFor="confirm" className="block text-sm font-medium text-slate-900 mb-2">
              Confirm New Password
            </label>
            <input
              id="confirm"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full px-4 py-3 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-transparent transition"
              autoComplete="new-password"
              minLength={8}
              required
            />
          </div>

          {/* Error Message */}
          {(error || changePassword.error) && (
            <div className="p-4 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
              {error || changePassword.error?.message}
            </div>
          )}

          {/* Submit Button */}
          <button
            type="submit"
            disabled={changePassword.isPending}
            className="w-full py-3 px-4 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-700 disabled:cursor-not-allowed text-white font-semibold rounded-lg transition flex items-center justify-center gap-2"
          >
            <Lock className="h-4 w-4" />
            {changePassword.isPending ? "Updating..." : "Update Password"}
          </button>
        </form>

        {/* Help text */}
        <p className="text-center text-sm text-slate-400 mt-6">
          Make sure your new password is strong and unique.
        </p>
      </div>
    </div>
  );
}
