# SANATAN RAKSHA — Founder Pitch Brief

## One-line description
Sanatan Raksha is an evidence-first heritage and public-records platform that helps communities and institutions document cultural heritage, discover cited public records, and coordinate responsible preservation work.

## The problem
Heritage information is fragmented across institutional websites, local records, archives, community knowledge and legal/public documents. It can be difficult to find reliable sources, distinguish verified facts from unreviewed submissions, and keep a traceable record of corrections and review decisions.

## The product
A web platform with:
- A source-cited temple and heritage directory with explicit verification status.
- A public legal-awareness library that links to original sources and is not legal advice.
- A moderated incident-report workflow; private submissions are not public by default.
- A property/public-record index where only verified official records are publicly listed.
- A heritage archive catalogue for existing public-source links, attribution and licence metadata.
- A community organisation directory.
- A citation-oriented AI assistant that is only enabled when a provider is configured; no provider is currently configured in the initial deployment.

## Differentiation
- Verification status is visible; unreviewed submissions are not presented as fact.
- Public views are structurally separated from private contributor/moderator data.
- Privileged actions are role-gated and audited.
- No identity-group profiling fields or filters are part of the incident workflow.
- The current heritage archive is metadata/link-only; the product does not claim OCR, file hosting or authenticity certification.

## Initial users and pilot hypothesis
Potential early users to validate with: heritage researchers, temple and archive administrators, universities, local preservation groups, and legal-awareness organisations. These are target segments, not confirmed customers or partners.

## Business model hypotheses to validate
1. Institution subscriptions for verified record management, team workflows and private workspaces.
2. Paid digitisation/cataloguing and source-metadata services, subject to rights and permissions.
3. Research and institutional APIs or analytics for aggregate, non-identifying information.
4. Grants and CSR support for public-interest heritage preservation.
No revenue or willingness-to-pay has been validated yet.

## Go-to-market experiment (first 90 days)
- Recruit 2–3 pilot institutions; do not imply any are signed.
- Conduct 15–20 structured interviews with researchers, archivists and institution administrators.
- Onboard one narrowly scoped collection using only public-domain, open-licensed or explicitly permissioned material.
- Measure record completeness, source traceability, moderator review time, repeat usage and institutional willingness to pay.
- Publish a transparent correction and takedown process before scaling.

## Current product status (as of 7 Dec 2026)
- Public frontend deployed: https://sanatan-raksha-ayaz-alam1.vercel.app
- FastAPI backend deployed on Render: https://sanatan-raksha-backend-ax22.onrender.com
- PostgreSQL 16 provisioned on Render Free tier for demo only. Render Free Postgres expires 30 days after creation and has no backups; upgrade or migrate before any real pilot or production data.
- Existing modules include temple directory, legal awareness, community directory, moderated incident reports, analytics and role-based administration.
- Modules D and H MVP implementation was merged in PR #3. The frontend build is production-ready; the backend rollout and live endpoint verification are still in progress as of this brief.
- AI provider is not configured in production; do not pitch AI chat as live.
- No verified user count, institutional partners, revenue, field impact or product-market fit is established in this brief.

## The ask for a first pitch
Seek pilot partners, domain experts and an accelerator/mentor who can help validate institutional workflows and the right legal, archival and governance boundaries. Avoid presenting a fundraising amount until the founder has a budget, runway and ownership plan.

## Demo flow (3 minutes)
1. Open the live site and show the public directory.
2. Show how a record displays its source and verification status.
3. Show legal awareness as links to primary sources, not legal advice.
4. Explain the moderator review gate for reports and records.
5. Show the new property-record and heritage archive MVP only after PR #3 is merged and deployed.
6. End with the pilot ask and the next 90-day validation plan.

## Claims to avoid
- Do not claim government approval, official affiliation, legal authority, land-title verification, OCR, AI accuracy, signed partnerships, users, revenue, or proven impact unless independently evidenced.
- Do not use synthetic demo records as real-world traction.
- Do not claim historical authenticity solely because an archive entry has been reviewed by the platform.
