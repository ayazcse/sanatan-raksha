const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface LegalResource {
  id: string;
  title: string;
  category: string;
  source_organisation: string;
  original_url: string;
  publication_date: string | null;
  last_verified_date: string | null;
  short_explanation: string;
  jurisdiction: string;
  verification_status: string;
}

export interface LegalResourceListResponse {
  items: LegalResource[];
  total: number;
  page: number;
  page_size: number;
}

export async function searchLegalResources(params: {
  category?: string;
  jurisdiction?: string;
  q?: string;
}): Promise<LegalResourceListResponse> {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v) search.set(k, String(v));
  });
  const res = await fetch(`${API_URL}/api/v1/legal/resources?${search.toString()}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error("Unable to load legal resources right now.");
  return res.json();
}

export const LEGAL_CATEGORY_LABELS: Record<string, string> = {
  constitutional_provision: "Constitutional provision",
  central_law: "Central law",
  state_law: "State law",
  court_judgment: "Court judgment",
  government_notification: "Government notification",
  procedure: "Documented procedure",
  faq: "FAQ",
};
