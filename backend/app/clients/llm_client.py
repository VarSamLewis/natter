"""
Provider factory and streaming client.

v0.0.1 supports Gemini only via the Google AI Studio OpenAI-compatible
endpoint. The factory class pattern is retained so additional providers
can be wired in later without touching the calling layer.
"""

import logging
from collections.abc import AsyncGenerator

from openai import AsyncOpenAI, APIError, APIConnectionError, AuthenticationError

from app.config import settings
from app.models.schemas import ChatMessage

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Provider factory
# ---------------------------------------------------------------------------


class ProviderClient:
    """
    Stateless factory that builds an AsyncOpenAI-compatible client for
    the configured provider. Currently Gemini only.
    """

    @staticmethod
    def build(api_key: str) -> AsyncOpenAI:
        return AsyncOpenAI(
            base_url=settings.gemini_base_url,
            api_key=api_key,
        )


# ---------------------------------------------------------------------------
# Public streaming interface
# ---------------------------------------------------------------------------


async def stream_completion(
    model: str,
    messages: list[ChatMessage],
    temperature: float,
    api_key: str,
) -> AsyncGenerator[str, None]:
    """
    Yields raw text delta strings from the upstream provider.

    Errors are caught and yielded as a sentinel string prefixed with ERROR:
    so the frontend can detect failures without the server socket dropping.
    """
    if not api_key:
        yield "ERROR: No API key found for the selected model. Add one in Settings."
        return
    if not model:
        yield "ERROR: No model selected. Choose a model from the sidebar."
        return

    client = ProviderClient.build(api_key)
    payload: list[dict[str, str]] = [
        {"role": m.role, "content": m.content} for m in messages
    ]

    try:
        stream = await client.chat.completions.create(
            model=model,
            messages=payload,
            temperature=temperature,
            stream=True,
        )

        async for chunk in stream:
            try:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
            except (IndexError, AttributeError):
                continue

    except AuthenticationError as exc:
        logger.error("Authentication failure for model %s: %s", model, exc)
        yield "ERROR: Authentication failed. Check your Gemini API key."

    except APIConnectionError as exc:
        logger.error("Connection error for model %s: %s", model, exc)
        yield "ERROR: Could not connect to the Gemini endpoint."

    except APIError as exc:
        logger.error("API error for model %s: %s", model, exc)
        yield f"ERROR: Gemini returned an error — {exc.message}"

    except Exception as exc:
        logger.exception("Unexpected error during stream for model %s", model)
        yield f"ERROR: Unexpected server error — {str(exc)}"

    finally:
        await client.close()


# ---------------------------------------------------------------------------
# Non-streaming call: title generation
# ---------------------------------------------------------------------------


async def fetch_title(
    user_message: str,
    assistant_message: str,
    api_key: str,
) -> str:
    """
    Generates a 3-5 word thread title from the first exchange.
    Falls back to 'New Conversation' on any error.
    """
    if not api_key:
        return "New Conversation"
    client = ProviderClient.build(api_key)
    prompt = (
        "Based on the following conversation exchange, generate a concise title "
        "of exactly 3 to 5 words. Output only the title text with no punctuation, "
        "quotes, or extra commentary.\n\n"
        f"User: {user_message}\n\n"
        f"Assistant: {assistant_message}"
    )

    try:
        response = await client.chat.completions.create(
            model=settings.title_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=settings.title_max_tokens,
            stream=False,
        )
        return (response.choices[0].message.content or "New Conversation").strip()

    except Exception as exc:
        logger.error("Title generation failed: %s", exc)
        return "New Conversation"

    finally:
        await client.close()


# ---------------------------------------------------------------------------
# Non-streaming call: conversation summary generation
# ---------------------------------------------------------------------------


async def fetch_summary(
    user_message: str,
    assistant_message: str,
    api_key: str,
) -> str:
    """
    Generates a 2-3 sentence summary of the opening exchange.
    Stored in chat_hist_sum. Falls back to empty string on error.
    """
    if not api_key:
        return ""
    client = ProviderClient.build(api_key)
    prompt = (
        "Summarise the following conversation exchange in 2 to 3 concise sentences. "
        "Focus on the topic and any key information exchanged. "
        "Output only the summary text with no preamble or extra commentary.\n\n"
        f"User: {user_message}\n\n"
        f"Assistant: {assistant_message}"
    )

    try:
        response = await client.chat.completions.create(
            model=settings.title_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=256,
            stream=False,
        )
        return (response.choices[0].message.content or "").strip()

    except Exception as exc:
        logger.error("Summary generation failed: %s", exc)
        return ""

    finally:
        await client.close()
