"""
POST /api/v1/auth/login   — verify credentials, return JWT
POST /api/v1/auth/logout  — stateless, signals frontend to drop token
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import create_token, verify_password
from app.database import get_db
from app.models.db_models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


@router.post("/login", response_model=LoginResponse)
async def login(
    body: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> LoginResponse:
    try:
        result = await db.execute(select(User).where(User.username == body.username))
        user: User | None = result.scalar_one_or_none()
    except Exception as exc:
        logger.exception("DB error during login for user %s", body.username)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error.",
        ) from exc

    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    token = create_token(user.username)
    logger.info("User %s logged in.", user.username)
    return LoginResponse(access_token=token, username=user.username)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout() -> None:
    """
    Stateless logout — the backend holds no session state.
    The frontend is responsible for dropping the token from localStorage.
    """
    return None
