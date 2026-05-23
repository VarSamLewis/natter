from datetime import datetime
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared message shape (mirrors OpenAI chat message format)
# ---------------------------------------------------------------------------


class ChatMessage(BaseModel):
    role: str = Field(..., description="one of: system, user, assistant")
    content: str


# ---------------------------------------------------------------------------
# Chat stream endpoint
# ---------------------------------------------------------------------------


class ChatStreamRequest(BaseModel):
    model: str = Field(
        ..., description="Full model identifier string e.g. openai/gpt-4o"
    )
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    messages: list[ChatMessage] = Field(..., min_length=1)
    session_id: str = Field(
        ..., description="Client-generated UUID grouping all turns in a conversation"
    )


# ---------------------------------------------------------------------------
# Models list endpoint
# ---------------------------------------------------------------------------


class ModelInfo(BaseModel):
    id: str
    name: str
    context_length: int | None = None
    provider: str | None = None


class ModelsResponse(BaseModel):
    models: list[ModelInfo]


# ---------------------------------------------------------------------------
# GET /api/v1/history  — session index
# Each item is one row from chat_hist_sum (one per session).
# ---------------------------------------------------------------------------


class SessionSummary(BaseModel):
    session_id: str
    user_id: str
    summary: str
    model: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class HistoryListResponse(BaseModel):
    sessions: list[SessionSummary]


# ---------------------------------------------------------------------------
# GET /api/v1/history/{session_id}  — full message hydration
# Returns every turn from chat_history for the given session.
# ---------------------------------------------------------------------------


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    sequence: int
    model: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SessionDetailResponse(BaseModel):
    session_id: str
    user_id: str
    summary: str
    messages: list[ChatMessageOut]


# ---------------------------------------------------------------------------
# POST /api/v1/history/title
# Regenerates / updates the summary text for an existing session.
# ---------------------------------------------------------------------------


class UpdateSummaryRequest(BaseModel):
    session_id: str = Field(..., description="UUID of the session to update")
    user_message: str = Field(..., description="Representative user message")
    assistant_message: str = Field(..., description="Representative assistant response")


class UpdateSummaryResponse(BaseModel):
    session_id: str
    summary: str


# ---------------------------------------------------------------------------
# User model CRUD endpoints
# ---------------------------------------------------------------------------


class UserModelCreate(BaseModel):
    provider: str = Field(
        ..., description="Provider identifier e.g. gemini, openai, openrouter"
    )
    model_name: str = Field(
        ..., description="User-visible model name e.g. Gemini 2.0 Flash"
    )
    model_identifier: str = Field(..., description="Model string e.g. gemini-2.0-flash")
    api_key: str = Field(
        "", description="Plain-text API key — encrypted before storage"
    )


class UserModelOut(BaseModel):
    id: int
    user_id: str
    provider: str
    model_name: str
    model_identifier: str
    has_key: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserModelsResponse(BaseModel):
    models: list[UserModelOut]


# ---------------------------------------------------------------------------
# Internal queue job payload (not exposed via API)
# ---------------------------------------------------------------------------


class QueueJob(BaseModel):
    transaction_id: str
    model: str
    temperature: float
    messages: list[ChatMessage]
    api_key: str = ""
    user_id: str = "local"
    session_id: str = ""


# ---------------------------------------------------------------------------
# Internal payload passed from worker to background writer
# ---------------------------------------------------------------------------


class CompletedJob(BaseModel):
    transaction_id: str
    user_id: str
    session_id: str
    model: str
    messages: list[ChatMessage]
    assistant_response: str
    api_key: str = ""
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: float


# ---------------------------------------------------------------------------
# Usage audit record (written to DB after stream completes)
# ---------------------------------------------------------------------------


class UsageAuditPayload(BaseModel):
    transaction_id: str
    session_id: str
    user_id: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: float
