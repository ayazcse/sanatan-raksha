# `data-ingestion/`

**Honest status: this directory is guidance and scaffolding, not a working pipeline.** The only
data-loading mechanism that actually exists and runs in this codebase today is
[`scripts/seed_data.py`](../scripts/seed_data.py) — a one-time, hand-curated script that inserts 5
real temples, 5 real legal resources, 3 real organisations (all individually source-cited; see
[`docs/DATA_SOURCES.md`](../docs/DATA_SOURCES.md)), and 2 clearly labelled synthetic demo incident
reports. There is no scraper, no scheduled refresh job, and no bulk importer in this repository. This
is stated plainly in [`docs/KNOWN_LIMITATIONS.md`](../docs/KNOWN_LIMITATIONS.md) — this README exists
so that gap also has a concrete, actionable description of how to close it, rather than just a
one-line "not built."

## Why a real scraping pipeline wasn't built in this codebase

Building a production bulk-ingestion pipeline against government and heritage-body sources (ASI,
Incredible India, India Code, state tourism departments) requires decisions this project doesn't have
grounds to make responsibly in the abstract: each source's actual terms of use and rate limits (which
vary per site and change over time), a schema-mapping decision per source (their field names and
structures differ), and a verification workflow for how machine-pulled records enter
`verification_status` (they should almost certainly land as `pending_review`, never auto-`verified`,
to preserve the moderation guarantee described in `docs/SECURITY.md`). Writing a scraper against a
guess at these decisions, un-run and untested against the real sites, would be exactly the kind of
unverified code this project's build process has deliberately avoided throughout (see
`docs/TESTING_REPORT.md`'s standard: nothing is documented as working unless it was actually run).

## How to build real ingestion, source by source

For each source, the shape is the same — only the specifics differ:

1. **Check the source's terms of use and robots.txt** before writing anything that fetches it at
   scale. Government open-data portals often have an official API or bulk-download dataset (check
   first) rather than needing to be scraped page-by-page at all.
2. **Write a fetcher** that pulls raw records (via an official API/dataset where one exists; via
   `requests` + `BeautifulSoup`/similar only where it doesn't, and only within that source's stated
   terms) into an intermediate format (e.g., JSON Lines) — kept separate from the database-writing
   step, so a fetch can be re-run, inspected, and diffed without re-touching the database.
3. **Write a mapper** from that source's raw fields to this project's Pydantic create-schemas
   (`TempleCreate`, `LegalResourceCreate`, `OrganisationCreate` — see
   `docs/API_DOCUMENTATION.md`/`backend/app/schemas/`), including a `record_sources` entry pointing
   back at the specific page the record came from (the same citation pattern
   `scripts/seed_data.py` already uses for the 5 real seeded temples — follow that pattern exactly).
4. **Insert as `pending_review` or `unverified`, never `verified`.** A scraped record is unverified by
   definition until a human moderator checks it — the exact same rule a user-submitted record follows.
   Never bypass `docs/SECURITY.md`'s moderation-gated-publication guarantee for the sake of
   bulk-loading faster.
5. **Make it idempotent**, the same way `scripts/seed_data.py` is (checked by a stable natural key —
   slug, title, or source URL — before inserting, so re-running a refresh doesn't duplicate rows).
6. **Log what happened**: how many fetched, how many new, how many skipped as already-present, any
   fetch errors — printed or written to a log file, not silently swallowed.
7. **Test it against a recorded fixture, not the live site, in CI.** Save a real sample response from
   the source once (e.g. `tests/fixtures/asi_sample_response.html`) and write the mapper's tests
   against that fixture, so the test suite doesn't depend on a live, rate-limited third-party site
   staying reachable and unchanged forever.
8. **Document the new source** in `docs/DATA_SOURCES.md` in the same format as the existing 13
   seeded records, the moment it's added — not after.

## Scheduling a refresh

Once a fetcher exists per source, running it on a schedule is where `apscheduler` (already a pinned
dependency in `backend/requirements.txt`, currently unused — see `docs/KNOWN_LIMITATIONS.md`) would
actually get used: a scheduled job that runs the fetchers, inserts new `pending_review` records, and
leaves everything else to the existing moderation queue. This repository does not include that
scheduler wiring yet, by the same "don't ship untested automation" principle as above.

## What would NOT belong here

Nothing in a real ingestion pipeline should ever auto-populate `incident_reports` from a scrape.
Incident reports are first-person accounts, not public records to be bulk-imported — see the
safety-by-design rationale in `docs/DATABASE_SCHEMA.md` and `docs/SECURITY.md`. This directory is
scoped to temples, legal resources, and organisations only.
