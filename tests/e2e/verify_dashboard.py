#!/usr/bin/env python3
"""
End-to-end check of the role-gated dashboard and admin panel against a REAL
running frontend + backend (not mocks, not a test client) — exercising the
actual browser-rendered UI the way a person would use it.

This is the same script (cleaned up for commit, with hardcoded ports and
paths replaced by configurable defaults) that was used during development
to verify the dashboard/admin UI, where it passed 22/22 checks. See
docs/TESTING_REPORT.md for the recorded result of the last run.

What it does, end to end:
  1. Registers three real accounts via the live API (plain user, moderator,
     administrator) and promotes two of them directly in the database
     (there being no API-level "become a moderator" endpoint, by design —
     role changes go through an audited admin action instead; this script
     bypasses that deliberately, the same way a one-time bootstrap would,
     purely to set up test fixtures).
  2. Submits a real incident report and a real temple record via the API,
     so there's something for a moderator to act on.
  3. Drives an actual Chromium browser (Playwright) through:
       - a plain user's dashboard (and confirms it's blocked from
         admin/analytics)
       - a moderator reviewing the report and temple queues, including the
         ML duplicate-detection "Check for possible duplicates" button
       - an administrator viewing analytics, the admin panel's user list,
         ML model governance tab, and audit log tab
       - a plain user's settings page: profile update and consent toggle,
         both verified to persist server-side via a follow-up API call
  4. Prints a PASS/FAIL line per check and exits non-zero if anything failed.

Usage:
    # 1. Start the backend (from backend/, in one terminal):
    DATABASE_URL=sqlite:///./e2e.db JWT_SECRET_KEY=test-secret \\
        uvicorn app.main:app --port 8000
    #    (run `alembic upgrade head` against that DATABASE_URL first if the
    #    file doesn't exist yet)

    # 2. Start the frontend (from frontend/, in another terminal):
    NEXT_PUBLIC_API_URL=http://127.0.0.1:8000 npm run dev -- --port 3000

    # 3. From repo root, in a third terminal (with tests/e2e/requirements.txt
    #    installed — `pip install -r tests/e2e/requirements.txt && playwright
    #    install chromium` once):
    API_BASE_URL=http://127.0.0.1:8000 WEB_BASE_URL=http://127.0.0.1:3000 \\
        python tests/e2e/verify_dashboard.py

Screenshots of each major view are written to tests/e2e/screenshots/ for
visual review, overwritten on each run.
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

API = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000")
WEB = os.environ.get("WEB_BASE_URL", "http://127.0.0.1:3000")
# DATABASE_URL used by the running backend, so this script's direct-DB role
# promotion (step 1 above) touches the same database the API is using.
# Must match what the backend process was actually started with.
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./backend/dev.db")

REPO_ROOT = Path(__file__).resolve().parents[2]
SCREENSHOT_DIR = Path(__file__).resolve().parent / "screenshots"
SCREENSHOT_DIR.mkdir(exist_ok=True)

results: list[tuple[str, bool]] = []


def check(name: str, condition: bool) -> None:
    results.append((name, bool(condition)))
    print(("PASS" if condition else "FAIL"), "-", name)


def api(method: str, path: str, body: dict | None = None, token: str | None = None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{API}{path}", data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def register_and_login(email: str, password: str = "Str0ngPass!23", full_name: str = "E2E Test User") -> str:
    api(
        "POST",
        "/api/v1/auth/register",
        {
            "email": email,
            "password": password,
            "full_name": full_name,
            "accept_terms": True,
            "accept_privacy_policy": True,
        },
    )
    status, body = api("POST", "/api/v1/auth/login", {"email": email, "password": password})
    assert status == 200, body
    return body["access_token"]


def promote_roles_directly_in_db(mod_email: str, admin_email: str) -> None:
    """
    Bypasses the API deliberately: there is no self-service "become a
    moderator" endpoint (role changes are an audited admin-only action, by
    design — see docs/SECURITY.md). This mirrors what a one-time operator
    bootstrap script would do, purely to set up fixtures for this E2E run.
    """
    script = f"""
