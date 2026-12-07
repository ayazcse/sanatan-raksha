"""
Timezone-safety helpers.

SQLite does not actually store timezone information even on columns declared
`DateTime(timezone=True)` — values round-trip as naive datetimes. PostgreSQL
preserves it correctly. To keep the same comparison code correct on both
backends (SQLite for local dev/CI, PostgreSQL in staging/production), every
datetime read back from the database that will be compared against
`datetime.now(timezone.utc)` must first be passed through `as_aware_utc`.

Convention: every datetime this app writes to the database is UTC. A naive
datetime read back is therefore assumed to already be UTC, not local time.
"""
from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_aware_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
