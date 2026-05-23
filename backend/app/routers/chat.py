"""
POST /api/v1/chat/stream

Accepts the chat payload and optional provider key headers, enqueues the
job, then opens a Server-Sent Events stream that drains the per-transaction
response queue fed by the background worker.

After the stream completes, three non-blocking background tasks fire:
  1. Write usage audit record to usage_records.
  2. Write every message turn to chat_history.
  3. On the first exchange of a new session, generate and store a summary
     in chat_hist_sum.
"""

import asyncio
import json
import logging
import uuid
from collections.abc import AsyncGenerator

from fastapi import APIRouter, BackgroundTasks, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import queue_worker
from app.auth import require_user
from app.clients.llm_client import fetch_summary
from app.database import AsyncSessionLocal, get_db
from app.models.db_models import ChatHistSum, ChatHistory, UsageRecord
from app.models.schemas import ChatStreamRequest, CompletedJob, QueueJob
from app.routers.user_models import get_api_key_for_model

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])

# SSE consumer timeout — if the worker stalls longer than this the generator exits cleanly.
_SSE_TIMEOUT_SECONDS = 120.0


# ---------------------------------------------------------------------------
# Background task: write usage audit record
# ---------------------------------------------------------------------------


async def _write_usage(job: CompletedJob) -> None:
    record = UsageRecord(
        transaction_id=job.transaction_id,
        session_id=job.session_id,
        user_id=job.user_id,
        model=job.model,
        prompt_tokens=job.prompt_tokens,
        completion_tokens=job.completion_tokens,
        total_tokens=job.total_tokens,
        estimated_cost_usd=job.estimated_cost_usd,
    )
    try:
        async with AsyncSessionLocal() as session:
            session.add(record)
            await session.commit()
        logger.debug("Usage record written for transaction %s", job.transaction_id)
    except Exception as exc:
        logger.error("Failed to write usage record for %s: %s", job.transaction_id, exc)


# ---------------------------------------------------------------------------
# Background task: persist all message turns to chat_history
# ---------------------------------------------------------------------------


async def _write_chat_history(job: CompletedJob) -> None:
    rows: list[ChatHistory] = []

    # Write every message from the incoming history (user + any prior turns).
    for idx, message in enumerate(job.messages):
        rows.append(
            ChatHistory(
                session_id=job.session_id,
                user_id=job.user_id,
                role=message.role,
                content=message.content,
                sequence=idx,
                model=job.model,
            )
        )

    # Append the assistant response as the final turn.
    if job.assistant_response:
        rows.append(
            ChatHistory(
                session_id=job.session_id,
                user_id=job.user_id,
                role="assistant",
                content=job.assistant_response,
                sequence=len(job.messages),
                model=job.model,
            )
        )

    try:
        async with AsyncSessionLocal() as session:
            session.add_all(rows)
            await session.commit()
        logger.debug(
            "Chat history written for session %s (%d rows)",
            job.session_id,
            len(rows),
        )
    except Exception as exc:
        logger.error(
            "Failed to write chat history for session %s: %s", job.session_id, exc
        )


# ---------------------------------------------------------------------------
# Background task: generate and store summary on the first exchange
# ---------------------------------------------------------------------------


async def _write_summary_if_new_session(job: CompletedJob) -> None:
    # Check whether a summary already exists for this session.
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(ChatHistSum).where(ChatHistSum.session_id == job.session_id)
            )
            existing = result.scalar_one_or_none()

        if existing is not None:
            return  # Not the first exchange — skip.

    except Exception as exc:
        logger.error(
            "DB check for existing summary failed for session %s: %s",
            job.session_id,
            exc,
        )
        return

    # Find the first user message to use as the summary input.
    first_user = next((m.content for m in job.messages if m.role == "user"), "")

    if not first_user or not job.assistant_response:
        return

    summary_text = await fetch_summary(
        user_message=first_user,
        assistant_message=job.assistant_response,
        api_key=job.api_key,
    )

    record = ChatHistSum(
        session_id=job.session_id,
        user_id=job.user_id,
        summary=summary_text,
        model=job.model,
    )

    try:
        async with AsyncSessionLocal() as session:
            session.add(record)
            await session.commit()
        logger.debug("Summary written for session %s", job.session_id)
    except Exception as exc:
        logger.error("Failed to write summary for session %s: %s", job.session_id, exc)


# ---------------------------------------------------------------------------
# SSE generator
# ---------------------------------------------------------------------------


async def _sse_generator(
    transaction_id: str,
    response_q: asyncio.Queue[str | None],
    background_tasks: BackgroundTasks,
) -> AsyncGenerator[str, None]:
    try:
        while True:
            try:
                token = await asyncio.wait_for(
                    response_q.get(), timeout=_SSE_TIMEOUT_SECONDS
                )
            except asyncio.TimeoutError:
                logger.warning(
                    "SSE generator timed out waiting for worker on tx %s",
                    transaction_id,
                )
                yield 'data: {"error": "Response timed out."}\n\n'
                yield "data: [DONE]\n\n"
                break

            if token is None:
                yield "data: [DONE]\n\n"
                break

            payload = json.dumps({"token": token})
            yield f"data: {payload}\n\n"

    except asyncio.CancelledError:
        logger.info("Client disconnected mid-stream for transaction %s", transaction_id)
    finally:
        queue_worker.deregister_transaction(transaction_id)

        # Wait briefly for the worker to store the completed job.
        for _ in range(20):
            if transaction_id in queue_worker.completed_jobs:
                break
            await asyncio.sleep(0.05)

        job = queue_worker.pop_completed_job(transaction_id)
        if job is not None:
            background_tasks.add_task(_write_usage, job)
            background_tasks.add_task(_write_chat_history, job)
            background_tasks.add_task(_write_summary_if_new_session, job)


# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------


@router.post("/stream")
async def chat_stream(
    request_body: ChatStreamRequest,
    background_tasks: BackgroundTasks,
    current_user: str = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    transaction_id = str(uuid.uuid4())

    # Resolve and decrypt the API key for this user + model from the DB.
    api_key = await get_api_key_for_model(current_user, request_body.model, db)
    logger.debug(
        "get_api_key_for_model(user=%s, model=%s) returned key_len=%d",
        current_user,
        request_body.model,
        len(api_key),
    )

    job = QueueJob(
        transaction_id=transaction_id,
        model=request_body.model,
        temperature=request_body.temperature,
        messages=request_body.messages,
        api_key=api_key,
        user_id=current_user,
        session_id=request_body.session_id,
    )

    response_q = queue_worker.register_transaction(transaction_id)

    try:
        await queue_worker.request_queue.put(job)
    except asyncio.QueueFull:
        queue_worker.deregister_transaction(transaction_id)

        async def _queue_full_error() -> AsyncGenerator[str, None]:
            yield 'data: {"error": "Server queue is full. Please retry shortly."}\n\n'
            yield "data: [DONE]\n\n"

        return StreamingResponse(_queue_full_error(), media_type="text/event-stream")

    logger.info(
        "Enqueued transaction %s for model %s session %s",
        transaction_id,
        request_body.model,
        request_body.session_id,
    )

    return StreamingResponse(
        _sse_generator(transaction_id, response_q, background_tasks),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Transaction-Id": transaction_id,
        },
    )
