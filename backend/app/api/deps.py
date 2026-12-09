"""FastAPI dependencies for authentication and request context."""

from typing import Optional

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import StyleMateError
from app.core.firebase import verify_firebase_id_token
from app.schemas.user import AuthenticatedUser

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> AuthenticatedUser:
    """Verify the Bearer Firebase ID token and return the authenticated user."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise StyleMateError(
            "Authentication required. Provide a valid Bearer token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="AUTH_REQUIRED",
        )

    claims = verify_firebase_id_token(credentials.credentials)
    uid = claims.get("uid") or claims.get("sub")
    if not uid:
        raise StyleMateError(
            "Authentication token does not contain a user identifier.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="INVALID_TOKEN_CLAIMS",
        )

    return AuthenticatedUser(
        uid=uid,
        email=claims.get("email"),
        name=claims.get("name"),
        picture=claims.get("picture"),
        email_verified=bool(claims.get("email_verified", False)),
    )
