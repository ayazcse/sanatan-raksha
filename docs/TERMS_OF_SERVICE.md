# Terms of Service

**Last updated: 29 November 2026 · Version 1.0**

This is the canonical markdown source for the terms also served live at `/terms`
(`frontend/app/terms/page.tsx`). Keep both in sync — if you edit one, edit the other in the same
commit. **As with `docs/PRIVACY_POLICY.md`, this is a reasonable template, not a substitute for
review by a qualified lawyer before a real production launch.**

## 1. Acceptable use

Sanatan Raksha is a documentation and community-support platform. You may not use it to:

- publish hateful or discriminatory content against any religious, caste, or ethnic group;
- make or imply an accusation against a person or group based on their identity rather than evidence
  of their individual actions;
- coordinate harassment, vigilante action, or doxxing of any individual;
- upload content you do not have the right to share; or
- submit knowingly false reports or documents.

These are not aspirational — several are enforced structurally, not just by this policy: there is no
field in the schema to even record an alleged perpetrator's identity group (see
`docs/DATABASE_SCHEMA.md`), and there is no feature anywhere in the product for compiling or
publishing a list of accused individuals.

## 2. Verification status is not a verdict

A record marked "unverified" or "pending review" is not confirmed fact. A record marked "verified"
means our moderation process checked the submitted evidence and source — it is not a legal finding,
and property or legal records on this platform never constitute a declaration of ownership,
encroachment, or guilt. Courts and competent authorities, not this platform, make legal
determinations. This applies equally to Dharma AI's output — see §5.

## 3. Roles and permissions

Accounts are assigned a role (Registered User, Verified Contributor, Temple Representative,
Researcher, Moderator, or Administrator) that determines what you can submit, edit, or moderate.
Roles are granted and changed only by an Administrator through an audited process
(`PATCH /admin/users/{id}/role`) — you cannot grant yourself elevated permissions, and any attempt to
do so by manipulating a request will be rejected by the server regardless of what a client sends,
because every privileged endpoint re-checks your role against the database on every request, not
against a token claim (see `docs/SECURITY.md`).

## 4. Content submissions

By submitting a temple record, document, legal resource, or incident report, you confirm you have
the right to share it, and you grant Sanatan Raksha a licence to display, index, and — where you
separately consent — use it to improve the platform's search, moderation, and AI features. You may
request removal of your own submissions that have not yet entered the verified public record.

## 5. Dharma AI assistant

Dharma AI provides informational content about heritage, history, and publicly documented law. **It
is not a lawyer, and its responses are not legal advice.** It is designed to cite sources, separate
fact from allegation/opinion, and say plainly when evidence is unavailable — see the full system
prompt in `docs/AI_RAG_GUIDE.md`. If it provides a citation, verify it against the original source
before relying on it, as with any AI system. When Dharma AI is not configured for a given deployment
(no AI provider credentials set), the platform says so plainly rather than offering a chat interface
that would silently fail — it never fabricates a response in either state.

## 6. Moderation and enforcement

We may remove content, suspend, or deactivate an account, or escalate a matter to authorities where
content violates these terms or applicable law. Moderation decisions are logged in an audit trail
(`audit_logs`, `report_verification`). **There is currently no automated in-app appeal workflow** —
to dispute a moderation decision, contact the platform administrator listed in your deployment's
configuration, who can review the logged decision and your account's history directly. (An earlier
draft of this document, and of the `/terms` page, referred to an in-app appeal process that was never
actually built — corrected here rather than left standing.)

## 7. No warranty

The platform and its content are provided "as is." While we require sources and moderation for
verified records, we cannot guarantee the completeness or current accuracy of every third-party
source we cite — see `docs/DATA_SOURCES.md` for exactly what's been seeded and where it came from.
Report an error and we will review it.

## 8. Changes

We will note the version and date of these terms at the top of this document and the `/terms` page
whenever they change, and significant changes will be announced on the platform.
