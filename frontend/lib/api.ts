/**
 * Thin fetch wrapper for the FastAPI backend. Kept dependency-free so it
 * works identically in server components, client components, and route
 * handlers.
 */
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      /* response body wasn't JSON — fall back to statusText */
    }
    throw new ApiError(res.status, typeof detail === "string" ? detail : JSON.stringify(detail));
  }

  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export interface PlatformStats {
  verified_temples: number;
  total_temples_tracked: number;
  legal_resources: number;
  verified_organisations: number;
  resolved_reports: number;
  reports_under_review: number;
  note: string;
}

export async function getPlatformStats(): Promise<PlatformStats | null> {
  try {
    return await request<PlatformStats>("/api/v1/public/stats");
  } catch {
    // The homepage must degrade gracefully (and honestly) if the API is
    // unreachable — never fall back to fabricated numbers.
    return null;
  }
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface CurrentUser {
  id: string;
  email: string;
  full_name: string;
  phone_number: string | null;
  role: string;
  is_active: boolean;
  is_email_verified: boolean;
  created_at: string;
}

export async function login(email: string, password: string): Promise<TokenPair> {
  return request<TokenPair>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function register(payload: {
  email: string;
  password: string;
  full_name: string;
  phone_number?: string;
  accept_terms: boolean;
  accept_privacy_policy: boolean;
}): Promise<CurrentUser> {
  return request<CurrentUser>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getMe(accessToken: string): Promise<CurrentUser> {
  return request<CurrentUser>("/api/v1/auth/me", {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
}

export async function updateMyProfile(
  payload: { full_name?: string; phone_number?: string },
  accessToken: string
): Promise<CurrentUser> {
  return request<CurrentUser>("/api/v1/users/me", {
    method: "PATCH",
    headers: { Authorization: `Bearer ${accessToken}` },
    body: JSON.stringify(payload),
  });
}

export const CONSENT_TYPES = [
  { value: "data_use_for_analytics", label: "Use my data for aggregate platform analytics" },
  { value: "data_use_for_model_training", label: "Use my data to improve ML models (e.g. duplicate detection)" },
  { value: "marketing_communication", label: "Send me occasional platform updates" },
];

export async function recordConsent(
  payload: { consent_type: string; granted: boolean; policy_version: string },
  accessToken: string
): Promise<{ message: string }> {
  return request("/api/v1/users/me/consents", {
    method: "POST",
    headers: { Authorization: `Bearer ${accessToken}` },
    body: JSON.stringify(payload),
  });
}

export async function requestAccountDeletion(
  reason: string | undefined,
  accessToken: string
): Promise<{ message: string }> {
  return request("/api/v1/users/me/deletion-request", {
    method: "POST",
    headers: { Authorization: `Bearer ${accessToken}` },
    body: JSON.stringify({ reason }),
  });
}
