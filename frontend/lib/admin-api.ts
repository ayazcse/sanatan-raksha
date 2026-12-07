const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function authHeaders(accessToken: string | null): HeadersInit {
  return accessToken ? { Authorization: `Bearer ${accessToken}` } : {};
}

export class AdminApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, accessToken: string | null, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...authHeaders(accessToken), ...(init?.headers ?? {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new AdminApiError(res.status, body.detail ?? "Request failed.");
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  phone_number: string | null;
  role: string;
  is_active: boolean;
  is_email_verified: boolean;
  created_at: string;
}

export function listUsers(
  accessToken: string | null,
  params: { role?: string; q?: string } = {}
): Promise<AdminUser[]> {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => v && search.set(k, v));
  return request(`/api/v1/admin/users?${search.toString()}`, accessToken);
}

export function updateUserRole(userId: string, role: string, accessToken: string | null): Promise<AdminUser> {
  return request(`/api/v1/admin/users/${userId}/role`, accessToken, {
    method: "PATCH",
    body: JSON.stringify({ role }),
  });
}

export function deactivateUser(userId: string, accessToken: string | null): Promise<AdminUser> {
  return request(`/api/v1/admin/users/${userId}/deactivate`, accessToken, { method: "PATCH" });
}

export interface DeletionRequest {
  id: string;
  user_id: string;
  user_email: string;
  reason: string | null;
  status: string;
  created_at: string;
}

export function listDeletionRequests(accessToken: string | null, status = "pending"): Promise<DeletionRequest[]> {
  return request(`/api/v1/admin/deletion-requests?status=${status}`, accessToken);
}

export function processDeletionRequest(
  requestId: string,
  newStatus: "processed" | "rejected",
  accessToken: string | null
): Promise<{ message: string }> {
  return request(`/api/v1/admin/deletion-requests/${requestId}?new_status=${newStatus}`, accessToken, {
    method: "PATCH",
  });
}

export interface MLModelGovernanceEntry {
  id: string;
  task_name: string;
  version_label: string;
  algorithm: string;
  is_active: boolean;
  trained_at: string | null;
  promoted_at: string | null;
  artifact_path: string;
  metrics: { metric_name: string; metric_value: number; split: string }[];
}

export function listMlModels(accessToken: string | null): Promise<MLModelGovernanceEntry[]> {
  return request("/api/v1/admin/ml-models", accessToken);
}

export interface AuditLogEntry {
  id: string;
  actor_user_id: string | null;
  action: string;
  target_table: string | null;
  target_id: string | null;
  details_json: string | null;
  created_at: string;
}

export function listAuditLog(accessToken: string | null): Promise<{ total: number; items: AuditLogEntry[] }> {
  return request("/api/v1/admin/audit-log", accessToken);
}
