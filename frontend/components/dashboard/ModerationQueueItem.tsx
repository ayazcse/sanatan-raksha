"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { inputClasses } from "@/components/ui/FormField";
import {
  FullIncidentReport,
  REPORT_CATEGORY_LABELS,
  REPORT_STATUS_LABELS,
  SimilarReportItem,
  getSimilarReports,
  updateReportStatus,
} from "@/lib/reports-api";

const STATUS_OPTIONS = [
  "under_moderation",
  "needs_more_evidence",
  "verified",
  "rejected",
  "duplicate",
  "resolved",
];

export function ModerationQueueItem({
  report,
  accessToken,
  onDecided,
}: {
  report: FullIncidentReport;
  accessToken: string | null;
  onDecided: (updated: FullIncidentReport) => void;
}) {
  const [newStatus, setNewStatus] = useState(report.status);
  const [notes, setNotes] = useState("");
  const [duplicateOf, setDuplicateOf] = useState("");
  const [makePublic, setMakePublic] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [similar, setSimilar] = useState<SimilarReportItem[] | null>(null);
  const [similarNote, setSimilarNote] = useState<string | null>(null);
  const [checkingSimilar, setCheckingSimilar] = useState(false);

  async function checkSimilar() {
    setCheckingSimilar(true);
    try {
      const res = await getSimilarReports(report.id, accessToken);
      setSimilar(res.items);
      setSimilarNote(res.note);
    } catch {
      setSimilar([]);
      setSimilarNote("Unable to check for duplicates right now.");
    } finally {
      setCheckingSimilar(false);
    }
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const updated = await updateReportStatus(
        report.id,
        {
          new_status: newStatus,
          notes: notes || undefined,
          duplicate_of_report_id: newStatus === "duplicate" ? duplicateOf || undefined : undefined,
          make_public: makePublic,
        },
        accessToken
      );
      onDecided(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update this report.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="rounded-sm border border-brass-400/20 bg-navy-800/60 p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-ivory-100">
            {REPORT_CATEGORY_LABELS[report.category] ?? report.category}
          </p>
          <p className="mt-1 text-xs text-ivory-300/60">
            {report.approximate_location}
            {report.state ? `, ${report.state}` : ""}
          </p>
        </div>
        <Badge tone="pending">{REPORT_STATUS_LABELS[report.status] ?? report.status}</Badge>
      </div>
      <p className="mt-3 text-sm text-ivory-300">{report.description}</p>

      <button
        type="button"
        onClick={checkSimilar}
        disabled={checkingSimilar}
        className="mt-3 text-xs text-saffron-400 transition-colors hover:text-saffron-200 disabled:opacity-60"
      >
        {checkingSimilar ? "Checking…" : "Check for possible duplicates"}
      </button>
      {similar !== null && (
        <div className="mt-2 space-y-1.5 border-l-2 border-brass-400/30 pl-3">
          {similar.length === 0 ? (
            <p className="text-xs text-ivory-300/60">{similarNote}</p>
          ) : (
            similar.map((s) => (
              <p key={s.report_id} className="text-xs text-ivory-300">
                {(s.similarity_score * 100).toFixed(0)}% similar — {s.description.slice(0, 110)}
                {s.description.length > 110 ? "…" : ""}
              </p>
            ))
          )}
        </div>
      )}

      <form onSubmit={submit} className="mt-4 flex flex-wrap items-end gap-3 border-t border-brass-400/15 pt-4">
        <div>
          <label className="block text-xs text-ivory-300/70" htmlFor={`status-${report.id}`}>
            New status
          </label>
          <select
            id={`status-${report.id}`}
            value={newStatus}
            onChange={(e) => setNewStatus(e.target.value)}
            className="mt-1 rounded-sm border border-brass-400/30 bg-navy-800 px-2.5 py-1.5 text-sm text-ivory-100 focus:border-saffron-500 focus:outline-none"
          >
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>
                {REPORT_STATUS_LABELS[s] ?? s}
              </option>
            ))}
          </select>
        </div>

        {newStatus === "duplicate" && (
          <div>
            <label className="block text-xs text-ivory-300/70" htmlFor={`dup-${report.id}`}>
              Duplicate of (report ID)
            </label>
            <input
              id={`dup-${report.id}`}
              value={duplicateOf}
              onChange={(e) => setDuplicateOf(e.target.value)}
              className="mt-1 w-52 rounded-sm border border-brass-400/30 bg-navy-800 px-2.5 py-1.5 text-sm text-ivory-100 focus:border-saffron-500 focus:outline-none"
            />
          </div>
        )}

        <label className="flex items-center gap-1.5 pb-2 text-xs text-ivory-300">
          <input
            type="checkbox"
            checked={makePublic}
            onChange={(e) => setMakePublic(e.target.checked)}
            className="accent-saffron-500"
          />
          Publish to public listing
        </label>

        <div className="min-w-[180px] flex-1">
          <label className="block text-xs text-ivory-300/70" htmlFor={`notes-${report.id}`}>
            Notes
          </label>
          <input
            id={`notes-${report.id}`}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            className={inputClasses + " py-1.5 text-sm"}
          />
        </div>

        <Button type="submit" size="md" disabled={submitting}>
          {submitting ? "Saving…" : "Save decision"}
        </Button>
      </form>
      {error && <p className="mt-2 text-xs text-red-400">{error}</p>}
    </div>
  );
}
