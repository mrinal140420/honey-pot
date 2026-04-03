import { createBrowserRouter, Navigate } from "react-router-dom";
import AppLayout from "@/layouts/AppLayout";
import { ProtectedRoute } from "@/auth";
import OverviewPage from "@/pages/OverviewPage";
import LiveAttacksPage from "@/pages/LiveAttacksPage";
import IntelligencePage from "@/pages/IntelligencePage";
import CredentialsPage from "@/pages/CredentialsPage";
import SessionsPage from "@/pages/SessionsPage";
import AnalyticsPage from "@/pages/AnalyticsPage";
import ReportsPage from "@/pages/ReportsPage";
import ProtectedAssetsPage from "@/pages/ProtectedAssetsPage";
import LandingPage from "@/pages/LandingPage";
import LoginPage from "@/pages/LoginPage";
import ForbiddenPage from "@/pages/ForbiddenPage";
import UsersPage from "@/pages/UsersPage";
import ChangePasswordPage from "@/pages/ChangePasswordPage";

const BASE = "/projects/honeyshield";

export const router = createBrowserRouter(
  [
    { path: `${BASE}/landing`, element: <LandingPage /> },
    { path: `${BASE}/login`, element: <LoginPage /> },
    { path: `${BASE}/forbidden`, element: <ForbiddenPage /> },
    {
      path: `${BASE}/change-password`,
      element: (
        <ProtectedRoute allowPasswordChangeBypass>
          <ChangePasswordPage />
        </ProtectedRoute>
      ),
    },
    {
      path: BASE,
      element: (
        <ProtectedRoute>
          <AppLayout />
        </ProtectedRoute>
      ),
      children: [
        { index: true, element: <OverviewPage /> },
        { path: "attacks", element: <LiveAttacksPage /> },
        { path: "intelligence", element: <IntelligencePage /> },
        { path: "credentials", element: <CredentialsPage /> },
        { path: "sessions", element: <SessionsPage /> },
        { path: "analytics", element: <AnalyticsPage /> },
        {
          path: "reports",
          element: (
            <ProtectedRoute requiredRoles={["analyst", "operator", "admin"]}>
              <ReportsPage />
            </ProtectedRoute>
          ),
        },
        {
          path: "users",
          element: (
            <ProtectedRoute requiredRoles={["admin"]}>
              <UsersPage />
            </ProtectedRoute>
          ),
        },
        { path: "assets", element: <ProtectedAssetsPage /> },
      ],
    },
    { path: "*", element: <Navigate to={`${BASE}/landing`} replace /> },
  ],
  { future: { v7_startTransition: true } as any }
);
