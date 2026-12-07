import { PageShell } from "@/components/layout/PageShell";
import { Card, Badge } from "@/components/ui/Card";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { listOrganisations, ORG_CATEGORY_LABELS } from "@/lib/community-api";

export const metadata = { title: "Community Resource Directory" };

export default async function CommunityPage() {
  let result;
  let error: string | null = null;
  try {
    result = await listOrganisations({});
  } catch {
    error = "We couldn't load the resource directory right now. Please try again shortly.";
  }

  return (
    <PageShell
      title="Community Resource Directory"
      description="Temple trusts, heritage conservation organisations, legal aid resources and research institutions. Every listing carries a source and verification status."
    >
      {error && <ErrorState message={error} />}

      {result && result.total === 0 && (
        <EmptyState
          title="No organisations listed yet"
          description="Organisations can be submitted by registered users and are reviewed before publication."
        />
      )}

      {result && result.total > 0 && (
        <div className="grid gap-5 sm:grid-cols-2">
          {result.items.map((org) => (
            <Card key={org.id}>
              <div className="flex items-start justify-between gap-3">
                <h2 className="font-display text-lg font-semibold text-ivory-100">{org.name}</h2>
                <Badge tone={org.verification_status === "verified" ? "verified" : "pending"}>
                  {org.verification_status === "verified" ? "Verified" : "Pending review"}
                </Badge>
              </div>
              <p className="mt-2 text-xs text-brass-400">
                {ORG_CATEGORY_LABELS[org.category] ?? org.category}
              </p>
              {org.description && <p className="mt-3 text-sm text-ivory-300">{org.description}</p>}
              {(org.district || org.state) && (
                <p className="mt-3 text-xs text-ivory-300/60">
                  {[org.district, org.state].filter(Boolean).join(", ")}
                </p>
              )}
              {org.website && (
                <a
                  href={org.website}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-3 inline-block text-sm text-saffron-400 hover:text-saffron-200"
                >
                  Visit website
                </a>
              )}
            </Card>
          ))}
        </div>
      )}
    </PageShell>
  );
}
