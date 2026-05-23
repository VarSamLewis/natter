"""
GET  /api/v1/history                    — session index (from chat_hist_sum)
GET  /api/v1/history/{session_id}       — full message hydration (from chat_history)
POST /api/v1/history/title              — regenerate / update summary for a session

Provider keys are accepted on all routes via the same headers used by the
chat stream endpoint so the calling layer is fully consistent.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_user
from app.clients.llm_client import fetch_summary
from app.database import get_db
from app.models.db_models import ChatHistSum, ChatHistory
from app.models.schemas import (
    ChatMessageOut,
    HistoryListResponse,
    SessionDetailResponse,
    SessionSummary,
    UpdateSummaryRequest,
    UpdateSummaryResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/history", tags=["history"])


# ---------------------------------------------------------------------------
# GET /api/v1/history
# ---------------------------------------------------------------------------


@router.get("", response_model=HistoryListResponse)
async def list_sessions(
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_user),
) -> HistoryListResponse:
    try:
        result = await db.execute(
            select(ChatHistSum).order_by(ChatHistSum.created_at.desc())
        )
        rows = result.scalars().all()
        sessions = [SessionSummary.model_validate(r) for r in rows]
        return HistoryListResponse(sessions=sessions)

    except Exception as exc:
        logger.exception("Failed to list sessions")
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


# ---------------------------------------------------------------------------
# GET /api/v1/history/{session_id}
# ---------------------------------------------------------------------------


@router.get("/{session_id}", response_model=SessionDetailResponse)
async def get_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_user),
) -> SessionDetailResponse:
    try:
        sum_result = await db.execute(
            select(ChatHistSum).where(ChatHistSum.session_id == session_id)
        )
        summary_row: ChatHistSum | None = sum_result.scalar_one_or_none()

        msg_result = await db.execute(
            select(ChatHistory)
            .where(ChatHistory.session_id == session_id)
            .order_by(ChatHistory.sequence)
        )
        messages = msg_result.scalars().all()

    except Exception as exc:
        logger.exception("Database error fetching session %s", session_id)
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc

    if not messages and summary_row is None:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found.")

    messages_out = [ChatMessageOut.model_validate(m) for m in messages]

    return SessionDetailResponse(
        session_id=session_id,
        user_id=summary_row.user_id if summary_row else "local",
        summary=summary_row.summary if summary_row else "",
        messages=messages_out,
    )


# ---------------------------------------------------------------------------
# POST /api/v1/history/title
# Regenerates the summary for an existing session and writes it back.
# ---------------------------------------------------------------------------


@router.post("/title", response_model=UpdateSummaryResponse)
async def regenerate_summary(
    body: UpdateSummaryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_user),
) -> UpdateSummaryResponse:
    from app.routers.user_models import get_api_key_for_model

    try:
        result = await db.execute(
            select(ChatHistSum).where(ChatHistSum.session_id == body.session_id)
        )
        row: ChatHistSum | None = result.scalar_one_or_none()
    except Exception as exc:
        logger.exception("Database error looking up session %s", body.session_id)
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc

    if row is None:
        raise HTTPException(
            status_code=404, detail=f"Session {body.session_id} not found."
        )

    # Resolve the API key for the model stored on the summary row.
    api_key = await get_api_key_for_model(current_user, row.model, db)

    new_summary = await fetch_summary(
        user_message=body.user_message,
        assistant_message=body.assistant_message,
        api_key=api_key,
    )

    try:
        row.summary = new_summary
        await db.commit()
        await db.refresh(row)
    except Exception as exc:
        logger.exception("Failed to persist summary for session %s", body.session_id)
        raise HTTPException(
            status_code=500, detail=f"Database write error: {exc}"
        ) from exc

    return UpdateSummaryResponse(session_id=body.session_id, summary=new_summary)
