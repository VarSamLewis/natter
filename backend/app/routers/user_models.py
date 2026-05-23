"""
GET    /api/v1/models/saved          — list user's saved models (keys masked)
POST   /api/v1/models/saved          — add a new model entry
DELETE /api/v1/models/saved/{id}     — remove a model entry
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.auth import require_user
from app.database import get_db
from app.encryption import decrypt_key, encrypt_key
from app.models.db_models import UserModel
from app.models.schemas import UserModelCreate, UserModelOut, UserModelsResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/models/saved", tags=["user-models"])


@router.get("", response_model=UserModelsResponse)
async def list_user_models(
    current_user: str = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> UserModelsResponse:
    try:
        result = await db.execute(
            select(UserModel)
            .where(UserModel.user_id == current_user)
            .order_by(UserModel.created_at)
        )
        rows = result.scalars().all()
    except Exception as exc:
        logger.exception("Failed to list models for user %s", current_user)
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc

    out = [
        UserModelOut(
            id=r.id,
            user_id=r.user_id,
            provider=r.provider,
            model_name=r.model_name,
            model_identifier=r.model_identifier,
            has_key=bool(r.api_key_enc),
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]
    return UserModelsResponse(models=out)


@router.post("", response_model=UserModelOut, status_code=status.HTTP_201_CREATED)
async def add_user_model(
    body: UserModelCreate,
    current_user: str = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> UserModelOut:
    encrypted = encrypt_key(body.api_key) if body.api_key else None

    row = UserModel(
        user_id=current_user,
        provider=body.provider,
        model_name=body.model_name,
        model_identifier=body.model_identifier,
        api_key_enc=encrypted,
    )

    try:
        db.add(row)
        await db.commit()
        await db.refresh(row)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Model identifier '{body.model_identifier}' already exists for this user.",
        )
    except Exception as exc:
        await db.rollback()
        logger.exception("Failed to add model for user %s", current_user)
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc

    return UserModelOut(
        id=row.id,
        user_id=row.user_id,
        provider=row.provider,
        model_name=row.model_name,
        model_identifier=row.model_identifier,
        has_key=bool(row.api_key_enc),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.delete("/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_model(
    model_id: int,
    current_user: str = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        result = await db.execute(
            select(UserModel).where(
                UserModel.id == model_id,
                UserModel.user_id == current_user,
            )
        )
        row: UserModel | None = result.scalar_one_or_none()
    except Exception as exc:
        logger.exception("DB error fetching model %s", model_id)
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc

    if row is None:
        raise HTTPException(status_code=404, detail="Model not found.")

    try:
        await db.delete(row)
        await db.commit()
    except Exception as exc:
        await db.rollback()
        logger.exception("Failed to delete model %s", model_id)
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


# ---------------------------------------------------------------------------
# Internal helper used by the chat route to resolve the API key for a model
# ---------------------------------------------------------------------------


async def get_api_key_for_model(
    user_id: str,
    model_identifier: str,
    db: AsyncSession,
) -> str:
    """
    Looks up and decrypts the stored API key for a given user + model identifier.
    Returns an empty string if no entry exists.
    """
    try:
        result = await db.execute(
            select(UserModel).where(
                UserModel.user_id == user_id,
                UserModel.model_identifier == model_identifier,
            )
        )
        row: UserModel | None = result.scalar_one_or_none()
        if row is None or not row.api_key_enc:
            return ""
        return decrypt_key(row.api_key_enc)
    except Exception as exc:
        logger.error(
            "Failed to retrieve API key for model %s: %s", model_identifier, exc
        )
        return ""