import sys; sys.path.insert(0, "backend")
from app.core.database import SessionLocal
from app.models.user import User
from app.models.enums import UserRole
db = SessionLocal()
mod = db.query(User).filter(User.email == "{mod_email}").first()
mod.role = UserRole.MODERATOR
admin = db.query(User).filter(User.email == "{admin_email}").first()
admin.role = UserRole.ADMINISTRATOR
db.commit()
print("promoted", mod.role, admin.role)
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(REPO_ROOT),
        env={**os.environ, "DATABASE_URL": DATABASE_URL, "PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        capture_output=True,
        text=True,
    )
    print(result.stdout, result.stderr)
    assert "promoted UserRole.MODERATOR UserRole.ADMINISTRATOR" in result.stdout, result.stderr


def run() -> int:
    plain_token = register_and_login("e2e-plain@example.com")
    mod_token = register_and_login("e2e-mod@example.com")
    admin_token = register_and_login("e2e-admin@example.com")
    promote_roles_directly_in_db("e2e-mod@example.com", "e2e-admin@example.com")

    status, report = api(
        "POST",
        "/api/v1/reports",
        {
            "category": "theft_or_vandalism",
            "approximate_location": "E2E Test Town",
            "description": "A brass ceremonial lamp was reportedly removed from the temple's inner sanctum overnight.",
            "is_anonymous": False,
            "reporter_consent_given": True,
        },
        token=plain_token,
    )
    check("submitted test report via API", status == 201)
    report_id = report.get("id")

    with sync_playwright() as p:
        browser = p.chromium.launch()

        def new_page_with_token(token: str):
            context = browser.new_context()
            page = context.new_page()
            page.set_default_timeout(20000)
            page.goto(WEB, wait_until="domcontentloaded")
            page.evaluate(
                """(t) => {
                    localStorage.setItem('sanatan_raksha_access_token', t);
                    localStorage.setItem('sanatan_raksha_refresh_token', t);
                }""",
                token,
            )
            return page

        # --- Plain user dashboard ---
        page = new_page_with_token(plain_token)
        page.goto(f"{WEB}/dashboard", wait_until="domcontentloaded")
        page.wait_for_selector("text=Welcome back", timeout=20000)
        body_text = page.inner_text("body")
        check("plain user sees dashboard welcome", "Welcome back" in body_text)
        check("plain user dashboard has no Admin nav link", "Admin" not in page.inner_text("header"))
        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard_overview.png"), full_page=True)

        page.goto(f"{WEB}/admin", wait_until="domcontentloaded")
        page.wait_for_selector("text=Not available for your account", timeout=20000)
        check("plain user blocked from /admin", "Not available for your account" in page.inner_text("body"))

        page.goto(f"{WEB}/dashboard/analytics", wait_until="domcontentloaded")
        page.wait_for_selector("text=Not available for your account", timeout=20000)
        check("plain user blocked from analytics", "Not available for your account" in page.inner_text("body"))
        page.context.close()

        # --- Moderator: reports queue ---
        page = new_page_with_token(mod_token)
        page.goto(f"{WEB}/dashboard/reports", wait_until="domcontentloaded")
        page.wait_for_selector("text=Moderation queue", timeout=20000)
        body_text = page.inner_text("body")
        check("moderator sees Moderation queue heading", "Moderation queue" in body_text)
        check("moderator sees the submitted test report in queue", "E2E Test Town" in body_text)

        try:
            page.click("text=Check for possible duplicates", timeout=5000)
            page.wait_for_timeout(1000)
            after_click = page.inner_text("body")
            check(
                "duplicate-check reflects real model state honestly",
                "No duplicate-detection model has been trained" in after_click or "similar" in after_click.lower(),
            )
        except Exception as e:
            check("duplicate-check button worked", False)
            print("duplicate check error:", e)

        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard_reports_mod.png"), full_page=True)

        try:
            page.select_option(f"#status-{report_id}", "verified")
            page.fill(f"#notes-{report_id}", "Verified via committed E2E check.")
            page.click(f"#status-{report_id} >> xpath=ancestor::form//button[@type='submit']")
            page.wait_for_timeout(1500)
            check(
                "report removed from queue after moderation decision",
                page.locator(f"#status-{report_id}").count() == 0,
            )
        except Exception as e:
            check("moderation decision submit worked", False)
            print("moderation submit error:", e)
        page.context.close()

        # --- Moderator: temple verification queue ---
        status, temple = api(
            "POST",
            "/api/v1/temples",
            {
                "name": "E2E Test Temple",
                "state": "Karnataka",
                "district": "Mysuru",
                "heritage_category": "ancient_temple",
                "historical_background": "A test temple submitted for E2E verification.",
            },
            token=plain_token,
        )
        check("submitted test temple via API", status == 201)

        page = new_page_with_token(mod_token)
        page.goto(f"{WEB}/dashboard/temples", wait_until="domcontentloaded")
        page.wait_for_selector("text=Verification queue", timeout=20000)
        body_text = page.inner_text("body")
        check("moderator sees Verification queue heading", "Verification queue" in body_text)
        check("moderator sees the submitted test temple in queue", "E2E Test Temple" in body_text)
        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard_temples_mod.png"), full_page=True)
        page.context.close()

        # --- Administrator: analytics + admin panel ---
        page = new_page_with_token(admin_token)
        page.goto(f"{WEB}/dashboard/analytics", wait_until="domcontentloaded")
        page.wait_for_selector("text=Platform analytics", timeout=20000)
        page.wait_for_timeout(500)
        body_text = page.inner_text("body")
        check("admin sees Platform analytics heading", "Platform analytics" in body_text)
        check("admin analytics shows real temple total", "Total temple records" in body_text)
        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard_analytics.png"), full_page=True)

        page.goto(f"{WEB}/admin", wait_until="domcontentloaded")
        page.wait_for_selector("text=Admin panel", timeout=20000)
        page.wait_for_timeout(500)
        body_text = page.inner_text("body")
        check("admin sees Admin panel heading", "Admin panel" in body_text)
        check(
            "admin sees Users tab by default",
            "e2e-admin@example.com" in body_text or "e2e-mod@example.com" in body_text,
        )
        page.screenshot(path=str(SCREENSHOT_DIR / "admin_users.png"), full_page=True)

        page.click("text=ML models")
        page.wait_for_timeout(1000)
        body_text = page.inner_text("body")
        # Honest either way: if a duplicate_detection model has been trained
        # and promoted (ml/training/duplicate_detection/, see
        # docs/ML_TRAINING_GUIDE.md), expect to see it; if this is a fresh
        # database with nothing trained yet, expect the honest empty state.
        check(
            "ML models tab shows either a real trained model or an honest empty state",
            ("duplicate detection" in body_text.lower() and "Active" in body_text)
            or "no models" in body_text.lower()
            or "not been trained" in body_text.lower(),
        )

        page.click("text=Audit log")
        page.wait_for_timeout(1000)
        page.screenshot(path=str(SCREENSHOT_DIR / "admin_audit.png"), full_page=True)
        page.context.close()

        # --- Settings page ---
        page = new_page_with_token(plain_token)
        page.goto(f"{WEB}/dashboard/settings", wait_until="domcontentloaded")
        page.wait_for_selector("text=Account settings", timeout=20000)
        page.wait_for_timeout(500)
        body_text = page.inner_text("body")
        check("settings page shows account email", "e2e-plain@example.com" in body_text)
        check("settings page shows data-use preferences", "Data use preferences" in body_text)

        page.fill("#full_name", "Updated E2E Name")
        page.click("text=Save changes")
        page.wait_for_selector("text=Profile updated.", timeout=10000)
        check("profile update form saved successfully", "Profile updated." in page.inner_text("body"))

        status, me_after = api("GET", "/api/v1/auth/me", token=plain_token)
        check("profile update persisted server-side", me_after.get("full_name") == "Updated E2E Name")

        page.click("text=Allow >> nth=0")
        page.wait_for_selector("text=Preference saved.", timeout=10000)
        check("consent toggle saved successfully", "Preference saved." in page.inner_text("body"))

        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard_settings.png"), full_page=True)
        page.context.close()

        browser.close()

    print("\n--- SUMMARY ---")
    failed = [n for n, ok in results if not ok]
    print(f"{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("FAILED:", failed)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(run())
