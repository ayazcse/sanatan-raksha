"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { MLModelGovernanceEntry, listMlModels } from "@/lib/admin-api";

export function MlModelsPanel({ accessToken }: { accessToken: string | null }) {
  const [models, setModels] = useState<MLModelGovernanceEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listMlModels(accessToken)
      .then(setModels)
      .catch(() => setError("Unable to load model governance data."));
  }, [accessToken]);

  return (
    <div>
      {error && <p className="text-sm text-red-400">{error}</p>}
      {models === null && <p className="text-sm text-ivory-300/60">Loading…</p>}
      {models?.length === 0 && (
        <EmptyState
          title="No models trained yet"
          description="Run ml/training/duplicate_detection/train.py (and promote.py to activate a version) to see governance data here."
        />
      )}
      <div className="space-y-3">
        {models?.map((m) => (
          <div key={m.id} className="rounded-sm border border-brass-400/20 bg-navy-800/60 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-sm font-medium text-ivory-100">
                  {m.task_name.replace(/_/g, " ")} — {m.version_label}
                </p>
                <p className="text-xs text-ivory-300/60">{m.algorithm}</p>
              </div>
              {m.is_active ? <Badge tone="verified">Active</Badge> : <Badge tone="neutral">Inactive</Badge>}
            </div>
            <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-xs text-ivory-300/70">
              {m.metrics
                .filter((metric) => metric.split === "test")
                .map((metric) => (
                  <div key={metric.metric_name}>
                    <dt className="inline text-ivory-300/50">{metric.metric_name}: </dt>
                    <dd className="inline text-ivory-200">{metric.metric_value.toFixed(3)}</dd>
                  </div>
                ))}
            </dl>
            <p className="mt-2 text-xs text-ivory-300/40">
              Trained {m.trained_at ? new Date(m.trained_at).toLocaleString() : "unknown"}
              {m.promoted_at && ` · Promoted ${new Date(m.promoted_at).toLocaleString()}`}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
