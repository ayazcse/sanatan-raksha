"use client";

import { useEffect, useState } from "react";
import { AuditLogEntry, listAuditLog } from "@/lib/admin-api";

export function AuditLogPanel({ accessToken }: { accessToken: string | null }) {
  const [entries, setEntries] = useState<AuditLogEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listAuditLog(accessToken)
      .then((res) => setEntries(res.items))
      .catch(() => setError("Unable to load the audit log."));
  }, [accessToken]);

  return (
    <div>
      {error && <p className="text-sm text-red-400">{error}</p>}
      {entries === null && <p className="text-sm text-ivory-300/60">Loading…</p>}
      {entries?.length === 0 && <p className="text-sm text-ivory-300/60">No privileged actions recorded yet.</p>}
      <ul className="divide-y divide-brass-400/15">
        {entries?.map((e) => (
          <li key={e.id} className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm">
            <div>
              <p className="text-ivory-100">{e.action.replace(/_/g, " ")}</p>
              {e.target_table && (
                <p className="text-xs text-ivory-300/50">
                  {e.target_table}
                  {e.target_id ? ` · ${e.target_id.slice(0, 8)}…` : ""}
                </p>
              )}
            </div>
            <p className="text-xs text-ivory-300/50">{new Date(e.created_at).toLocaleString()}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}
