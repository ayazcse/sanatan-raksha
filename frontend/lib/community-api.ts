const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface Organisation {
  id: string;
  name: string;
  category: string;
  description: string | null;
  state: string | null;
  district: string | null;
  website: string | null;
  source_url: string | null;
  verification_status: string;
}

export interface OrganisationListResponse {
  items: Organisation[];
  total: number;
  page: number;
  page_size: number;
}

export async function listOrganisations(params: { category?: string; state?: string; q?: string }) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v) search.set(k, String(v));
  });
  const res = await fetch(`${API_URL}/api/v1/community/organisations?${search.toString()}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error("Unable to load the community directory right now.");
  return res.json() as Promise<OrganisationListResponse>;
}

export const ORG_CATEGORY_LABELS: Record<string, string> = {
  temple_trust: "Temple trust",
  heritage_conservation: "Heritage conservation",
  legal_aid: "Legal aid",
  research_institution: "Research institution",
  restoration_initiative: "Restoration initiative",
  volunteer_program: "Volunteer programme",
  public_facility: "Public facility",
};
