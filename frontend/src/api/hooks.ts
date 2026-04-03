import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import type {
  PaginationParams,
  AttackFilters,
  BlacklistUpdate,
  ReportRequest,
  ProtectedAssetCreate,
  ProtectedAssetUpdate,
  AdminCreateUserRequest,
  ChangePasswordRequest,
  AdminResetPasswordRequest,
} from "./types";
import * as api from "./client";

/* ─── Keys ────────────────────────────────────────────────────────────── */

export const keys = {
  health: ["health"] as const,
  attacks: (p: PaginationParams, f: AttackFilters) => ["attacks", p, f] as const,
  attacksLive: (
    limit: number,
    filters: { source_ip?: string; service?: string }
  ) => ["attacks", "live", limit, filters] as const,
  attack: (id: string) => ["attack", id] as const,
  overview: (f: AttackFilters) => ["overview", f] as const,
  timeline: (i: string, f: AttackFilters) => ["timeline", i, f] as const,
  topIps: (l: number, f: AttackFilters) => ["top-ips", l, f] as const,
  topCountries: (l: number, f: AttackFilters) => ["top-countries", l, f] as const,
  topServices: (l: number, f: AttackFilters) => ["top-services", l, f] as const,
  topUsernames: (l: number, f: AttackFilters) => ["top-usernames", l, f] as const,
  topPasswords: (l: number, f: AttackFilters) => ["top-passwords", l, f] as const,
  topCombinations: (l: number, f: AttackFilters) => ["top-combinations", l, f] as const,
  topCommands: (l: number, f: AttackFilters) => ["top-commands", l, f] as const,
  sessions: (p: PaginationParams, f: { source_ip?: string }) =>
    ["sessions", p, f] as const,
  session: (id: string) => ["session", id] as const,
  profiles: (p: PaginationParams, f: { blacklisted?: boolean }) =>
    ["profiles", p, f] as const,
  profile: (ip: string) => ["profile", ip] as const,
  categories: (f: AttackFilters) => ["categories", f] as const,
  riskDist: (f: AttackFilters) => ["risk-distribution", f] as const,
  anomalies: (t: number, l: number, f: AttackFilters) =>
    ["anomalies", t, l, f] as const,
  clusters: (f: AttackFilters) => ["clusters", f] as const,
  assets: (p: PaginationParams, f: { environment?: string; status?: string }) =>
    ["assets", p, f] as const,
  reports: (p: PaginationParams) => ["reports", p] as const,
  users: ["users"] as const,
} as const;

/* ─── Attacks ─────────────────────────────────────────────────────────── */

export function useAttacks(pagination: PaginationParams = {}, filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.attacks(pagination, filters),
    queryFn: () => api.getAttacks(pagination, filters),
  });
}

export function useAttacksLive(
  limit = 20,
  filters: { source_ip?: string; service?: string } = {}
) {
  return useQuery({
    queryKey: keys.attacksLive(limit, filters),
    queryFn: () => api.getAttacksLive(limit, filters),
    refetchInterval: 5000,
  });
}

export function useAttack(eventId: string) {
  return useQuery({
    queryKey: keys.attack(eventId),
    queryFn: () => api.getAttack(eventId),
    enabled: !!eventId,
  });
}

/* ─── Stats ───────────────────────────────────────────────────────────── */

export function useOverview(filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.overview(filters),
    queryFn: () => api.getOverview(filters),
  });
}

export function useTimeline(
  interval: "minute" | "hour" | "day" = "hour",
  filters: AttackFilters = {}
) {
  return useQuery({
    queryKey: keys.timeline(interval, filters),
    queryFn: () => api.getTimeline(interval, filters),
  });
}

export function useTopIps(limit = 10, filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.topIps(limit, filters),
    queryFn: () => api.getTopIps(limit, filters),
  });
}

export function useTopCountries(limit = 10, filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.topCountries(limit, filters),
    queryFn: () => api.getTopCountries(limit, filters),
  });
}

export function useTopServices(limit = 10, filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.topServices(limit, filters),
    queryFn: () => api.getTopServices(limit, filters),
  });
}

/* ─── Credentials ─────────────────────────────────────────────────────── */

