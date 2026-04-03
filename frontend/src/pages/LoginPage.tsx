import { useMemo, useState } from "react";
import { useLocation, useNavigate, Link } from "react-router-dom";
import { Lock, ShieldCheck, ArrowLeft } from "lucide-react";
import { useAuth } from "@/auth";

const BASE = "/projects/honeyshield";

export default function LoginPage() {
  const auth = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitError, setSubmitError] = useState<string | null>(null);

  const destination = useMemo(() => {
    const state = location.state as { from?: string } | null;
    return state?.from || BASE;
  }, [location.state]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitError(null);
    try {
      const principal = await auth.login(username.trim(), password);
      if (principal.must_change_password) {
        navigate(`${BASE}/change-password`, {
          replace: true,
          state: { from: destination },
        });
        return;
      }
      navigate(destination, { replace: true });
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Login failed");
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 flex items-center justify-center px-4 sm:px-6 lg:px-8">
      {/* Back button */}
      <Link
        to={`${BASE}/landing`}
        className="absolute top-4 left-4 sm:top-6 sm:left-6 inline-flex items-center gap-2 text-slate-400 hover:text-white transition"
      >
        <ArrowLeft className="h-4 w-4" />
        <span className="text-sm hidden sm:inline">Back</span>
      </Link>

      {/* Login Card */}
      <div className="w-full max-w-sm">
        {/* Logo */}
        <div className="flex justify-center mb-8">
          <div className="flex items-center justify-center w-12 h-12 rounded-lg bg-blue-600">
            <ShieldCheck className="h-7 w-7 text-white" />
          </div>
        </div>

        {/* Title */}
        <h1 className="text-3xl sm:text-4xl font-bold text-white text-center mb-2">
          Welcome Back
        </h1>
        <p className="text-center text-slate-300 text-sm sm:text-base mb-8">
          Sign in to your HoneyShield workspace
        </p>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Username */}
          <div>
            <label htmlFor="username" className="block text-sm font-medium text-slate-300 mb-2">
              Username
            </label>
            <input
              id="username"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter your username"
              autoComplete="username"
              required
              className="w-full px-4 py-3 rounded-lg border border-slate-600 bg-slate-800 text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-transparent transition"
            />
          </div>

          {/* Password */}
          <div>
            <label htmlFor="password" className="block text-sm font-medium text-slate-300 mb-2">
              Password
            </label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              autoComplete="current-password"
              required
              className="w-full px-4 py-3 rounded-lg border border-slate-600 bg-slate-800 text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-transparent transition"
            />
          </div>

          {/* Error Message */}
          {(submitError || auth.error) && (
            <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-200 text-sm">
              {submitError || auth.error}
            </div>
          )}

          {/* Submit Button */}
          <button
            type="submit"
            disabled={auth.isLoading}
            className="w-full mt-6 py-3 px-4 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-700 disabled:cursor-not-allowed text-white font-semibold rounded-lg transition flex items-center justify-center gap-2"
          >
            <Lock className="h-4 w-4" />
            {auth.isLoading ? "Signing in..." : "Sign In"}
          </button>
        </form>

        {/* Demo Credentials */}
        <div className="mt-8 p-4 rounded-lg bg-blue-600/10 border border-blue-600/30">
          <p className="text-xs text-slate-400 mb-2">Demo Credentials:</p>
          <div className="space-y-1 text-xs text-slate-300">
            <p><strong>Admin:</strong> admin / admin123</p>
            <p><strong>Analyst:</strong> analyst / analyst123</p>
            <p><strong>Operator:</strong> operator / operator123</p>
            <p><strong>Viewer:</strong> viewer / viewer123</p>
          </div>
        </div>
      </div>
    </div>
  );
}
