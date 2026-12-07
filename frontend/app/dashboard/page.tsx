"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { LoadingState, RequiresLogin } from "@/components/layout/AuthGate";
import { Card, StatTile } from "@/components/ui/Card";
import { useCurrentUser } from "@/lib/use-current-user";
import { ANALYST_ROLES, MODERATOR_ROLES, hasAnyRole } from "@/lib/roles";
import { listMyReports, FullIncidentReport } from "@/lib/reports-api";
import { listMyTemples } from "@/lib/temples-api";
import { TempleSummary } from "@/lib/temples-api";
import { getAnalyticsOverview, AnalyticsOverview } from "@/lib/analytics-api";

export default function DashboardOverviewPage() {
  const { user, loading, accessToken } = useCurrentUser();
  const [reports, setReports] = useState<FullIncidentReport[] | null>(null);
  const [temples, setTemples] = useState<TempleSummary[] | null>(null);
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);

  const isAnalyst = hasAnyRole(user?.role, ANALYST_ROLES);
  const isModerator = hasAnyRole(user?.role, MODERATOR_ROLES);

  useEffect(() => {
    if (!accessToken) return;
    listMyReports(accessToken).then(setReports).catch(() => setReports([]));
    listMyTemples(accessToken).then(setTemples).catch(() => setTemples([]));
  }, [accessToken]);

  useEffect(() => {
    if (!accessToken || !isAnalyst) return;
    getAnalyticsOverview(accessToken).then(setOverview).catch(() => setOverview(null));
  }, [accessToken, isAnalyst]);

  if (loading) return <LoadingState />;
  if (!user) return <RequiresLogin />;

  return (
    <DashboardShell user={user} heading={`Welcome back, ${user.full_name.split(" ")[0]}`}>
      <div className="grid gap-5 sm:grid-cols-3">
        <Card>
          <StatTile value={reports?.length ?? "—"} label="Reports you've submitted" />
        </Card>
        <Card>
          <StatTile value={temples?.length ?? "—"} label="Temple records you've submitted" />
        </Card>
        <Card>
          <StatTile
            value={reports?.filter((r) => r.status === "verified" || r.status === "resolved").length ?? "—"}
            label="Of yours resolved or verified"
          />
        </Card>
      </div>

      {isModerator && (
        <section className="mt-10">
          <h2 className="font-display text-lg font-semibold text-ivory-100">Moderation backlog</h2>
          <div className="mt-4 grid gap-5 sm:grid-cols-3">
            <Card>
              <StatTile
                value={overview?.moderation.pending_report_moderation ?? "—"}
                label="Reports awaiting review"
              />
            </Card>
            <Card>
              <StatTile
                value={overview?.moderation.pending_temple_verifications ?? "—"}
                label="Temples awaiting verification"
              />
            </Card>
            <Card>
              <StatTile
                value={overview?.moderation.pending_deletion_requests ?? "—"}
                label="Account deletion requests"
              />
            </Card>
          </div>
          <Link
            href="/admin"
            className="mt-4 inline-block text-sm text-saffron-400 transition-colors hover:text-saffron-200"
          >
            Open the moderation and admin panel
          </Link>
        </section>
      )}

      <section className="mt-10">
        <h2 className="font-display text-lg font-semibold text-ivory-100">Jump to</h2>
        <div className="mt-4 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          <Link href="/dashboard/reports">
            <Card className="h-full transition-colors hover:border-saffron-500/40">
              <p className="font-display font-semibold text-ivory-100">Your reports</p>
              <p className="mt-2 text-sm text-ivory-300">
                Track the status of incidents you've reported, or review the public moderation queue.
              </p>
            </Card>
          </Link>
          <Link href="/dashboard/temples">
            <Card className="h-full transition-colors hover:border-saffron-500/40">
              <p className="font-display font-semibold text-ivory-100">Your temple submissions</p>
              <p className="mt-2 text-sm text-ivory-300">
                See the verification status of temple records you've added or edited.
              </p>
            </Card>
          </Link>
          {isAnalyst && (
            <Link href="/dashboard/analytics">
              <Card className="h-full transition-colors hover:border-saffron-500/40">
                <p className="font-display font-semibold text-ivory-100">Platform analytics</p>
                <p className="mt-2 text-sm text-ivory-300">
                  State-wise and category-wise breakdowns computed live from the database.
                </p>
              </Card>
            </Link>
          )}
          <Link href="/dashboard/settings">
            <Card className="h-full transition-colors hover:border-saffron-500/40">
              <p className="font-display font-semibold text-ivory-100">Account settings</p>
              <p className="mt-2 text-sm text-ivory-300">
                Update your profile, manage consent records, or request account deletion.
              </p>
            </Card>
          </Link>
        </div>
      </section>
    </DashboardShell>
  );
}
