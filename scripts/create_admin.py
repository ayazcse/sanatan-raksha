#!/usr/bin/env python3
"""
One-time bootstrap: create the first ADMINISTRATOR account from environment
variables. Never hardcodes a password.

Usage (from the backend/ directory, with the venv active and DATABASE_URL set):

    INITIAL_ADMIN_EMAIL=admin@example.com \\
    INITIAL_ADMIN_PASSWORD='a-long-random-password' \\
    python ../scripts/create_admin.py

Safe to run more than once: if an account with that email already exists,
it is promoted to ADMINISTRATOR instead of creating a duplicate, and the
password is left untouched.
"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal  # noqa: E402
from app.models.enums import UserRole  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.auth_service import register_user  # noqa: E402


def main() -> int:
    email = os.environ.get("INITIAL_ADMIN_EMAIL")
    password = os.environ.get("INITIAL_ADMIN_PASSWORD")

    if not email or not password:
        print(
            "ERROR: Set INITIAL_ADMIN_EMAIL and INITIAL_ADMIN_PASSWORD environment "
            "variables before running this script. Nothing was created.",
            file=sys.stderr,
        )
        return 1

    if len(password) < 10:
        print("ERROR: INITIAL_ADMIN_PASSWORD must be at least 10 characters.", file=sys.stderr)
        return 1

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == email.lower()).first()
        if existing:
            existing.role = UserRole.ADMINISTRATOR
            existing.is_active = True
            existing.is_email_verified = True
            db.commit()
            print(f"Existing user {email} promoted to ADMINISTRATOR.")
            return 0

        user = register_user(
            db,
            email=email,
            password=password,
            full_name="Platform Administrator",
            phone_number=None,
            role=UserRole.ADMINISTRATOR,
        )
        user.is_email_verified = True  # bootstrap admin skips the email-verification flow
        db.commit()
        print(f"Administrator account created: {user.email}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
