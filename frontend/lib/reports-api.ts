const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface PublicIncidentReport {
  id: string;
  category: string;
  incident_date: string | null;
  state: string | null;
  district: string | null;
  status: string;
  created_at: string;
}

export interface IncidentReportListResponse {
  items: PublicIncidentReport[];
  total: number;
  page: number;
  page_size: number;
}

export async function listPublicReports(params: {
  category?: string;
  state?: string;
}): Promise<IncidentReportListResponse> {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v) search.set(k, String(v));
  });
  const res = await fetch(`${API_URL}/api/v1/reports?${search.toString()}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Unable to load reports right now.");
  return res.json();
}

export interface ReportSubmission {
  category: string;
  incident_date?: string;
  approximate_location: string;
  state?: string;
  district?: string;
  description: string;
  official_complaint_reference?: string;
  relevant_authority?: string;
  is_anonymous: boolean;
  reporter_consent_given: boolean;
}

export async function submitReport(payload: ReportSubmission, accessToken: string | null) {
  const res = await fetch(`${API_URL}/api/v1/reports`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? "Unable to submit report.");
  }
  return res.json();
}

export const REPORT_CATEGORY_LABELS: Record<string, string> = {
  damage_to_heritage_structure: "Damage to heritage structure",
  theft_or_vandalism: "Theft or vandalism",
  threats_or_harassment: "Threats or harassment",
  access_or_worship_difficulty: "Access or worship difficulty",
  property_dispute: "Property dispute",
  public_facility_issue: "Public facility issue",
  other: "Other",
};

export const REPORT_STATUS_LABELS: Record<string, string> = {
  submitted: "Submitted",
  under_moderation: "Under moderation",
  needs_more_evidence: "Needs more evidence",
  verified: "Verified",
  rejected: "Rejected",
  duplicate: "Duplicate",
  resolved: "Resolved",
};

export interface ReportEvidenceOut {
  id: string;
  mime_type: string;
  file_size_bytes: number;
  scan_status: string;
  created_at: string;
}

export interface FullIncidentReport {
  id: string;
  category: string;
  incident_date: string | null;
  approximate_location: string;
  state: string | null;
  district: string | null;
  description: string;
  official_complaint_reference: string | null;
  relevant_authority: string | null;
  temple_id: string | null;
  status: string;
  is_anonymous: boolean;
  is_public: boolean;
  created_at: string;
  evidence: ReportEvidenceOut[];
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
  if (res.status === 204) return undefined as T;
  return res.json();
}

export function listMyReports(accessToken: string | null): Promise<FullIncidentReport[]> {
  return authedRequest("/api/v1/reports/mine", accessToken);
}

export function listModerationQueue(accessToken: string | null): Promise<FullIncidentReport[]> {
  return authedRequest("/api/v1/reports/moderation-queue", accessToken);
}

export interface ModerationDecisionPayload {
  new_status: string;
  notes?: string;
  duplicate_of_report_id?: string;
  make_public?: boolean;
}

export function updateReportStatus(
  reportId: string,
  payload: ModerationDecisionPayload,
  accessToken: string | null
): Promise<FullIncidentReport> {
  return authedRequest(`/api/v1/reports/${reportId}/status`, accessToken, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export interface SimilarReportItem {
  report_id: string;
  similarity_score: number;
  category: string;
  status: string;
  state: string | null;
  description: string;
  created_at: string;
}

export interface SimilarReportsResponse {
  model_configured: boolean;
  model_version: string | null;
  threshold: number | null;
  items: SimilarReportItem[];
  note: string;
}

export function getSimilarReports(reportId: string, accessToken: string | null): Promise<SimilarReportsResponse> {
  return authedRequest(`/api/v1/reports/${reportId}/similar`, accessToken);
}
