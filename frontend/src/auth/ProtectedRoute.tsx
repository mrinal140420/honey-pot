import { Navigate, useLocation } from "react-router-dom";
import type { ReactNode } from "react";
import { useAuth } from "./AuthProvider";

interface ProtectedRouteProps {
  children: ReactNode;
  requiredRoles?: string[];
  allowPasswordChangeBypass?: boolean;
}

const BASE = "/projects/honeyshield";

export default function ProtectedRoute({
  children,
  requiredRoles = [],
  allowPasswordChangeBypass = false,
}: ProtectedRouteProps) {
  const location = useLocation();
  const auth = useAuth();

  if (auth.isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface-50">
        <div className="rounded-xl border border-surface-200 bg-white px-5 py-4 text-sm text-surface-700 shadow-sm">
          Validating session...
        </div>
      </div>
    );
  }

  if (!auth.isAuthenticated) {
    return (
      <Navigate
        to={`${BASE}/login`}
        replace
        state={{ from: `${location.pathname}${location.search}` }}
      />
    );
  }

  if (auth.mustChangePassword && !allowPasswordChangeBypass) {
    return (
      <Navigate
        to={`${BASE}/change-password`}
        replace
        state={{ from: `${location.pathname}${location.search}` }}
      />
    );
  }

  if (requiredRoles.length && !auth.hasAnyRole(requiredRoles)) {
    return <Navigate to={`${BASE}/forbidden`} replace />;
  }

  return <>{children}</>;
}
