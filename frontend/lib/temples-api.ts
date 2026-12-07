const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface TempleSummary {
  id: string;
  name: string;
  slug: string;
  state: string;
  district: string;
  heritage_category: string;
  historical_period: string | null;
  verification_status: string;
  updated_at: string;
}

export interface RecordSource {
  id: string;
  source_name: string;
  source_url: string | null;
  note: string | null;
}

export interface TempleDetail extends TempleSummary {
  address: string | null;
  latitude: number | null;
  longitude: number | null;
  coordinates_verified: boolean;
  historical_background: string | null;
  architecture_details: string | null;
  accessibility_info: string | null;
  facilities: string | null;
  official_website: string | null;
  sources: RecordSource[];
}

export interface TempleListResponse {
  items: TempleSummary[];
  total: number;
  page: number;
  page_size: number;
}

export async function searchTemples(params: {
  state?: string;
  district?: string;
  heritage_category?: string;
  verification_status?: string;
  q?: string;
  page?: number;
}): Promise<TempleListResponse> {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v) search.set(k, String(v));
  });
  const res = await fetch(`${API_URL}/api/v1/temples?${search.toString()}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Unable to load temples right now.");
  return res.json();
}

export async function getTempleBySlug(slug: string): Promise<TempleDetail | null> {
  const res = await fetch(`${API_URL}/api/v1/temples/slug/${slug}`, { cache: "no-store" });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error("Unable to load this temple right now.");
  return res.json();
}

function authHeaders(accessToken: string | null): HeadersInit {
  return accessToken ? { Authorization: `Bearer ${accessToken}` } : {};
}

async function authedRequest<T>(path: string, accessToken: string | null, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...authHeaders(accessToken), ...(init?.headers ?? {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? "Request failed.");
  }
  return res.json();
}

export function listMyTemples(accessToken: string | null): Promise<TempleSummary[]> {
  return authedRequest("/api/v1/temples/mine", accessToken);
}

export function listVerificationQueue(accessToken: string | null): Promise<TempleSummary[]> {
  return authedRequest("/api/v1/temples/verification-queue", accessToken);
}

export function updateVerificationStatus(
  templeId: string,
  verification_status: string,
  note: string | undefined,
  accessToken: string | null
): Promise<TempleDetail> {
  return authedRequest(`/api/v1/temples/${templeId}/verification-status`, accessToken, {
    method: "PATCH",
    body: JSON.stringify({ verification_status, note }),
  });
}

export const VERIFICATION_STATUS_LABELS: Record<string, string> = {
  unverified: "Unverified",
  pending_review: "Pending review",
  verified: "Verified",
  rejected: "Rejected",
  needs_more_evidence: "Needs more evidence",
};

export const HERITAGE_CATEGORY_LABELS: Record<string, string> = {
  ancient_temple: "Ancient temple",
  medieval_temple: "Medieval temple",
  modern_temple: "Modern temple",
  monastery_math: "Monastery / Math",
  pilgrimage_site: "Pilgrimage site",
  manuscript_collection: "Manuscript collection",
  inscription: "Inscription",
  other_heritage: "Other heritage",
};
