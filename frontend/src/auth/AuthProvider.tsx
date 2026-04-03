import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import type { Principal } from "@/api";
import {
  clearAuthToken,
  getAuthToken,
  getCurrentPrincipal,
  login as loginApi,
  setAuthToken,
} from "@/api";

interface AuthContextValue {
  principal: Principal | null;
  isAuthenticated: boolean;
  mustChangePassword: boolean;
  isLoading: boolean;
  error: string | null;
  login: (username: string, password: string) => Promise<Principal>;
  logout: () => void;
  refreshPrincipal: () => Promise<void>;
  hasAnyRole: (roles: string[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [principal, setPrincipal] = useState<Principal | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const hydratePrincipal = useCallback(async () => {
    const token = getAuthToken();
    if (!token) {
      setPrincipal(null);
      setIsLoading(false);
      return;
    }
    try {
      const me = await getCurrentPrincipal();
      setPrincipal(me);
      setError(null);
    } catch (err) {
      clearAuthToken();
      setPrincipal(null);
      setError(err instanceof Error ? err.message : "Session expired");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    hydratePrincipal();
  }, [hydratePrincipal]);

  const login = useCallback(async (username: string, password: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await loginApi({ username, password });
      setAuthToken(response.access_token);
      const me = await getCurrentPrincipal();
      setPrincipal(me);
      return me;
    } catch (err) {
      clearAuthToken();
      setPrincipal(null);
      const message = err instanceof Error ? err.message : "Login failed";
      setError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const logout = useCallback(() => {
    clearAuthToken();
    setPrincipal(null);
    setError(null);
  }, []);

  const hasAnyRole = useCallback(
    (roles: string[]) => {
      if (!principal) return false;
      if (!roles.length) return true;
      const roleSet = new Set(principal.roles.map((r) => r.toLowerCase()));
      return roles.some((r) => roleSet.has(r.toLowerCase()));
    },
    [principal]
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      principal,
      isAuthenticated: !!principal,
      mustChangePassword: !!principal?.must_change_password,
      isLoading,
      error,
      login,
      logout,
      refreshPrincipal: hydratePrincipal,
      hasAnyRole,
    }),
    [principal, isLoading, error, login, logout, hydratePrincipal, hasAnyRole]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
