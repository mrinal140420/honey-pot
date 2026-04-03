/* ─── Pagination ──────────────────────────────────────────────────────── */

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Principal {
  subject: string;
  roles: string[];
  permissions: string[];
  auth_type: string;
  must_change_password?: boolean;
}

export interface AuthLoginRequest {
  username: string;
  password: string;
}

export interface AuthLoginResponse {
  access_token: string;
  token_type: "bearer";
  expires_at: string;
  subject: string;
  roles: string[];
  must_change_password?: boolean;
}

export type UserRole = "viewer" | "analyst" | "operator" | "admin";

export interface UserSummary {
  username: string;
  roles: UserRole[];
  permissions: string[];
  is_active: boolean;
  must_change_password: boolean;
  created_by?: string | null;
  created_via?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  last_login_at?: string | null;
}

export interface AdminCreateUserRequest {
  username: string;
  password: string;
  roles: UserRole[];
  permissions?: string[];
  is_active?: boolean;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface AdminResetPasswordRequest {
  password: string;
}

export interface PaginationParams {
  page?: number;
  page_size?: number;
}

/* ─── Filters ─────────────────────────────────────────────────────────── */

export interface AttackFilters {
  source_ip?: string;
  country?: string;
  service?: string;
  event_type?: string;
  risk_level?: string;
  attack_category?: string;
  start?: string;
  end?: string;
}

/* ─── Generic ─────────────────────────────────────────────────────────── */

export interface CountItem {
  key: string;
  count: number;
}

export interface TimelinePoint {
  timestamp: string;
  count: number;
  breakdown?: Record<string, unknown>;
}

/* ─── ML ──────────────────────────────────────────────────────────────── */

export interface MLFields {
  risk_score?: number | null;
  risk_level?: string | null;
  attack_category?: string | null;
  anomaly_score?: number | null;
  cluster_id?: number | null;
}

/* ─── Attacks ─────────────────────────────────────────────────────────── */

export interface AttackSummary {
  event_id: string;
  timestamp: string;
  source_ip: string;
  country?: string | null;
  service?: string | null;
  event_type?: string | null;
  username?: string | null;
  command?: string | null;
  ml?: MLFields | null;
}

export interface AttackDocument extends AttackSummary {
  source_port?: number | null;
  city?: string | null;
  honeypot?: string | null;
  password?: string | null;
  session_id?: string | null;
  protocol_metadata?: Record<string, unknown> | null;
  raw_event?: Record<string, unknown> | null;
  enrichment?: Record<string, unknown> | null;
  created_at: string;
}

/* ─── Sessions ────────────────────────────────────────────────────────── */

export interface SessionSummary {
  session_id: string;
  source_ip: string;
  protocol?: string | null;
  start_time?: string | null;
  duration_seconds?: number | null;
  event_count: number;
  country?: string | null;
}

export interface SessionDocument extends SessionSummary {
  source_port?: number | null;
  destination_port?: number | null;
  end_time?: string | null;
  commands: string[];
  credentials_attempted: Record<string, string>[];
  raw_events?: Record<string, unknown>[] | null;
  created_at?: string | null;
}

/* ─── Intelligence ────────────────────────────────────────────────────── */

export interface AttackerProfile {
  source_ip: string;
  first_seen?: string | null;
  last_seen?: string | null;
  total_attacks: number;
  total_sessions: number;
  countries: string[];
  services_targeted: string[];
  usernames_tried: string[];
  commands_executed: string[];
  risk_level?: string | null;
  blacklisted: boolean;
  notes?: string | null;
  updated_at?: string | null;
}

export interface BlacklistUpdate {
  blacklisted: boolean;
  notes?: string | null;
}

export interface ProtectedAsset {
  asset_id: string;
  name: string;
  server_ip: string;
  honeypot_ip?: string | null;
  protected_ports: number[];
  environment: string;
  status: "active" | "paused" | "decommissioned";
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProtectedAssetCreate {
  name: string;
  server_ip: string;
  honeypot_ip?: string | null;
  protected_ports: number[];
  environment: string;
  status: "active" | "paused" | "decommissioned";
  notes?: string | null;
}

export interface ProtectedAssetUpdate {
  name?: string;
  server_ip?: string;
  honeypot_ip?: string | null;
  protected_ports?: number[];
  environment?: string;
  status?: "active" | "paused" | "decommissioned";
  notes?: string | null;
}

/* ─── Analytics ───────────────────────────────────────────────────────── */

export interface OverviewStats {
  total_attacks: number;
  unique_ips: number;
  unique_countries: number;
  unique_sessions: number;
  active_services: number;
  period_start?: string | null;
  period_end?: string | null;
}

export interface CategoryCount {
  category: string;
  count: number;
}

export interface RiskDistribution {
  risk_level: string;
  count: number;
}

export interface AnomalyRecord {
  event_id: string;
  timestamp: string;
  source_ip: string;
  anomaly_score: number;
  event_type?: string | null;
  command?: string | null;
}

export interface ClusterInfo {
  cluster_id: number;
  size: number;
  label?: string | null;
  top_ips: string[];
  common_commands: string[];
}

export interface CredentialPair {
  username: string;
  password: string;
  count: number;
}

/* ─── Reports ─────────────────────────────────────────────────────────── */

export interface ReportRequest {
  title: string;
  report_type: "daily" | "weekly" | "monthly" | "custom";
  start?: string | null;
  end?: string | null;
  sections?: string[] | null;
}

export interface ReportMeta {
  report_id: string;
  title: string;
  report_type: string;
  status: string;
  created_at: string;
  completed_at?: string | null;
  file_path?: string | null;
  summary?: Record<string, unknown> | null;
}
