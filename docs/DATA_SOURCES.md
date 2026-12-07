# Data Sources

This document exists for one reason: so nobody downstream — a user, a journalist, a court, or a
future contributor — can mistake seeded demonstration data for verified fact, or wonder where a
seeded fact came from. It is the canonical answer to "where did this number/record come from?" for
everything inserted by `scripts/seed_data.py`, the only data-loading script in this repository (see
`docs/KNOWN_LIMITATIONS.md` — there is no scraper or bulk importer yet, only this one hand-curated
seed script).

Everything in this file was verified by reading `scripts/seed_data.py` directly (not from memory)
on the date this document was written. If the script changes, this document must be updated in the
same commit — a stale `DATA_SOURCES.md` is exactly the kind of overstatement this project set out
to avoid.

## 1. Real temple records (5)

Each entry below was inserted with `verification_status = VERIFIED` because the underlying facts
(dynasty, approximate construction date, UNESCO listing status) are widely attested, publicly
documented, and cited to an official or near-official source at seed time — not because a human
moderator reviewed it through the normal submission workflow. A real deployment should still have a
researcher independently re-verify and expand each entry (see the comment at the top of
`scripts/seed_data.py`'s `REAL_TEMPLES` list).

| Temple | State / District | Period | Official website (`official_website`) | Cited sources (`record_sources`) |
|---|---|---|---|---|
| Brihadeeswarar Temple | Tamil Nadu / Thanjavur | Chola dynasty, completed c. 1010 CE | https://www.tnarch.gov.in/ | UNESCO World Heritage Centre — "Great Living Chola Temples" (https://whc.unesco.org/en/list/250/); Archaeological Survey of India (https://asi.nic.in/) |
| Meenakshi Amman Temple | Tamil Nadu / Madurai | Present structure largely Nayak dynasty, 16th–17th c. CE | https://tourism.tn.gov.in/ | Tamil Nadu Tourism — Official Portal (https://tourism.tn.gov.in/); Incredible India — Ministry of Tourism, Government of India (https://www.incredibleindia.gov.in/) |
| Konark Sun Temple | Odisha / Puri | c. 1250 CE, Eastern Ganga dynasty | https://odishatourism.gov.in/ | UNESCO World Heritage Centre — "Sun Temple at Konârak" (https://whc.unesco.org/en/list/246/); Archaeological Survey of India — Konark Circle (https://asi.nic.in/) |
| Kashi Vishwanath Temple | Uttar Pradesh / Varanasi | Present structure built 1780 CE; ancient site | https://shrikashivishwanath.org/ | Shri Kashi Vishwanath Temple Trust — Official Website (https://shrikashivishwanath.org/); Incredible India (https://www.incredibleindia.gov.in/) |
| Somnath Temple | Gujarat / Gir Somnath | Present structure reconstructed 1951, ancient site | https://somnath.org/ | Shree Somnath Trust — Official Website (https://somnath.org/); Incredible India (https://www.incredibleindia.gov.in/) |

Each temple's `historical_background` and `architecture_details` fields (full text in
`scripts/seed_data.py::REAL_TEMPLES`) are deliberately brief, widely-attested claims — dynasty,
approximate date, a well-known architectural feature, UNESCO status — rather than granular claims
that would need per-sentence citation beyond what an MVP seed script can responsibly provide. Each
temple's `record_sources` rows are what a user actually sees as "sources" on its detail page; they
are not decorative.

## 2. Real legal resources (5)

All five cite `indiacode.nic.in`, the Government of India's official legislative repository, as
`original_url`. `source_organisation` and `publication_date` were verified against the same source.

| Title | Category | `original_url` | `publication_date` |
|---|---|---|---|
| Article 25 — Freedom of conscience and free profession, practice and propagation of religion | `constitutional_provision` | https://www.indiacode.nic.in/handle/123456789/1362 | 1950-01-26 |
| Article 26 — Freedom to manage religious affairs | `constitutional_provision` | https://www.indiacode.nic.in/handle/123456789/1362 | 1950-01-26 |
| The Places of Worship (Special Provisions) Act, 1991 | `central_law` | https://www.indiacode.nic.in/handle/123456789/1992 | 1991-09-18 |
| The Ancient Monuments and Archaeological Sites and Remains Act, 1958 | `central_law` | https://www.indiacode.nic.in/handle/123456789/1543 | 1958-08-28 |
| The Ancient Monuments and Archaeological Sites and Remains (Amendment and Validation) Act, 2010 | `central_law` | https://www.indiacode.nic.in/handle/123456789/2012 | 2010-03-29 |

