"""
Global FIFO request queue and background worker loop.

Architecture
------------
1.  The chat stream route enqueues a QueueJob into `request_queue`.
2.  It registers a per-transaction asyncio.Queue in `response_queues`
    and waits on it for token strings.
3.  The single background worker pulls jobs one at a time, calls the LLM
    streaming client, and pushes each token string (or the sentinel None)
    into the matching response queue.
4.  The chat route drains its response queue and yields SSE frames to the
    HTTP client.
5.  After the stream is complete the worker stores a CompletedJob in
    `completed_jobs` so the background DB writer can persist messages,
    usage stats, and kick off the summary LLM call.

This design serialises LLM calls through a single worker, protecting local
hardware from concurrent memory pressure, while keeping each HTTP connection
fully non-blocking via asyncio primitives.
"""

import asyncio
import logging

from app.clients.llm_client import stream_completion
from app.config import settings
from app.models.schemas import CompletedJob, QueueJob, UsageAuditPayload

logger = logging.getLogger(__name__)

# One bounded queue for incoming jobs.
request_queue: asyncio.Queue[QueueJob] = asyncio.Queue(
    maxsize=settings.request_queue_maxsize
)

# Per-transaction response queues keyed by transaction_id.
# Values are raw token strings or None (sentinel = stream done).
response_queues: dict[str, asyncio.Queue[str | None]] = {}

# Populated after each completed stream; consumed by the background DB writer.
completed_jobs: dict[str, CompletedJob] = {}


# ---------------------------------------------------------------------------
# Worker loop
# ---------------------------------------------------------------------------


async def worker_loop() -> None:
    logger.info("Queue worker started.")
    while True:
        job: QueueJob = await request_queue.get()
        tx_id = job.transaction_id

        response_q = response_queues.get(tx_id)
        if response_q is None:
            logger.warning(
                "No response queue found for transaction %s — dropping.", tx_id
            )
            request_queue.task_done()
            continue

        completion_tokens: int = 0
        assistant_chunks: list[str] = []

        try:
            async for token in stream_completion(
                model=job.model,
                messages=job.messages,
                temperature=job.temperature,
                api_key=job.api_key,
            ):
                # Guard: if client already disconnected the queue was removed.
                if tx_id not in response_queues:
                    logger.info(
                        "Response queue gone mid-stream for tx %s — aborting.", tx_id
                    )
                    break

                await response_q.put(token)

                if token.startswith("ERROR:"):
                    break

                assistant_chunks.append(token)
                completion_tokens += max(1, len(token.split()))

        except Exception as exc:
            logger.exception("Worker caught unhandled exception for tx %s", tx_id)
            if tx_id in response_queues:
                try:
                    await response_q.put(f"ERROR: Internal worker failure — {exc}")
                except Exception:
                    pass
        finally:
            # Sentinel: tells the SSE generator the stream is finished.
            if tx_id in response_queues:
                await response_q.put(None)

            prompt_tokens = sum(max(1, len(m.content.split())) for m in job.messages)
            total = prompt_tokens + completion_tokens
            cost = (prompt_tokens / 1000) * settings.default_prompt_cost_per_1k + (
                completion_tokens / 1000
            ) * settings.default_completion_cost_per_1k

            completed_jobs[tx_id] = CompletedJob(
                transaction_id=tx_id,
                user_id=job.user_id,
                session_id=job.session_id,
                model=job.model,
                messages=job.messages,
                assistant_response="".join(assistant_chunks),
                api_key=job.api_key,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total,
                estimated_cost_usd=round(cost, 8),
            )

            request_queue.task_done()
            logger.debug("Worker completed transaction %s", tx_id)


# ---------------------------------------------------------------------------
# Helpers used by the chat router
# ---------------------------------------------------------------------------


def register_transaction(transaction_id: str) -> asyncio.Queue[str | None]:
    """Create and register a response queue for a new transaction."""
    q: asyncio.Queue[str | None] = asyncio.Queue()
    response_queues[transaction_id] = q
    return q


def deregister_transaction(transaction_id: str) -> None:
    """
    Remove the response queue entry.
    Called from the SSE generator finally block — this also acts as the
    signal to the worker that the client has disconnected, causing the
    worker to abort its push loop early.
    """
    response_queues.pop(transaction_id, None)


def pop_completed_job(transaction_id: str) -> CompletedJob | None:
    """Retrieve and remove the completed job record for a finished transaction."""
    return completed_jobs.pop(transaction_id, None)
