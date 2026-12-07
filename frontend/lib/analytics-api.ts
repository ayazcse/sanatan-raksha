const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface BreakdownItem {
  label: string;
  count: number;
}

export interface TimeSeriesPoint {
  period: string;
  count: number;
}

export interface MLModelSummary {
  task_name: string;
  version_label: string;
  algorithm: string;
  is_active: boolean;
  trained_at: string | null;
  primary_metric_name: string | null;
  primary_metric_value: number | null;
}

export interface AnalyticsOverview {
  generated_at: string;
  temples: {
    total: number;
    by_verification_status: BreakdownItem[];
    by_heritage_category: BreakdownItem[];
    by_state: BreakdownItem[];
  };
  reports: {
    total: number;
    by_status: BreakdownItem[];
    by_category: BreakdownItem[];
    by_state: BreakdownItem[];
    submissions_by_month: TimeSeriesPoint[];
    duplicate_flagged: number;
    anonymous_share_pct: number;
  };
  legal_resources: { total: number; by_category: BreakdownItem[] };
  organisations: { total: number; by_category: BreakdownItem[]; by_verification_status: BreakdownItem[] };
  users: { total: number; by_role: BreakdownItem[]; active_last_30_days: number };
  ml_models: MLModelSummary[];
  moderation: {
    pending_temple_verifications: number;
    pending_report_moderation: number;
    pending_deletion_requests: number;
  };
  note: string;
}

export class AnalyticsApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function getAnalyticsOverview(accessToken: string | null): Promise<AnalyticsOverview> {
  const res = await fetch(`${API_URL}/api/v1/analytics/overview`, {
    headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    cache: "no-store",
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new AnalyticsApiError(res.status, body.detail ?? "Unable to load analytics.");
  }
  return res.json();
}
