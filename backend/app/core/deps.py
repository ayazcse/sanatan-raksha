"""
FastAPI dependencies for authentication and role-based access control.

Design rule: the JWT's `role` claim is read only to avoid an extra query on
hot paths that don't need it; every function in this file that gates a
privileged action re-fetches the User row and checks `user.role` and
`user.is_active` from the database, so a role revoked or an account
deactivated after a token was issued takes effect immediately rather than
waiting for the token to expire.
"""
import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import TokenError, decode_token
from app.models.enums import UserRole
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    try:
        payload = decode_token(credentials.credentials, expected_type="access")
    except TokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    user_id = payload.get("sub")
    try:
        user = db.get(User, uuid.UUID(user_id))
    except (ValueError, TypeError):
        user = None

    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if not user.is_active or user.deactivated_at is not None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")
    return user


def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    if credentials is None:
        return None
    try:
        return get_current_user(credentials, db)
    except HTTPException:
        return None


def require_roles(*allowed_roles: UserRole):
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This action requires one of these roles: {', '.join(r.value for r in allowed_roles)}",
            )
        return current_user

    return dependency


require_moderator = require_roles(UserRole.MODERATOR, UserRole.ADMINISTRATOR)
require_admin = require_roles(UserRole.ADMINISTRATOR)
require_temple_rep_or_above = require_roles(
    UserRole.TEMPLE_REPRESENTATIVE, UserRole.MODERATOR, UserRole.ADMINISTRATOR
)
# Module J — National Intelligence Dashboard. Aggregate analytics are a
# research/moderation tool, not a public feature, so access is restricted to
# roles with a legitimate oversight purpose rather than every registered user.
require_analyst = require_roles(UserRole.RESEARCHER, UserRole.MODERATOR, UserRole.ADMINISTRATOR)
