"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { LoadingState, RequiresLogin } from "@/components/layout/AuthGate";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { VerificationQueueItem } from "@/components/dashboard/VerificationQueueItem";
import { useCurrentUser } from "@/lib/use-current-user";
import { MODERATOR_ROLES, hasAnyRole } from "@/lib/roles";
import { HERITAGE_CATEGORY_LABELS, TempleSummary, listMyTemples, listVerificationQueue } from "@/lib/temples-api";

export default function DashboardTemplesPage() {
  const { user, loading, accessToken } = useCurrentUser();
  const [myTemples, setMyTemples] = useState<TempleSummary[] | null>(null);
  const [queue, setQueue] = useState<TempleSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const isModerator = hasAnyRole(user?.role, MODERATOR_ROLES);

  useEffect(() => {
    if (!accessToken) return;
    listMyTemples(accessToken)
      .then(setMyTemples)
      .catch(() => setError("We couldn't load your temple submissions right now."));
  }, [accessToken]);

  useEffect(() => {
    if (!accessToken || !isModerator) return;
    listVerificationQueue(accessToken)
      .then(setQueue)
      .catch(() => setQueue([]));
  }, [accessToken, isModerator]);

  function handleDecided(templeId: string) {
    setQueue((prev) => (prev ? prev.filter((t) => t.id !== templeId) : prev));
  }

  if (loading) return <LoadingState />;
  if (!user) return <RequiresLogin />;

  return (
    <DashboardShell
      user={user}
      heading="Temple records"
      description="Temple submissions you've made, and — if you moderate — the verification queue."
    >
      {error && <ErrorState message={error} />}

      <section>
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="font-display text-lg font-semibold text-ivory-100">Your submissions</h2>
          <Link href="/temples" className="text-sm text-saffron-400 transition-colors hover:text-saffron-200">
            Browse the directory
          </Link>
        </div>
        <div className="mt-4 space-y-3">
          {myTemples === null && <p className="text-sm text-ivory-300/60">Loading…</p>}
          {myTemples?.length === 0 && (
            <EmptyState
              title="No submissions yet"
              description="Temple records you add will appear here along with their verification status."
            />
          )}
          {myTemples?.map((t) => (
            <Link
              key={t.id}
              href={`/temples/${t.slug}`}
              className="flex items-center justify-between gap-3 rounded-sm border border-brass-400/20 bg-navy-800/60 p-4 transition-colors hover:border-saffron-500/40"
            >
              <div>
                <p className="text-sm font-medium text-ivory-100">{t.name}</p>
                <p className="text-xs text-ivory-300/60">
                  {t.district}, {t.state} · {HERITAGE_CATEGORY_LABELS[t.heritage_category] ?? t.heritage_category}
                </p>
              </div>
              <VerificationBadge status={t.verification_status} />
            </Link>
          ))}
        </div>
      </section>

      {isModerator && (
        <section className="mt-12 border-t border-brass-400/15 pt-10">
          <h2 className="font-display text-lg font-semibold text-ivory-100">Verification queue</h2>
          <p className="mt-1 text-sm text-ivory-300/70">
            Temple records submitted by anyone, awaiting a verification decision.
          </p>
          <div className="mt-4 space-y-4">
            {queue === null && <p className="text-sm text-ivory-300/60">Loading…</p>}
            {queue?.length === 0 && (
              <EmptyState title="Queue is empty" description="Nothing is currently awaiting verification." />
            )}
            {queue?.map((t) => (
              <VerificationQueueItem key={t.id} temple={t} accessToken={accessToken} onDecided={handleDecided} />
            ))}
          </div>
        </section>
      )}
    </DashboardShell>
  );
}
