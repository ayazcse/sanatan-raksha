"use client";

import { useState } from "react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { LoadingState, RequiresLogin } from "@/components/layout/AuthGate";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { FormField, inputClasses } from "@/components/ui/FormField";
import { useCurrentUser } from "@/lib/use-current-user";
import { CONSENT_TYPES, recordConsent, requestAccountDeletion, updateMyProfile } from "@/lib/api";
import { clearTokens } from "@/lib/auth-client";
import { useRouter } from "next/navigation";
import { ROLE_LABELS } from "@/lib/roles";

const POLICY_VERSION = "2026-12-02";

export default function DashboardSettingsPage() {
  const { user, loading, accessToken, refresh } = useCurrentUser();
  const router = useRouter();

  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileMessage, setProfileMessage] = useState<string | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);

  const [consentSaving, setConsentSaving] = useState<string | null>(null);
  const [consentMessage, setConsentMessage] = useState<string | null>(null);

  const [deletionReason, setDeletionReason] = useState("");
  const [deletionSubmitting, setDeletionSubmitting] = useState(false);
  const [deletionMessage, setDeletionMessage] = useState<string | null>(null);
  const [deletionError, setDeletionError] = useState<string | null>(null);

  if (loading) return <LoadingState />;
  if (!user || !accessToken) return <RequiresLogin />;

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault();
    setProfileSaving(true);
    setProfileError(null);
    setProfileMessage(null);
    try {
      await updateMyProfile(
        { full_name: fullName || undefined, phone_number: phone || undefined },
        accessToken as string
      );
      setProfileMessage("Profile updated.");
      refresh();
    } catch (err) {
      setProfileError(err instanceof Error ? err.message : "Unable to update your profile.");
    } finally {
      setProfileSaving(false);
    }
  }

  async function toggleConsent(consentType: string, granted: boolean) {
    setConsentSaving(consentType);
    setConsentMessage(null);
    try {
      await recordConsent({ consent_type: consentType, granted, policy_version: POLICY_VERSION }, accessToken as string);
      setConsentMessage("Preference saved.");
    } catch {
      setConsentMessage("Unable to save that preference right now.");
    } finally {
      setConsentSaving(null);
    }
  }

  async function submitDeletion(e: React.FormEvent) {
    e.preventDefault();
    setDeletionSubmitting(true);
    setDeletionError(null);
    setDeletionMessage(null);
    try {
      const res = await requestAccountDeletion(deletionReason || undefined, accessToken as string);
      setDeletionMessage(res.message);
    } catch (err) {
      setDeletionError(err instanceof Error ? err.message : "Unable to submit your request right now.");
    } finally {
      setDeletionSubmitting(false);
    }
  }

  function handleLogout() {
    clearTokens();
    router.push("/");
    router.refresh();
  }

  return (
    <DashboardShell user={user} heading="Account settings" description="Manage your profile, consent preferences and data.">
      <div className="space-y-10">
        <section>
          <h2 className="font-display text-lg font-semibold text-ivory-100">Profile</h2>
          <Card className="mt-4">
            <dl className="grid gap-4 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-ivory-300/60">Email</dt>
                <dd className="mt-0.5 text-ivory-100">{user.email}</dd>
              </div>
              <div>
                <dt className="text-ivory-300/60">Role</dt>
                <dd className="mt-0.5 text-ivory-100">{ROLE_LABELS[user.role] ?? user.role}</dd>
              </div>
            </dl>
            <form onSubmit={saveProfile} className="mt-6 grid gap-4 sm:grid-cols-2">
              <FormField label="Full name" htmlFor="full_name">
                <input
                  id="full_name"
                  className={inputClasses}
                  placeholder={user.full_name}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                />
              </FormField>
              <FormField label="Phone number" htmlFor="phone">
                <input
                  id="phone"
                  className={inputClasses}
                  placeholder={user.phone_number ?? "Not provided"}
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                />
              </FormField>
              <div className="sm:col-span-2">
                <Button type="submit" disabled={profileSaving}>
                  {profileSaving ? "Saving…" : "Save changes"}
                </Button>
                {profileMessage && <p className="mt-2 text-sm text-verdigris-400">{profileMessage}</p>}
                {profileError && <p className="mt-2 text-sm text-red-400">{profileError}</p>}
              </div>
            </form>
          </Card>
        </section>

        <section>
          <h2 className="font-display text-lg font-semibold text-ivory-100">Data use preferences</h2>
          <p className="mt-1 text-sm text-ivory-300/70">
            These are recorded as consent records, each tied to policy version {POLICY_VERSION}.
          </p>
          <Card className="mt-4">
            <div className="space-y-4">
              {CONSENT_TYPES.map((c) => (
                <div key={c.value} className="flex items-center justify-between gap-4">
                  <p className="text-sm text-ivory-200">{c.label}</p>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="secondary"
                      size="md"
                      disabled={consentSaving === c.value}
                      onClick={() => toggleConsent(c.value, true)}
                    >
                      Allow
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="md"
                      disabled={consentSaving === c.value}
                      onClick={() => toggleConsent(c.value, false)}
                    >
                      Decline
                    </Button>
                  </div>
                </div>
              ))}
            </div>
            {consentMessage && <p className="mt-4 text-sm text-ivory-300/70">{consentMessage}</p>}
          </Card>
        </section>

        <section>
          <h2 className="font-display text-lg font-semibold text-ivory-100">Session</h2>
          <Card className="mt-4">
            <p className="text-sm text-ivory-300">Sign out of Sanatan Raksha on this device.</p>
            <Button type="button" variant="secondary" className="mt-4" onClick={handleLogout}>
              Log out
            </Button>
          </Card>
        </section>

        <section>
          <h2 className="font-display text-lg font-semibold text-red-300">Delete account</h2>
          <p className="mt-1 text-sm text-ivory-300/70">
            This submits a request for our team to review — some records (audit logs, or data referenced in an
            active legal/property dispute) may need to be retained or anonymised rather than deleted outright. See
            the <a href="/privacy" className="text-saffron-400 hover:text-saffron-200">Privacy Policy</a> for details.
          </p>
          <Card className="mt-4 border-red-900/40">
            <form onSubmit={submitDeletion}>
              <FormField label="Reason (optional)" htmlFor="deletion_reason">
                <textarea
                  id="deletion_reason"
                  className={inputClasses}
                  rows={3}
                  value={deletionReason}
                  onChange={(e) => setDeletionReason(e.target.value)}
                />
              </FormField>
              <Button type="submit" variant="secondary" className="mt-4 border-red-800/50 text-red-300 hover:bg-red-950/30" disabled={deletionSubmitting}>
                {deletionSubmitting ? "Submitting…" : "Request account deletion"}
              </Button>
              {deletionMessage && <p className="mt-3 text-sm text-verdigris-400">{deletionMessage}</p>}
              {deletionError && <p className="mt-3 text-sm text-red-400">{deletionError}</p>}
            </form>
          </Card>
        </section>
      </div>
    </DashboardShell>
  );
}
