import type {
  PaginatedResponse,
  PaginationParams,
  AttackFilters,
  AttackSummary,
  AttackDocument,
  CountItem,
  TimelinePoint,
  OverviewStats,
  SessionSummary,
  SessionDocument,
  AttackerProfile,
  BlacklistUpdate,
  CategoryCount,
  RiskDistribution,
  AnomalyRecord,
  ClusterInfo,
  CredentialPair,
  ReportMeta,
  ReportRequest,
  ProtectedAsset,
  ProtectedAssetCreate,
  ProtectedAssetUpdate,
  AuthLoginRequest,
  AuthLoginResponse,
  Principal,
  UserSummary,
  AdminCreateUserRequest,
  ChangePasswordRequest,
  AdminResetPasswordRequest,
} from "./types";

const BASE = "/api/v1";
const API_KEY = (import.meta.env.VITE_API_KEY as string | undefined) ?? "dev-change-me";
const AUTH_TOKEN_KEY = "honeyshield_auth_token";

function getAuthHeaders(extra: HeadersInit = {}): HeadersInit {
  const token = getAuthToken();
  if (token) {
    return {
      Authorization: `Bearer ${token}`,
      ...extra,
    };
  }
  return {
    "x-api-key": API_KEY,
    ...extra,
  };
}

export function getAuthToken(): string | null {
  return localStorage.getItem(AUTH_TOKEN_KEY);
}

export function setAuthToken(token: string): void {
  localStorage.setItem(AUTH_TOKEN_KEY, token);
}

export function clearAuthToken(): void {
  localStorage.removeItem(AUTH_TOKEN_KEY);
}

/* ─── Helpers ─────────────────────────────────────────────────────────── */

