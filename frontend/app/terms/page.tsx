import { PageShell } from "@/components/layout/PageShell";

export const metadata = { title: "Terms of Service" };

export default function TermsPage() {
  return (
    <PageShell title="Terms of Service" description="Last updated: 29 November 2026 · Version 1.0">
      <div className="prose-sanatan space-y-6 text-ivory-300">
        <h2 className="font-display text-xl font-semibold text-ivory-100">1. Acceptable use</h2>
        <p>
          Sanatan Raksha is a documentation and community-support platform. You may not use it to:
          publish hateful or discriminatory content against any religious, caste or ethnic group;
          make or imply an accusation against a person or group based on their identity rather than
          evidence of their individual actions; coordinate harassment, vigilante action, or doxxing
          of any individual; upload content you do not have the right to share; or submit knowingly
          false reports or documents.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">2. Verification status is not a verdict</h2>
        <p>
          A record marked "unverified" or "pending review" is not confirmed fact. A record marked
          "verified" means our moderation process checked the submitted evidence and source — it is
          not a legal finding, and property or legal records on this platform never constitute a
          declaration of ownership, encroachment, or guilt. Courts and competent authorities, not
          this platform, make legal determinations.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">3. Roles and permissions</h2>
        <p>
          Accounts are assigned a role (Registered User, Verified Contributor, Temple Representative,
          Researcher, Moderator or Administrator) that determines what you can submit, edit or
          moderate. Roles are granted and changed only by an Administrator through an audited
          process — you cannot grant yourself elevated permissions, and any attempt to do so by
          manipulating a request will be rejected by the server regardless of what a client sends.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">4. Content submissions</h2>
        <p>
          By submitting a temple record, document, legal resource or incident report, you confirm
          you have the right to share it, and you grant Sanatan Raksha a licence to display, index
          and (where you separately consent) use it to improve the platform's search, moderation and
          AI features. You may request removal of your own submissions that have not yet entered the
          verified public record.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">5. Dharma AI assistant</h2>
        <p>
          Dharma AI provides informational content about heritage, history and publicly documented
          law. It is not a lawyer, and its responses are not legal advice. It is designed to cite
          sources and to say plainly when evidence is unavailable; if it provides a citation, verify
          it against the original source before relying on it, as with any AI system.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">6. Moderation and enforcement</h2>
        <p>
          We may remove content, suspend or deactivate an account, or escalate a matter to
          authorities where content violates these terms or applicable law. Moderation decisions are
          logged in an audit trail. There is no automated in-app appeal workflow yet; to dispute a
          moderation decision, contact the platform administrator listed in your deployment's
          configuration, who can review the logged decision and your account's history directly.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">7. No warranty</h2>
        <p>
          The platform and its content are provided "as is." While we require sources and
          moderation for verified records, we cannot guarantee the completeness or current accuracy
          of every third-party source we cite. Report an error and we will review it.
        </p>

        <h2 className="font-display text-xl font-semibold text-ivory-100">8. Changes</h2>
        <p>
          We will note the version and date of these terms at the top of this page whenever they
          change, and significant changes will be announced on the platform.
        </p>
      </div>
    </PageShell>
  );
}
