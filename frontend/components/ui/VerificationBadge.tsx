import { Badge } from "@/components/ui/Card";

const LABELS: Record<string, { label: string; tone: "neutral" | "verified" | "pending" | "rejected" }> = {
  verified: { label: "Verified", tone: "verified" },
  unverified: { label: "Unverified", tone: "neutral" },
  pending_review: { label: "Pending review", tone: "pending" },
  rejected: { label: "Rejected", tone: "rejected" },
  needs_more_evidence: { label: "Needs more evidence", tone: "pending" },
};

export function VerificationBadge({ status }: { status: string }) {
  const entry = LABELS[status] ?? { label: status, tone: "neutral" as const };
  return <Badge tone={entry.tone}>{entry.label}</Badge>;
}
