"""
Shared slowapi Limiter instance for endpoint-level rate limiting.

Kept in its own module (rather than instantiated in main.py) so router
modules like api/v1/auth.py can import and apply `@limiter.limit(...)`
without a circular import on `app.main`.

Honest scope note (see docs/SECURITY.md): this is an in-process limiter
keyed by client IP (`get_remote_address`). It resets on every process
restart and does not share state across multiple backend instances — it
stops the simplest single-instance brute-force/credential-stuffing attempts
against auth endpoints, which is strictly better than the previous state of
no limiting at all, but a multi-instance production deployment should back
this with a shared store (slowapi supports a Redis storage backend via
`storage_uri`) rather than treating this as a complete solution.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
