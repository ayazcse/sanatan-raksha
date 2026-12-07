import { PageShell } from "@/components/layout/PageShell";
import { LinkButton } from "@/components/ui/Button";
import { Card, Badge } from "@/components/ui/Card";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { listPublicReports, REPORT_CATEGORY_LABELS, REPORT_STATUS_LABELS } from "@/lib/reports-api";

export const metadata = { title: "Community Incident Reports" };

const STATUS_TONE: Record<string, "verified" | "pending" | "rejected" | "neutral"> = {
  verified: "verified",
  resolved: "verified",
  rejected: "rejected",
};

export default async function ReportsPage() {
  let result;
  let error: string | null = null;
  try {
    result = await listPublicReports({});
  } catch {
    error = "We couldn't load public report records right now. Please try again shortly.";
  }

  return (
    <PageShell
      title="Community Incident Reports"
      description="Reports affecting devotees, temples or heritage sites. Only records a moderator has reviewed and approved for public, anonymised display appear here."
    >
      <div className="mb-10 flex flex-wrap items-center gap-4 rounded-sm border border-brass-400/20 bg-navy-800/50 px-6 py-5">
        <p className="flex-1 text-sm text-ivory-300">
          Seen something affecting a temple or heritage site? Reports are never shown as confirmed
          fact until independent moderation reviews the evidence.
        </p>
        <LinkButton href="/reports/submit" size="md">
          Submit a report
        </LinkButton>
      </div>

      {error && <ErrorState message={error} />}

      {result && result.total === 0 && (
        <EmptyState
          title="No publicly reviewed reports yet"
          description="Approved, anonymised reports will appear here once our moderation team has reviewed submitted evidence."
        />
      )}

      {result && result.total > 0 && (
        <div className="space-y-4">
          {result.items.map((r) => (
            <Card key={r.id} className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <p className="font-display text-base font-semibold text-ivory-100">
                  {REPORT_CATEGORY_LABELS[r.category] ?? r.category}
                </p>
                <p className="mt-1 text-sm text-ivory-300">
                  {[r.district, r.state].filter(Boolean).join(", ") || "Location withheld"}
                  {r.incident_date ? ` · ${r.incident_date}` : ""}
                </p>
              </div>
              <Badge tone={STATUS_TONE[r.status] ?? "neutral"}>
                {REPORT_STATUS_LABELS[r.status] ?? r.status}
              </Badge>
            </Card>
          ))}
        </div>
      )}
    </PageShell>
  );
}
