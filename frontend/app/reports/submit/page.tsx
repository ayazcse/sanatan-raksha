"use client";

import { useState } from "react";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { FormField, inputClasses } from "@/components/ui/FormField";
import { Button } from "@/components/ui/Button";
import { REPORT_CATEGORY_LABELS, submitReport } from "@/lib/reports-api";
import { getAccessToken } from "@/lib/auth-client";

export default function SubmitReportPage() {
  const [category, setCategory] = useState("damage_to_heritage_structure");
  const [location, setLocation] = useState("");
  const [state, setState] = useState("");
  const [district, setDistrict] = useState("");
  const [description, setDescription] = useState("");
  const [isAnonymous, setIsAnonymous] = useState(false);
  const [consent, setConsent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (!consent) {
      setError("You must consent to submit a report.");
      return;
    }

    setSubmitting(true);
    try {
      await submitReport(
        {
          category,
          approximate_location: location,
          state: state || undefined,
          district: district || undefined,
          description,
          is_anonymous: isAnonymous,
          reporter_consent_given: consent,
        },
        getAccessToken()
      );
      setDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to submit report. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  if (done) {
    return (
      <>
        <SiteHeader />
        <main className="mx-auto min-h-[60vh] max-w-xl px-5 py-20 text-center sm:px-8">
          <h1 className="font-display text-2xl font-bold text-ivory-100">Report submitted</h1>
          <p className="mt-4 text-ivory-300">
            Thank you. Your report has entered our moderation queue and is marked "submitted" — it
            will not appear publicly unless a moderator verifies it with evidence.
            {isAnonymous ? "" : " You can track its status from your dashboard."}
          </p>
        </main>
        <SiteFooter />
      </>
    );
  }

  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-2xl px-5 py-14 sm:px-8 sm:py-20">
        <h1 className="font-display text-3xl font-bold text-ivory-100">Submit a report</h1>
        <p className="mt-3 max-w-xl text-ivory-300">
          Describe what happened, where, and when. Do not name or describe any person or group by
          their religion, caste or community — this platform documents events and evidence, not
          identity-based accusations.
        </p>

        <form onSubmit={handleSubmit} className="mt-8 space-y-5">
          <FormField label="Category" htmlFor="category">
            <select
              id="category"
              className={inputClasses}
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              {Object.entries(REPORT_CATEGORY_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </FormField>

          <FormField label="Approximate location" htmlFor="location">
            <input
              id="location"
              required
              minLength={3}
              placeholder="e.g. Near the eastern entrance of the temple complex"
              className={inputClasses}
              value={location}
              onChange={(e) => setLocation(e.target.value)}
            />
          </FormField>

          <div className="grid grid-cols-2 gap-4">
            <FormField label="State (optional)" htmlFor="state">
              <input id="state" className={inputClasses} value={state} onChange={(e) => setState(e.target.value)} />
            </FormField>
            <FormField label="District (optional)" htmlFor="district">
              <input
                id="district"
                className={inputClasses}
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
              />
            </FormField>
          </div>

          <FormField label="Description" htmlFor="description">
            <textarea
              id="description"
              required
              minLength={20}
              rows={6}
              className={inputClasses}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </FormField>

          <label className="flex items-start gap-2.5 text-sm text-ivory-300">
            <input
              type="checkbox"
              className="mt-0.5"
              checked={isAnonymous}
              onChange={(e) => setIsAnonymous(e.target.checked)}
            />
            Submit this report anonymously
          </label>

          <label className="flex items-start gap-2.5 text-sm text-ivory-300">
            <input
              type="checkbox"
              className="mt-0.5"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
            />
            I consent to this report being reviewed by our moderation team. I understand it will
            not be shown publicly unless verified, and will never be shown with my identity.
          </label>

          {error && (
            <p role="alert" className="rounded-sm border border-red-800/50 bg-red-950/30 px-3.5 py-2.5 text-sm text-red-300">
              {error}
            </p>
          )}

          <Button type="submit" disabled={submitting} className="w-full">
            {submitting ? "Submitting…" : "Submit report"}
          </Button>
        </form>
      </main>
      <SiteFooter />
    </>
  );
}
