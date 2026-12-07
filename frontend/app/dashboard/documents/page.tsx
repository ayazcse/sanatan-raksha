"use client";

import { DashboardShell } from "@/components/layout/DashboardShell";
import { LoadingState, RequiresLogin } from "@/components/layout/AuthGate";
import { EmptyState } from "@/components/ui/EmptyState";
import { useCurrentUser } from "@/lib/use-current-user";

export default function DashboardDocumentsPage() {
  const { user, loading } = useCurrentUser();

  if (loading) return <LoadingState />;
  if (!user) return <RequiresLogin />;

  return (
    <DashboardShell
      user={user}
      heading="Heritage documents"
      description="Scanned manuscripts, inscriptions and archival records tied to temple and property submissions."
    >
      <EmptyState
        title="Not built yet"
        description="The heritage preservation archive (manuscript and inscription uploads with OCR) hasn't been implemented in this deployment yet. It's tracked in docs/KNOWN_LIMITATIONS.md rather than shown here as if it existed — temples, legal resources, incident reports and the community directory are all fully functional in the meantime."
      />
    </DashboardShell>
  );
}
