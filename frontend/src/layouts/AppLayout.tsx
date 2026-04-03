import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  LayoutDashboard,
  Radio,
  Globe,
  KeyRound,
  Terminal,
  BarChart3,
  FileText,
  Shield,
  Server,
  UserPlus,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/auth";

const BASE = "/projects/honeyshield";

const NAV = [
  { to: `${BASE}`, icon: LayoutDashboard, label: "Overview", end: true, roles: ["viewer", "analyst", "operator", "admin"] },
  { to: `${BASE}/attacks`, icon: Radio, label: "Live Attacks", roles: ["viewer", "analyst", "operator", "admin"] },
  { to: `${BASE}/intelligence`, icon: Globe, label: "IP Intelligence", roles: ["viewer", "analyst", "operator", "admin"] },
  { to: `${BASE}/credentials`, icon: KeyRound, label: "Credentials", roles: ["viewer", "analyst", "operator", "admin"] },
  { to: `${BASE}/sessions`, icon: Terminal, label: "Commands & Sessions", roles: ["viewer", "analyst", "operator", "admin"] },
  { to: `${BASE}/analytics`, icon: BarChart3, label: "Analytics", roles: ["viewer", "analyst", "operator", "admin"] },
  { to: `${BASE}/reports`, icon: FileText, label: "Reports", roles: ["analyst", "operator", "admin"] },
  { to: `${BASE}/assets`, icon: Server, label: "Protected Assets", roles: ["operator", "admin"] },
  { to: `${BASE}/users`, icon: UserPlus, label: "Users", roles: ["admin"] },
] as const;

export default function AppLayout() {
  const auth = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const visibleNav = NAV.filter((item) => auth.hasAnyRole([...item.roles]));

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden md:flex flex-col w-64 border-r border-slate-200 bg-white text-slate-900 transition-all duration-300"
        )}
      >
        {/* Logo */}
        <div className="flex items-center gap-3 px-6 py-5 border-b border-slate-200">
          <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-blue-600">
            <Shield className="h-5 w-5 text-white" />
          </div>
          <span className="text-lg font-bold text-slate-900">HoneyShield</span>
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1 px-3 py-4 overflow-y-auto">
          {visibleNav.map(({ to, icon: Icon, label, ...rest }) => (
            <NavLink
              key={label}
              to={to}
              end={"end" in rest ? true : false}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-blue-50 text-blue-700"
                    : "text-slate-700 hover:bg-slate-50"
                )
              }
            >
              <Icon className="h-5 w-5 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        {/* User Info & Logout */}
        <div className="space-y-3 border-t border-slate-200 px-4 py-4">
          <div className="rounded-lg bg-slate-50 px-3 py-3">
            <p className="font-semibold text-slate-900 text-sm">{auth.principal?.subject ?? "Unknown user"}</p>
            <p className="mt-1 text-xs text-slate-600">
              {(auth.principal?.roles ?? []).join(", ")}
            </p>
          </div>
          <button
            type="button"
            onClick={auth.logout}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Mobile sidebar */}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 w-64 flex flex-col bg-white text-slate-900 transform transition-transform duration-300 md:hidden border-r border-slate-200",
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
        {/* Close button */}
        <div className="flex items-center justify-between px-6 py-5 border-b border-slate-200">
          <div className="flex items-center gap-3">
            <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-blue-600">
              <Shield className="h-5 w-5 text-white" />
            </div>
            <span className="text-lg font-bold">HoneyShield</span>
          </div>
          <button onClick={() => setSidebarOpen(false)} className="p-1 hover:bg-slate-100 rounded">
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1 px-3 py-4 overflow-y-auto">
          {visibleNav.map(({ to, icon: Icon, label, ...rest }) => (
            <NavLink
              key={label}
              to={to}
              end={"end" in rest ? true : false}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-blue-50 text-blue-700"
                    : "text-slate-700 hover:bg-slate-50"
                )
              }
            >
              <Icon className="h-5 w-5 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        {/* User Info & Logout */}
        <div className="space-y-3 border-t border-slate-200 px-4 py-4">
          <div className="rounded-lg bg-slate-50 px-3 py-3">
            <p className="font-semibold text-slate-900 text-sm">{auth.principal?.subject ?? "Unknown user"}</p>
            <p className="mt-1 text-xs text-slate-600">
              {(auth.principal?.roles ?? []).join(", ")}
            </p>
          </div>
          <button
            type="button"
            onClick={() => {
              auth.logout();
              setSidebarOpen(false);
            }}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top Header for Mobile */}
        <header className="md:hidden flex items-center justify-between h-16 border-b border-slate-200 bg-white px-4">
          <button
            onClick={() => setSidebarOpen(true)}
            className="p-2 hover:bg-slate-100 rounded-lg transition"
          >
            <Menu className="h-6 w-6 text-slate-900" />
          </button>
          <div className="flex items-center gap-2">
            <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-blue-600">
              <Shield className="h-5 w-5 text-white" />
            </div>
            <span className="font-bold text-slate-900">HoneyShield</span>
          </div>
          <div className="w-10" /> {/* Spacer for alignment */}
        </header>

        {/* Main Content Area */}
        <main className="flex-1 overflow-auto">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-6 md:py-8">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
