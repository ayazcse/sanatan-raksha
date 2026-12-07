"""
Authentication business logic, kept separate from the HTTP layer (api/v1/auth.py)
so it can be unit-tested without spinning up FastAPI, and reused by
scripts/create_admin.py for the one-time bootstrap admin.
"""
import secrets
import uuid
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
    TokenError,
)
from app.core.timeutils import as_aware_utc, utcnow
from app.models.enums import UserRole
from app.models.user import User

PASSWORD_RESET_TOKEN_TTL_MINUTES = 30
EMAIL_VERIFICATION_TOKEN_TTL_HOURS = 48


class AuthError(Exception):
    """Raised for any auth failure the API layer should turn into a 4xx response."""


def register_user(
    db: Session,
    email: str,
    password: str,
    full_name: str,
    phone_number: str | None,
    role: UserRole = UserRole.REGISTERED_USER,
) -> User:
    existing = db.query(User).filter(User.email == email.lower()).first()
    if existing:
        raise AuthError("An account with this email already exists.")

    user = User(
        email=email.lower(),
        hashed_password=hash_password(password),
        full_name=full_name,
        phone_number=phone_number,
        role=role,  # server-controlled default; never set from unauthenticated client input beyond this default
        email_verification_token=secrets.token_urlsafe(32),
        email_verification_sent_at=utcnow(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.query(User).filter(User.email == email.lower()).first()
    if user is None or not verify_password(password, user.hashed_password):
        # Deliberately identical error for "no such user" and "wrong password"
        # to avoid leaking which emails are registered.
        raise AuthError("Incorrect email or password.")
    if not user.is_active or user.deactivated_at is not None:
        raise AuthError("This account has been deactivated.")

    user.last_login_at = utcnow()
    db.commit()
    return user


def issue_tokens(user: User) -> tuple[str, str]:
    access = create_access_token(user.id, user.role.value)
    refresh = create_refresh_token(user.id)
    return access, refresh


def refresh_access_token(db: Session, refresh_token: str) -> tuple[str, str]:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except TokenError as exc:
        raise AuthError(str(exc)) from exc

    user = db.get(User, uuid.UUID(payload["sub"]))
    if user is None or not user.is_active or user.deactivated_at is not None:
        raise AuthError("User not found or inactive.")

    return issue_tokens(user)


def verify_email(db: Session, token: str) -> User:
    user = db.query(User).filter(User.email_verification_token == token).first()
    if user is None:
        raise AuthError("Invalid or expired verification link.")
    if user.email_verification_sent_at and utcnow() - as_aware_utc(user.email_verification_sent_at) > timedelta(
        hours=EMAIL_VERIFICATION_TOKEN_TTL_HOURS
    ):
        raise AuthError("Verification link has expired. Please request a new one.")

    user.is_email_verified = True
    user.email_verification_token = None
    db.commit()
    return user


def start_password_reset(db: Session, email: str) -> str | None:
    """Returns the raw reset token to send by email, or None if no such account
    (the API layer must respond identically either way to avoid email enumeration)."""
    user = db.query(User).filter(User.email == email.lower()).first()
    if user is None:
        return None

    token = secrets.token_urlsafe(32)
    user.password_reset_token = token
    user.password_reset_expires_at = utcnow() + timedelta(minutes=PASSWORD_RESET_TOKEN_TTL_MINUTES)
    db.commit()
    return token


def complete_password_reset(db: Session, token: str, new_password: str) -> User:
    user = db.query(User).filter(User.password_reset_token == token).first()
    if user is None or user.password_reset_expires_at is None:
        raise AuthError("Invalid or expired reset link.")
    if utcnow() > as_aware_utc(user.password_reset_expires_at):
        raise AuthError("Reset link has expired. Please request a new one.")

    user.hashed_password = hash_password(new_password)
    user.password_reset_token = None
    user.password_reset_expires_at = None
    db.commit()
    return user
