"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { DeletionRequest, listDeletionRequests, processDeletionRequest } from "@/lib/admin-api";

export function DeletionRequestsPanel({ accessToken }: { accessToken: string | null }) {
  const [requests, setRequests] = useState<DeletionRequest[] | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listDeletionRequests(accessToken)
      .then(setRequests)
      .catch(() => setError("Unable to load deletion requests."));
  }, [accessToken]);

  async function handle(id: string, newStatus: "processed" | "rejected") {
    setBusyId(id);
    try {
      await processDeletionRequest(id, newStatus, accessToken);
      setRequests((prev) => prev?.filter((r) => r.id !== id) ?? null);
    } catch {
      setError("Unable to update that request.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div>
      {error && <p className="text-sm text-red-400">{error}</p>}
      {requests === null && <p className="text-sm text-ivory-300/60">Loading…</p>}
      {requests?.length === 0 && (
        <EmptyState title="No pending requests" description="Account deletion requests will appear here for review." />
      )}
      <div className="space-y-2">
        {requests?.map((r) => (
          <div key={r.id} className="flex flex-wrap items-center justify-between gap-3 rounded-sm border border-brass-400/20 bg-navy-800/60 p-4">
            <div>
              <p className="text-sm font-medium text-ivory-100">{r.user_email}</p>
              {r.reason && <p className="mt-1 text-xs text-ivory-300/70">{r.reason}</p>}
              <p className="mt-1 text-xs text-ivory-300/50">
                Requested {new Date(r.created_at).toLocaleDateString()}
              </p>
            </div>
            <div className="flex gap-2">
              <Button type="button" variant="secondary" size="md" disabled={busyId === r.id} onClick={() => handle(r.id, "processed")}>
                Mark processed
              </Button>
              <Button type="button" variant="ghost" size="md" disabled={busyId === r.id} onClick={() => handle(r.id, "rejected")}>
                Reject
              </Button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
