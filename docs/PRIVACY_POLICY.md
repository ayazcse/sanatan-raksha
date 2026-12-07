# Privacy Policy

**Last updated: 29 November 2026 · Version 1.0**

This is the canonical markdown source for the policy also served live at `/privacy`
(`frontend/app/privacy/page.tsx`). Keep both in sync — if you edit one, edit the other in the same
commit. This explains what personal data Sanatan Raksha collects, why, and what control you have
over it. It applies to the Sanatan Raksha website and API.

**This is a template appropriate for a demonstration/development deployment, not a substitute for
review by a qualified lawyer before a real production launch** — particularly for compliance with
India's Digital Personal Data Protection Act, 2023 (DPDPA) and any other applicable law for your
deployment's actual jurisdiction and user base. Nothing here should be read as legal advice (see
`docs/SECURITY.md`'s disclaimer and `docs/TERMS_OF_SERVICE.md` §5 for the same principle applied to
Dharma AI).

## 1. What we collect

- **Account data:** your name, email address, phone number (optional), and a securely bcrypt-hashed
  password — we never store or log your password in plain text (see `docs/SECURITY.md`).
- **Content you submit:** temple records, documents, incident reports and their evidence, legal
  resource suggestions, and messages to Dharma AI.
- **Usage data:** login timestamps and, for privileged actions, an audit-log entry recording who did
  what and when (`audit_logs` — see `docs/DATABASE_SCHEMA.md`).

## 2. Incident reports and sensitive content

If you submit an incident report, your identity and any evidence you upload are visible only to
moderators and administrators unless you explicitly consent otherwise. Anonymous reporting is
available (`is_anonymous`). A report's public appearance requires an explicit moderator decision
under an allow-listed status set — it is never automatic — and `IncidentReportPublicOut`
structurally omits reporter-identifying fields from any public response, by schema design, not by a
filter that could be bypassed.

**What this platform will never collect, by design:** there is no field anywhere in the schema for
an alleged perpetrator's religion, caste, or ethnicity. This is a permanent architectural decision,
not a current policy that could later change without a schema migration — see
`docs/DATABASE_SCHEMA.md`'s note on `incident_reports`.

## 3. Consent

We keep an append-only record of what you have consented to and when (`user_consents`), including
consent for analytics and for your submitted content to be used in model training. Withdrawing
consent is recorded as a new entry rather than erasing history, so we can always show you — or an
auditor — exactly what was agreed to and when it changed.

## 4. Model training

We do not train any model on your private conversations, passwords, contact details, or unresolved
sensitive evidence. Only content you have separately consented to for model training, that has
passed moderation, and that has had personal information removed or masked, is eligible to enter a
training dataset. **Current state of this codebase:** the one ML model actually implemented
(duplicate-report detection — see `docs/ML_TRAINING_GUIDE.md`) is trained on a hand-authored
synthetic evaluation set plus the raw text of real incident-report descriptions used only for
vectorizer vocabulary coverage, not as labelled training examples — no consent-gated personal-data
training pipeline exists yet because no model in this codebase currently requires one. This section
describes the policy that would govern such a pipeline once one is built, so the policy doesn't need
rewriting later. You can withdraw this consent at any time from your account settings
(`POST /users/me/consents`).

## 5. Account deletion

You can request account deletion from your account settings
(`POST /users/me/deletion-request`). We review each request rather than deleting immediately — an
administrator processes it via `PATCH /admin/deletion-requests/{id}` — because some records (audit
logs, and content referenced in an active legal or property dispute) may need to be retained in
anonymised form for integrity and legal reasons. **Honest current limitation:** approving a deletion
request today marks it processed; it does not yet trigger an automated purge or anonymization job
(see `docs/SECURITY.md`'s production-readiness table) — an administrator must still carry out the
actual data handling manually in this codebase's current state. We will tell you what was deleted
and what was retained, and why.

## 6. Data sharing

We do not sell personal data. We share data with law enforcement or courts only when legally
compelled to do so. Our optional AI features may send your message text to a third-party AI
provider (Google Gemini or an OpenAI-compatible provider) if one is configured for your deployment
— see `docs/AI_RAG_GUIDE.md` for exactly how that's configured and what it means for data leaving
this platform; this only happens if AI features are enabled for your request, and the platform
functions fully (with lexical, not semantic, search) with zero AI credentials configured at all.

## 7. Security

See `docs/SECURITY.md` for the complete, current security posture, including what is production-ready
and what is not. In summary: passwords are hashed with bcrypt, and access to privileged actions is
controlled by server-verified roles re-checked on every request, never by client-supplied data alone.

## 8. Your rights and how to exercise them

For privacy questions or to exercise your rights over your data, use the account-deletion request
tool in your dashboard settings, or contact the platform administrator listed in your deployment's
configuration. **A self-service data-export tool is planned but not yet built in this codebase** —
until it exists, request a copy of your data from the administrator directly. (An earlier draft of
this policy, and of the `/privacy` page, referred to a data-export tool that did not actually exist
in the product — that has been corrected here and in the frontend in the same change, rather than
left as a standing overstatement.)

## 9. Changes

We will note the version and date of this policy at the top of this document and the `/privacy` page
whenever it changes, and significant changes will be announced on the platform.
