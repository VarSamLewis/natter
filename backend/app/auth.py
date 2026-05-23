"""
Auth utilities — password hashing, JWT sign/verify, FastAPI dependency.

Password flow
-------------
On register / seed:  bcrypt generates a random salt internally and embeds it
in the hash string.  We also store the salt explicitly in the users table for
auditability.  Verification only needs the stored hash string.

JWT flow
--------
Login returns a signed HS256 token containing {"sub": username, "exp": ...}.
Every protected route injects `current_user: str` via the `require_user`
dependency which extracts and verifies the token from the Authorization header.
"""

import logging
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.config import settings

logger = logging.getLogger(__name__)

_bearer = HTTPBearer(auto_error=False)


# ---------------------------------------------------------------------------
# Password helpers
# ---------------------------------------------------------------------------


def hash_password(plain: str) -> tuple[str, str]:
    """
    Returns (password_hash, salt) as strings.
    bcrypt generates and embeds a random salt internally; we decode both
    to UTF-8 strings for storage in the database.
    """
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(plain.encode(), salt)
    return hashed.decode(), salt.decode()


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception:
        return False


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------


def create_token(username: str) -> str:
    expiry = datetime.now(timezone.utc) + timedelta(days=settings.jwt_expiry_days)
    payload = {"sub": username, "exp": expiry}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> str:
    """
    Decodes and verifies the token. Returns the username (sub claim).
    Raises HTTPException 401 on any failure.
    """
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        username: str | None = payload.get("sub")
        if not username:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing subject.",
            )
        return username
    except JWTError as exc:
        logger.debug("JWT decode failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalid or expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


# ---------------------------------------------------------------------------
# FastAPI dependency — inject into any route that requires authentication
# ---------------------------------------------------------------------------


def require_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> str:
    """
    Extracts the Bearer token from the Authorization header, verifies it,
    and returns the authenticated username.

    Usage:
        @router.get("/protected")
        async def protected(user: str = Depends(require_user)):
            ...
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return decode_token(credentials.credentials)
