import { PageShell } from "@/components/layout/PageShell";

export const metadata = { title: "Privacy Policy" };

export default function PrivacyPage() {
  return (
    <PageShell title="Privacy Policy" description="Last updated: 29 November 2026 · Version 1.0">
      <div className="prose-sanatan space-y-6 text-ivory-300">
        <p>
          This policy explains what personal data Sanatan Raksha collects, why, and what control
          you have over it. It applies to the Sanatan Raksha website and API.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">1. What we collect</h2>
        <p>
          Account data: your name, email address, phone number (optional), and a securely hashed
          password — we never store or log your password in plain text. Content you submit: temple
          records, documents, incident reports and their evidence, legal resource suggestions, and
          messages to Dharma AI. Usage data: login timestamps and, for privileged actions, an
          audit-log entry recording who did what and when.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">2. Incident reports and sensitive content</h2>
        <p>
          If you submit an incident report, your identity and any evidence you upload are visible
          only to moderators and administrators unless you explicitly consent otherwise. Anonymous
          reporting is available where legally and technically feasible. A report's public,
          aggregate appearance in analytics requires moderator approval and strips any personally
          identifying detail.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">3. Consent</h2>
        <p>
          We keep an append-only record of what you have consented to and when — including consent
          for analytics and for your submitted content to be used in model training. Withdrawing
          consent is recorded as a new entry rather than erasing history, so we can always show you
          (or an auditor) exactly what was agreed to and when it changed.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">4. Model training</h2>
        <p>
          We do not train any model on your private conversations, passwords, contact details or
          unresolved sensitive evidence. Only content you have separately consented to for model
          training, that has passed moderation, and that has had personal information removed or
          masked, is eligible to enter a training dataset. You can withdraw this consent at any
          time from your account settings.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">5. Account deletion</h2>
        <p>
          You can request account deletion from your account settings. We review each request
          rather than deleting immediately, because some records (audit logs, and content referenced
          in an active legal or property dispute) may need to be retained in anonymised form for
          integrity and legal reasons. We will tell you what was deleted and what was retained, and
          why.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">6. Data sharing</h2>
        <p>
          We do not sell personal data. We share data with law enforcement or courts only when
          legally compelled to do so. Our optional AI features may send your message text to a
          third-party AI provider (Google Gemini or an OpenAI-compatible provider) you can review in
          our <a href="/legal" className="underline">Legal Awareness Centre</a> integration notes;
          this only happens if AI features are enabled for your request.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">7. Security</h2>
        <p>
          Passwords are hashed with bcrypt. Access to privileged actions is controlled by
          server-verified roles, never by client-supplied data. See our{" "}
          <a href="/terms" className="underline">Terms of Service</a> and published{" "}
          <span className="font-mono text-sm">SECURITY.md</span> for more detail.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">8. Contact</h2>
        <p>
          For privacy questions or to exercise your rights over your data, use the account deletion
          request tool in your dashboard settings, or contact the platform administrator listed in
          your deployment's configuration. A self-service data-export tool is planned but not yet
          available; until it is, you can request a copy of your data from the administrator
          directly.
        </p>
      </div>
    </PageShell>
  );
}