export function useTopUsernames(limit = 10, filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.topUsernames(limit, filters),
    queryFn: () => api.getTopUsernames(limit, filters),
  });
}

export function useTopPasswords(limit = 10, filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.topPasswords(limit, filters),
    queryFn: () => api.getTopPasswords(limit, filters),
  });
}

export function useTopCombinations(limit = 10, filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.topCombinations(limit, filters),
    queryFn: () => api.getTopCombinations(limit, filters),
  });
}

/* ─── Commands ────────────────────────────────────────────────────────── */

export function useTopCommands(limit = 10, filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.topCommands(limit, filters),
    queryFn: () => api.getTopCommands(limit, filters),
  });
}

/* ─── Sessions ────────────────────────────────────────────────────────── */

export function useSessions(
  pagination: PaginationParams = {},
  filters: { source_ip?: string } = {}
) {
  return useQuery({
    queryKey: keys.sessions(pagination, filters),
    queryFn: () => api.getSessions(pagination, filters),
  });
}

export function useSession(sessionId: string) {
  return useQuery({
    queryKey: keys.session(sessionId),
    queryFn: () => api.getSession(sessionId),
    enabled: !!sessionId,
  });
}

/* ─── Intelligence ────────────────────────────────────────────────────── */

export function useProfiles(
  pagination: PaginationParams = {},
  filters: { blacklisted?: boolean } = {}
) {
  return useQuery({
    queryKey: keys.profiles(pagination, filters),
    queryFn: () => api.getProfiles(pagination, filters),
  });
}

export function useProfile(sourceIp: string) {
  return useQuery({
    queryKey: keys.profile(sourceIp),
    queryFn: () => api.getProfile(sourceIp),
    enabled: !!sourceIp,
  });
}

export function useBlacklistMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (vars: { ip: string; update: BlacklistUpdate }) =>
      api.patchBlacklist(vars.ip, vars.update),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["profiles"] });
      qc.invalidateQueries({ queryKey: ["profile"] });
    },
  });
}

export function useAssets(
  pagination: PaginationParams = {},
  filters: { environment?: string; status?: string } = {}
) {
  return useQuery({
    queryKey: keys.assets(pagination, filters),
    queryFn: () => api.getAssets(pagination, filters),
  });
}

export function useCreateAsset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (req: ProtectedAssetCreate) => api.createAsset(req),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["assets"] });
    },
  });
}

export function useUpdateAsset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (vars: { assetId: string; req: ProtectedAssetUpdate }) =>
      api.updateAsset(vars.assetId, vars.req),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["assets"] });
    },
  });
}

export function useDeleteAsset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (assetId: string) => api.deleteAsset(assetId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["assets"] });
    },
  });
}

/* ─── Analytics ───────────────────────────────────────────────────────── */

export function useCategories(filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.categories(filters),
    queryFn: () => api.getCategories(filters),
  });
}

export function useRiskDistribution(filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.riskDist(filters),
    queryFn: () => api.getRiskDistribution(filters),
  });
}

export function useAnomalies(threshold = 0.8, limit = 50, filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.anomalies(threshold, limit, filters),
    queryFn: () => api.getAnomalies(threshold, limit, filters),
  });
}

export function useClusters(filters: AttackFilters = {}) {
  return useQuery({
    queryKey: keys.clusters(filters),
    queryFn: () => api.getClusters(filters),
  });
}

/* ─── Reports ─────────────────────────────────────────────────────────── */

export function useReports(pagination: PaginationParams = {}) {
  return useQuery({
    queryKey: keys.reports(pagination),
    queryFn: () => api.getReports(pagination),
  });
}

export function useGenerateReport() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (req: ReportRequest) => api.generateReport(req),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["reports"] });
    },
  });
}

export function useUsers() {
  return useQuery({
    queryKey: keys.users,
    queryFn: () => api.listUsers(),
  });
}

export function useCreateUser() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (req: AdminCreateUserRequest) => api.createUser(req),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: keys.users });
    },
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (req: ChangePasswordRequest) => api.changePassword(req),
  });
}

export function useResetUserPassword() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (vars: { username: string; req: AdminResetPasswordRequest }) =>
      api.resetUserPassword(vars.username, vars.req),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: keys.users });
    },
  });
}
