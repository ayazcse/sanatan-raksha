"""
Verifies the per-IP rate limiter actually trips on the auth endpoints it's
applied to (app/api/v1/auth.py, app/core/rate_limit.py). Disabled globally
for the rest of the suite in conftest.py (see the comment there for why);
re-enabled only within this module's tests.
"""
import pytest

from app.core.rate_limit import limiter


@pytest.fixture(autouse=True)
def _enable_limiter():
    limiter.enabled = True
    # slowapi's default in-memory storage has no public "reset everything"
    # call; resetting the one window-storage object it uses is enough to
    # make each test start from a clean count regardless of execution order.
    limiter._storage.reset()
    yield
    limiter.enabled = False


def test_login_is_rate_limited_after_repeated_attempts(client):
    # The limit is "10/minute" (app/api/v1/auth.py). Issue more than that
    # many requests from the same client in quick succession and expect the
    # limiter — not the application logic — to be what stops them.
    payload = {"email": "nobody@example.com", "password": "wrong-password"}
    statuses = [client.post("/api/v1/auth/login", json=payload).status_code for _ in range(10)]
    # None of the first 10 should be blocked by the limiter itself (they're
    # all legitimate 401s for a bad password, which is not what's under test).
    assert all(s == 401 for s in statuses), statuses

    blocked = client.post("/api/v1/auth/login", json=payload)
    assert blocked.status_code == 429
    assert "detail" in blocked.json() or "error" in blocked.text.lower()


def test_register_is_rate_limited_after_repeated_attempts(client):
    # The limit is "5/minute". Vary the email so each call reaches the
    # handler rather than short-circuiting on a duplicate-email 409 — the
    # limiter should trip regardless of what the handler itself would do.
    def _payload(email: str) -> dict:
        return {
            "email": email,
            "password": "Str0ngPassword!23",
            "full_name": "Rate Limit Test",
            "accept_terms": True,
            "accept_privacy_policy": True,
        }

    for i in range(5):
        resp = client.post("/api/v1/auth/register", json=_payload(f"rl-test-{i}@example.com"))
        assert resp.status_code == 201, resp.text

    blocked = client.post("/api/v1/auth/register", json=_payload("rl-test-overflow@example.com"))
    assert blocked.status_code == 429


def test_unrelated_endpoint_is_not_rate_limited(client):
    # Sanity check: the limiter is applied selectively (auth.py only), not
    # globally — GET /api/v1/public/stats has no limit decorator.
    statuses = [client.get("/api/v1/public/stats").status_code for _ in range(15)]
    assert all(s == 200 for s in statuses), statuses