function qs(params: Record<string, unknown> | object): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") {
      sp.set(k, String(v));
    }
  }
  const s = sp.toString();
  return s ? `?${s}` : "";
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const hasJsonBody = !!init?.body && !(init.body instanceof FormData);
  const res = await fetch(url, {
    headers: {
      ...(hasJsonBody ? { "Content-Type": "application/json" } : {}),
      ...getAuthHeaders(init?.headers),
    },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export function login(req: AuthLoginRequest) {
  return fetchJson<AuthLoginResponse>(`${BASE}/auth/login`, {
    method: "POST",
    body: JSON.stringify(req),
    headers: { "Content-Type": "application/json" },
  });
}

export function getCurrentPrincipal() {
  return fetchJson<Principal>(`${BASE}/auth/me`);
}

export function listUsers() {
  return fetchJson<UserSummary[]>(`${BASE}/auth/users`);
}

export function createUser(req: AdminCreateUserRequest) {
  return fetchJson<UserSummary>(`${BASE}/auth/users`, {
    method: "POST",
    body: JSON.stringify(req),
  });
}

export function changePassword(req: ChangePasswordRequest) {
  return fetchJson<{ status: string; must_change_password: boolean }>(`${BASE}/auth/change-password`, {
    method: "POST",
    body: JSON.stringify(req),
  });
}

export function resetUserPassword(username: string, req: AdminResetPasswordRequest) {
  return fetchJson<{ status: string; username: string; must_change_password: boolean }>(
    `${BASE}/auth/users/${encodeURIComponent(username)}/reset-password`,
    {
      method: "POST",
      body: JSON.stringify(req),
    }
  );
}

/* ─── Health ──────────────────────────────────────────────────────────── */

export function getHealth() {
  return fetchJson<{ status: string }>(`${BASE}/health`);
}

/* ─── Attacks ─────────────────────────────────────────────────────────── */

export function getAttacks(
  pagination: PaginationParams = {},
  filters: AttackFilters = {}
) {
  return fetchJson<PaginatedResponse<AttackSummary>>(
    `${BASE}/attacks${qs({ ...pagination, ...filters })}`
  );
}

export function getAttacksLive(
  limit = 20,
  filters: Pick<AttackFilters, "source_ip" | "service"> = {}
) {
  return fetchJson<AttackSummary[]>(
    `${BASE}/attacks/live${qs({ limit, ...filters })}`
  );
}

export function getAttack(eventId: string) {
  return fetchJson<AttackDocument>(
    `${BASE}/attacks/${encodeURIComponent(eventId)}`
  );
}

/* ─── Stats ───────────────────────────────────────────────────────────── */

export function getOverview(filters: AttackFilters = {}) {
  return fetchJson<OverviewStats>(
    `${BASE}/stats/overview${qs(filters)}`
  );
}

export function getTimeline(
  interval: "minute" | "hour" | "day" = "hour",
  filters: AttackFilters = {}
) {
  return fetchJson<TimelinePoint[]>(
    `${BASE}/stats/timeline${qs({ interval, ...filters })}`
  );
}

export function getTopIps(limit = 10, filters: AttackFilters = {}) {
  return fetchJson<CountItem[]>(
    `${BASE}/stats/top-ips${qs({ limit, ...filters })}`
  );
}

export function getTopCountries(limit = 10, filters: AttackFilters = {}) {
  return fetchJson<CountItem[]>(
    `${BASE}/stats/top-countries${qs({ limit, ...filters })}`
  );
}

export function getTopServices(limit = 10, filters: AttackFilters = {}) {
  return fetchJson<CountItem[]>(
    `${BASE}/stats/top-services${qs({ limit, ...filters })}`
  );
}

/* ─── Credentials ─────────────────────────────────────────────────────── */

export function getTopUsernames(limit = 10, filters: AttackFilters = {}) {
  return fetchJson<CountItem[]>(
    `${BASE}/credentials/top-usernames${qs({ limit, ...filters })}`
  );
}

export function getTopPasswords(limit = 10, filters: AttackFilters = {}) {
  return fetchJson<CountItem[]>(
    `${BASE}/credentials/top-passwords${qs({ limit, ...filters })}`
  );
}

export function getTopCombinations(limit = 10, filters: AttackFilters = {}) {
  return fetchJson<CredentialPair[]>(
    `${BASE}/credentials/top-combinations${qs({ limit, ...filters })}`
  );
}

/* ─── Commands ────────────────────────────────────────────────────────── */

export function getTopCommands(limit = 10, filters: AttackFilters = {}) {
  return fetchJson<CountItem[]>(
    `${BASE}/commands${qs({ limit, ...filters })}`
  );
}

/* ─── Sessions ────────────────────────────────────────────────────────── */

export function getSessions(
  pagination: PaginationParams = {},
  filters: { source_ip?: string } = {}
) {
  return fetchJson<PaginatedResponse<SessionSummary>>(
    `${BASE}/sessions${qs({ ...pagination, ...filters })}`
  );
}

export function getSession(sessionId: string) {
  return fetchJson<SessionDocument>(
    `${BASE}/sessions/${encodeURIComponent(sessionId)}`
  );
}

/* ─── Intelligence ────────────────────────────────────────────────────── */

export function getProfiles(
  pagination: PaginationParams = {},
  filters: { blacklisted?: boolean } = {}
) {
  return fetchJson<PaginatedResponse<AttackerProfile>>(
    `${BASE}/intelligence/profiles${qs({ ...pagination, ...filters })}`
  );
}

export function getProfile(sourceIp: string) {
  return fetchJson<AttackerProfile>(
    `${BASE}/intelligence/profiles/${encodeURIComponent(sourceIp)}`
  );
}

export function patchBlacklist(sourceIp: string, update: BlacklistUpdate) {
  return fetchJson<AttackerProfile>(
    `${BASE}/intelligence/profiles/${encodeURIComponent(sourceIp)}/blacklist`,
    { method: "PATCH", body: JSON.stringify(update) }
  );
}

/* ─── Analytics ───────────────────────────────────────────────────────── */

export function getCategories(filters: AttackFilters = {}) {
  return fetchJson<CategoryCount[]>(
    `${BASE}/analytics/categories${qs(filters)}`
  );
}

export function getRiskDistribution(filters: AttackFilters = {}) {
  return fetchJson<RiskDistribution[]>(
    `${BASE}/analytics/risk-distribution${qs(filters)}`
  );
}

export function getAnomalies(
  threshold = 0.8,
  limit = 50,
  filters: AttackFilters = {}
) {
  return fetchJson<AnomalyRecord[]>(
    `${BASE}/analytics/anomalies${qs({ threshold, limit, ...filters })}`
  );
}

export function getClusters(filters: AttackFilters = {}) {
  return fetchJson<ClusterInfo[]>(
    `${BASE}/analytics/clusters${qs(filters)}`
  );
}

/* ─── Protected Assets ───────────────────────────────────────────────── */

export function getAssets(
  pagination: PaginationParams = {},
  filters: { environment?: string; status?: string } = {}
) {
  return fetchJson<PaginatedResponse<ProtectedAsset>>(
    `${BASE}/assets${qs({ ...pagination, ...filters })}`
  );
}

export function createAsset(req: ProtectedAssetCreate) {
  return fetchJson<ProtectedAsset>(`${BASE}/assets`, {
    method: "POST",
    body: JSON.stringify(req),
  });
}

export function updateAsset(assetId: string, req: ProtectedAssetUpdate) {
  return fetchJson<ProtectedAsset>(`${BASE}/assets/${encodeURIComponent(assetId)}`, {
    method: "PATCH",
    body: JSON.stringify(req),
  });
}

export async function deleteAsset(assetId: string) {
  const res = await fetch(`${BASE}/assets/${encodeURIComponent(assetId)}`, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
}

/* ─── Reports ─────────────────────────────────────────────────────────── */

export function generateReport(req: ReportRequest) {
  return fetchJson<ReportMeta>(`${BASE}/reports/generate`, {
    method: "POST",
    body: JSON.stringify(req),
  });
}

export function getReports(pagination: PaginationParams = {}) {
  return fetchJson<PaginatedResponse<ReportMeta>>(
    `${BASE}/reports${qs(pagination)}`
  );
}

export function getReportDownloadUrl(reportId: string) {
  return `${BASE}/reports/${encodeURIComponent(reportId)}/download`;
}

export function getReportPdfDownloadUrl(reportId: string) {
  return `${BASE}/reports/${encodeURIComponent(reportId)}/download/pdf`;
}

function inferFilename(contentDisposition: string | null, fallback: string): string {
  if (!contentDisposition) return fallback;
  const match = /filename\*=UTF-8''([^;]+)|filename=\"?([^\";]+)\"?/i.exec(contentDisposition);
  const value = match?.[1] ?? match?.[2];
  return value ? decodeURIComponent(value) : fallback;
}

export async function downloadReportFile(reportId: string, format: "html" | "pdf") {
  const endpoint =
    format === "pdf"
      ? `${BASE}/reports/${encodeURIComponent(reportId)}/download/pdf`
      : `${BASE}/reports/${encodeURIComponent(reportId)}/download`;
  const res = await fetch(endpoint, {
    method: "GET",
    headers: getAuthHeaders(),
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }

  const blob = await res.blob();
  const fallback = `honeyshield-report-${reportId}.${format}`;
  const fileName = inferFilename(res.headers.get("content-disposition"), fallback);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fileName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
