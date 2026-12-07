"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { LoadingState, RequiresLogin } from "@/components/layout/AuthGate";
import { Badge } from "@/components/ui/Card";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { ModerationQueueItem } from "@/components/dashboard/ModerationQueueItem";
import { useCurrentUser } from "@/lib/use-current-user";
import { MODERATOR_ROLES, hasAnyRole } from "@/lib/roles";
import {
  FullIncidentReport,
  REPORT_CATEGORY_LABELS,
  REPORT_STATUS_LABELS,
  listModerationQueue,
  listMyReports,
} from "@/lib/reports-api";

function statusTone(status: string): "neutral" | "verified" | "pending" | "rejected" {
  if (status === "verified" || status === "resolved") return "verified";
  if (status === "rejected" || status === "duplicate") return "rejected";
  if (status === "submitted") return "neutral";
  return "pending";
}

export default function DashboardReportsPage() {
  const { user, loading, accessToken } = useCurrentUser();
  const [myReports, setMyReports] = useState<FullIncidentReport[] | null>(null);
  const [queue, setQueue] = useState<FullIncidentReport[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const isModerator = hasAnyRole(user?.role, MODERATOR_ROLES);

  useEffect(() => {
    if (!accessToken) return;
    listMyReports(accessToken)
      .then(setMyReports)
      .catch(() => setError("We couldn't load your reports right now."));
  }, [accessToken]);

  useEffect(() => {
    if (!accessToken || !isModerator) return;
    listModerationQueue(accessToken)
      .then(setQueue)
      .catch(() => setQueue([]));
  }, [accessToken, isModerator]);

  function handleDecided(updated: FullIncidentReport) {
    setQueue((prev) => (prev ? prev.filter((r) => r.id !== updated.id) : prev));
  }

  if (loading) return <LoadingState />;
  if (!user) return <RequiresLogin />;

  return (
    <DashboardShell
      user={user}
      heading="Incident reports"
      description="Reports you've filed, and — if you moderate — the queue awaiting review."
    >
      {error && <ErrorState message={error} />}

      <section>
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="font-display text-lg font-semibold text-ivory-100">Your reports</h2>
          <Link href="/reports/submit" className="text-sm text-saffron-400 transition-colors hover:text-saffron-200">
            Submit a new report
          </Link>
        </div>
        <div className="mt-4 space-y-3">
          {myReports === null && <p className="text-sm text-ivory-300/60">Loading…</p>}
          {myReports?.length === 0 && (
            <EmptyState
              title="No reports yet"
              description="Reports you submit while signed in will appear here with their moderation status."
            />
          )}
          {myReports?.map((r) => (
            <div
              key={r.id}
              className="flex items-center justify-between gap-3 rounded-sm border border-brass-400/20 bg-navy-800/60 p-4"
            >
              <div>
                <p className="text-sm font-medium text-ivory-100">
                  {REPORT_CATEGORY_LABELS[r.category] ?? r.category}
                </p>
                <p className="text-xs text-ivory-300/60">{r.approximate_location}</p>
              </div>
              <Badge tone={statusTone(r.status)}>{REPORT_STATUS_LABELS[r.status] ?? r.status}</Badge>
            </div>
          ))}
        </div>
      </section>

      {isModerator && (
        <section className="mt-12 border-t border-brass-400/15 pt-10">
          <h2 className="font-display text-lg font-semibold text-ivory-100">Moderation queue</h2>
          <p className="mt-1 text-sm text-ivory-300/70">
            Reports submitted by anyone, awaiting a moderation decision.
          </p>
          <div className="mt-4 space-y-4">
            {queue === null && <p className="text-sm text-ivory-300/60">Loading…</p>}
            {queue?.length === 0 && (
              <EmptyState title="Queue is empty" description="Nothing is currently awaiting moderation." />
            )}
            {queue?.map((r) => (
              <ModerationQueueItem key={r.id} report={r} accessToken={accessToken} onDecided={handleDecided} />
            ))}
          </div>
        </section>
      )}
    </DashboardShell>
  );
}
