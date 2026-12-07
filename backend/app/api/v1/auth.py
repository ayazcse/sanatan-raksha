from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.rate_limit import limiter
from app.models.user import User
from app.schemas.user import (
    ForgotPasswordRequest,
    RefreshRequest,
    ResetPasswordRequest,
    TokenPair,
    UserLogin,
    UserOut,
    UserRegister,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

# Per-IP limits on the endpoints most exposed to brute-force / credential-
# stuffing / automated-signup abuse. See docs/SECURITY.md for the honest
# scope of this (in-process, single-instance) limiter and why these specific
# thresholds were chosen (generous enough for a real user who mistypes a
# password a few times, tight enough to blunt a naive automated attempt).


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register(request: Request, payload: UserRegister, db: Session = Depends(get_db)):
    try:
        user = auth_service.register_user(
            db,
            email=payload.email,
            password=payload.password,
            full_name=payload.full_name,
            phone_number=payload.phone_number,
        )
    except auth_service.AuthError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    # TODO(email): wire a transactional email provider and send
    # user.email_verification_token via a real email in production. No such
    # provider is wired up yet, and there is no API endpoint that returns or
    # resends this token to the user (UserOut does not expose it either) —
    # until email sending is implemented, completing verification requires
    # an operator to read the token directly from the `users` table. See
    # docs/KNOWN_LIMITATIONS.md.
    return user


@router.post("/login", response_model=TokenPair)
@limiter.limit("10/minute")
def login(request: Request, payload: UserLogin, db: Session = Depends(get_db)):
    try:
        user = auth_service.authenticate_user(db, payload.email, payload.password)
    except auth_service.AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    access, refresh = auth_service.issue_tokens(user)
    return TokenPair(access_token=access, refresh_token=refresh)


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        access, refresh_token = auth_service.refresh_access_token(db, payload.refresh_token)
    except auth_service.AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    return TokenPair(access_token=access, refresh_token=refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout():
    # Stateless JWTs: logout is enforced client-side by discarding tokens.
    # A production deployment wanting server-side revocation should add a
    # short-lived denylist (e.g. in Redis, keyed by jti) — see KNOWN_LIMITATIONS.md.
    return None


@router.get("/verify-email")
def verify_email(token: str, db: Session = Depends(get_db)):
    try:
        auth_service.verify_email(db, token)
    except auth_service.AuthError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"message": "Email verified successfully."}


@router.post("/forgot-password")
@limiter.limit("5/minute")
def forgot_password(request: Request, payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    token = auth_service.start_password_reset(db, payload.email)
    # TODO(email): send `token` via email in production. Always return the
    # same generic response regardless of whether the account exists, to
    # avoid leaking which emails are registered.
    if token:
        pass
    return {"message": "If an account with that email exists, a password reset link has been sent."}


@router.post("/reset-password")
@limiter.limit("10/minute")
def reset_password(request: Request, payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    try:
        auth_service.complete_password_reset(db, payload.token, payload.new_password)
    except auth_service.AuthError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"message": "Password has been reset successfully."}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
