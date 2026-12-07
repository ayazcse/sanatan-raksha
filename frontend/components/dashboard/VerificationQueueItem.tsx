"use client";

import { useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { inputClasses } from "@/components/ui/FormField";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { HERITAGE_CATEGORY_LABELS, TempleSummary, updateVerificationStatus } from "@/lib/temples-api";

const STATUS_OPTIONS = ["pending_review", "verified", "rejected", "needs_more_evidence"];

export function VerificationQueueItem({
  temple,
  accessToken,
  onDecided,
}: {
  temple: TempleSummary;
  accessToken: string | null;
  onDecided: (templeId: string) => void;
}) {
  const [newStatus, setNewStatus] = useState("verified");
  const [note, setNote] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await updateVerificationStatus(temple.id, newStatus, note || undefined, accessToken);
      onDecided(temple.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update this record.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="rounded-sm border border-brass-400/20 bg-navy-800/60 p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <Link
            href={`/temples/${temple.slug}`}
            target="_blank"
            className="text-sm font-medium text-ivory-100 hover:text-saffron-300"
          >
            {temple.name}
          </Link>
          <p className="mt-1 text-xs text-ivory-300/60">
            {temple.district}, {temple.state} ·{" "}
            {HERITAGE_CATEGORY_LABELS[temple.heritage_category] ?? temple.heritage_category}
          </p>
        </div>
        <VerificationBadge status={temple.verification_status} />
      </div>

      <form onSubmit={submit} className="mt-4 flex flex-wrap items-end gap-3 border-t border-brass-400/15 pt-4">
        <div>
          <label className="block text-xs text-ivory-300/70" htmlFor={`vstatus-${temple.id}`}>
            Decision
          </label>
          <select
            id={`vstatus-${temple.id}`}
            value={newStatus}
            onChange={(e) => setNewStatus(e.target.value)}
            className="mt-1 rounded-sm border border-brass-400/30 bg-navy-800 px-2.5 py-1.5 text-sm text-ivory-100 focus:border-saffron-500 focus:outline-none"
          >
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>
                {s.replace(/_/g, " ")}
              </option>
            ))}
          </select>
        </div>
        <div className="min-w-[180px] flex-1">
          <label className="block text-xs text-ivory-300/70" htmlFor={`vnote-${temple.id}`}>
            Note (e.g. source checked)
          </label>
          <input
            id={`vnote-${temple.id}`}
            value={note}
            onChange={(e) => setNote(e.target.value)}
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
