"use client";

import { useEffect, useState } from "react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { LoadingState, NotAuthorised, RequiresLogin } from "@/components/layout/AuthGate";
import { Card, StatTile } from "@/components/ui/Card";
import { ErrorState } from "@/components/ui/EmptyState";
import { BreakdownList } from "@/components/dashboard/BreakdownList";
import { useCurrentUser } from "@/lib/use-current-user";
import { ANALYST_ROLES, hasAnyRole } from "@/lib/roles";
import { AnalyticsOverview, getAnalyticsOverview } from "@/lib/analytics-api";
import { HERITAGE_CATEGORY_LABELS, VERIFICATION_STATUS_LABELS } from "@/lib/temples-api";
import { REPORT_CATEGORY_LABELS, REPORT_STATUS_LABELS } from "@/lib/reports-api";

export default function AnalyticsPage() {
  const { user, loading, accessToken } = useCurrentUser();
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const isAnalyst = hasAnyRole(user?.role, ANALYST_ROLES);

  useEffect(() => {
    if (!accessToken || !isAnalyst) return;
    getAnalyticsOverview(accessToken)
      .then(setOverview)
      .catch(() => setError("We couldn't load analytics right now. Please try again shortly."));
  }, [accessToken, isAnalyst]);

  if (loading) return <LoadingState />;
  if (!user) return <RequiresLogin />;
  if (!isAnalyst) return <NotAuthorised />;

  return (
    <DashboardShell
      user={user}
      heading="Platform analytics"
      description="Every figure below is a live aggregate computed from the database — never simulated."
    >
      {error && <ErrorState message={error} />}

      {!overview && !error && <p className="text-ivory-300/70">Loading figures…</p>}

      {overview && (
        <div className="space-y-10">
          <p className="text-xs text-ivory-300/50">
            Generated {new Date(overview.generated_at).toLocaleString()}
          </p>

          <section>
            <h2 className="font-display text-lg font-semibold text-ivory-100">Temples</h2>
            <div className="mt-4 grid gap-5 sm:grid-cols-3">
              <Card>
                <StatTile value={overview.temples.total} label="Total temple records" />
              </Card>
              <div className="sm:col-span-2">
                <Card>
                  <p className="mb-3 text-sm font-medium text-ivory-200">By verification status</p>
                  <BreakdownList items={overview.temples.by_verification_status} labelMap={VERIFICATION_STATUS_LABELS} />
                </Card>
              </div>
            </div>
            <div className="mt-5 grid gap-5 sm:grid-cols-2">
              <Card>
                <p className="mb-3 text-sm font-medium text-ivory-200">By heritage category</p>
                <BreakdownList items={overview.temples.by_heritage_category} labelMap={HERITAGE_CATEGORY_LABELS} />
              </Card>
              <Card>
                <p className="mb-3 text-sm font-medium text-ivory-200">Top states</p>
                <BreakdownList items={overview.temples.by_state} emptyMessage="No state data yet." />
              </Card>
            </div>
          </section>

          <section>
            <h2 className="font-display text-lg font-semibold text-ivory-100">Incident reports</h2>
            <div className="mt-4 grid gap-5 sm:grid-cols-4">
              <Card>
                <StatTile value={overview.reports.total} label="Total submitted" />
              </Card>
              <Card>
                <StatTile value={overview.reports.duplicate_flagged} label="Flagged as duplicates" />
              </Card>
              <Card>
                <StatTile value={`${overview.reports.anonymous_share_pct}%`} label="Submitted anonymously" />
              </Card>
              <Card>
                <StatTile value={overview.reports.submissions_by_month.length} label="Months with activity" />
              </Card>
            </div>
            <div className="mt-5 grid gap-5 sm:grid-cols-2">
              <Card>
                <p className="mb-3 text-sm font-medium text-ivory-200">By status</p>
                <BreakdownList items={overview.reports.by_status} labelMap={REPORT_STATUS_LABELS} />
              </Card>
              <Card>
                <p className="mb-3 text-sm font-medium text-ivory-200">By category</p>
                <BreakdownList items={overview.reports.by_category} labelMap={REPORT_CATEGORY_LABELS} />
              </Card>
            </div>
            <div className="mt-5">
              <Card>
                <p className="mb-3 text-sm font-medium text-ivory-200">Top states</p>
                <BreakdownList items={overview.reports.by_state} emptyMessage="No state data yet." />
              </Card>
            </div>
          </section>

          <section>
            <h2 className="font-display text-lg font-semibold text-ivory-100">Legal resources &amp; community</h2>
            <div className="mt-4 grid gap-5 sm:grid-cols-2">
              <Card>
                <p className="mb-1 text-sm font-medium text-ivory-200">
                  Legal resources <span className="text-ivory-300/50">({overview.legal_resources.total})</span>
                </p>
                <div className="mt-3">
                  <BreakdownList items={overview.legal_resources.by_category} />
                </div>
              </Card>
              <Card>
                <p className="mb-1 text-sm font-medium text-ivory-200">
                  Organisations <span className="text-ivory-300/50">({overview.organisations.total})</span>
                </p>
                <div className="mt-3">
                  <BreakdownList items={overview.organisations.by_category} />
                </div>
              </Card>
            </div>
          </section>

          <section>
            <h2 className="font-display text-lg font-semibold text-ivory-100">Users</h2>
            <div className="mt-4 grid gap-5 sm:grid-cols-3">
              <Card>
                <StatTile value={overview.users.total} label="Registered accounts" />
              </Card>
              <Card>
                <StatTile value={overview.users.active_last_30_days} label="Active in last 30 days" />
              </Card>
              <Card>
                <p className="mb-3 text-sm font-medium text-ivory-200">By role</p>
                <BreakdownList items={overview.users.by_role} />
              </Card>
            </div>
          </section>

          <section>
            <h2 className="font-display text-lg font-semibold text-ivory-100">ML model governance</h2>
            <Card className="mt-4">
              {overview.ml_models.length === 0 ? (
                <p className="text-sm text-ivory-300/60">
                  No model has been promoted to active yet. See docs/ML_TRAINING_GUIDE.md.
                </p>
              ) : (
                <ul className="divide-y divide-brass-400/15">
                  {overview.ml_models.map((m) => (
                    <li key={`${m.task_name}-${m.version_label}`} className="flex flex-wrap items-center justify-between gap-2 py-3 first:pt-0 last:pb-0">
                      <div>
                        <p className="text-sm font-medium text-ivory-100">
                          {m.task_name.replace(/_/g, " ")} — {m.version_label}
                        </p>
                        <p className="text-xs text-ivory-300/60">{m.algorithm}</p>
                      </div>
                      {m.primary_metric_name && (
                        <p className="text-sm text-brass-400">
                          {m.primary_metric_name}: {m.primary_metric_value?.toFixed(3)}
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </section>

          <p className="text-xs text-ivory-300/50">{overview.note}</p>
        </div>
      )}
    </DashboardShell>
  );
}