Each `short_explanation` (full text in `scripts/seed_data.py::REAL_LEGAL_RESOURCES`) is a brief,
plain-language paraphrase of the operative provision — not a substitute for reading the primary
text at `original_url`, which every detail page links to directly. This platform is not a law firm
and the Legal Awareness Centre does not constitute legal advice (see
[`docs/TERMS_OF_SERVICE.md`](TERMS_OF_SERVICE.md)).

## 3. Real organisations (3)

All three are real, publicly verifiable institutions. `website` and `source_url` point to the same
official domain in each case; no contact details (phone/email) are seeded for these records, so
there is nothing gated behind the consent-based `/community/organisations/{id}/contact` endpoint
for them.

| Organisation | Category | Website |
|---|---|---|
| Archaeological Survey of India (ASI) | `research_institution` | https://asi.nic.in/ |
| Indian National Trust for Art and Cultural Heritage (INTACH) | `heritage_conservation` | https://www.intach.org/ |
| National Legal Services Authority (NALSA) | `legal_aid` | https://nalsa.gov.in/ |

## 4. Synthetic demonstration data — NOT real, and labelled so it can never be mistaken for real

`scripts/seed_data.py::SYNTHETIC_DEMO_REPORTS` inserts exactly **2** incident reports whose sole
purpose is to give a freshly deployed instance something to moderate, so the submission →
moderation-queue → decision workflow can be exercised without waiting for a real report to arrive.
**Neither describes a real event, a real place, or a real person.** Both are fictional placeholders
about a generic "Example Town" / "Example Village".

They are labelled redundantly, at two independent levels, specifically so no downstream renderer,
export, or careless copy-paste can strip the label without it being obvious something was removed:

1. **In `approximate_location`**: every synthetic report's location string is literally prefixed
   with `[SYNTHETIC DEMO DATA]` (e.g. `"[SYNTHETIC DEMO DATA] Example Town, Example District"`) —
   so the label appears even in a bare listing view that only shows location, not the full
   description.
2. **In `description`**: every synthetic report's description text starts with
   `[SYNTHETIC DEMO DATA — NOT A REAL INCIDENT]` followed by a sentence explicitly stating what
   workflow state it exists to demonstrate.

| # | Category | `status` | What it demonstrates |
|---|---|---|---|
| 1 | `public_facility_issue` | `submitted` | A freshly submitted report, not yet actioned — e.g. a drinking-water facility near a temple entrance reported as non-functional |
| 2 | `damage_to_heritage_structure` | `needs_more_evidence` | A report a moderator has already pushed back on for lacking supporting evidence — e.g. weathering damage to an outer wall reported without photographs |

No synthetic report is ever created with `is_public = true`, `status = verified`, or any status
that would let it surface on the public `GET /reports` listing as if it were a resolved real
incident — both start in a pre-publication, moderation-pending state. `scripts/seed_data.py` is
also safe to re-run: it checks for existing rows before inserting, so repeated runs during
development never multiply these two records or any other seeded row.

**Operational rule for anyone deploying this platform:** before going live with real users, either
delete these two synthetic rows from the production database, or leave them only on a non-public
staging/demo instance. They exist to demonstrate the workflow during development and evaluation,
not to populate a production incident feed.

## 5. What is explicitly *not* sourced from here

- **ML training/evaluation data** (the synthetic duplicate-report paraphrase pairs used to evaluate
  the duplicate-detection model) is a separate, smaller, and differently-purposed synthetic set —
  documented in [`docs/ML_TRAINING_GUIDE.md`](ML_TRAINING_GUIDE.md), not this file. It is tagged
  `[SYNTHETIC EVAL]` in `ml/training/duplicate_detection/eval_pairs.py`, a distinct marker from the
  `[SYNTHETIC DEMO DATA]` marker used here, because the two serve different purposes (model
  evaluation vs. UI/workflow demonstration) and should never be conflated.
- **Any content a real user submits** through `POST /temples`, `POST /reports`, or
  `POST /community/organisations` after deployment is user-generated content, not seed data. It
  starts `unverified`/`unreviewed` and only becomes visible or `verified` through the moderation
  workflows documented in [`docs/API_DOCUMENTATION.md`](API_DOCUMENTATION.md) — this file has
  nothing to say about its provenance, which is whatever the submitting user attests.

## 6. Re-verifying this data

Source URLs and facts above were last checked against `scripts/seed_data.py` on the date this
document was written. Government and institutional URLs occasionally change; if a link above 404s,
that is a sign the source should be re-verified and `scripts/seed_data.py` (and this document)
updated together — not a sign that the underlying historical fact is wrong. `last_verified_date` on
each `legal_resources` row is set to the date `scripts/seed_data.py` was run, so the database itself
records when each legal citation was last confirmed reachable.
