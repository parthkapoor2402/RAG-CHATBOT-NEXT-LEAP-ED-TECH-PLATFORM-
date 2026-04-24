from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=16_000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=16_000)
    cohort_id: str | None = None
    """Optional filter passed to Phase 3 retrieval."""
    messages: list[ChatMessage] | None = None
    """Prior turns for Groq context (user/assistant only)."""


class CitationOut(BaseModel):
    source_url: str
    cohort_id: str
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[CitationOut]
    skipped_llm: bool = False
    refusal_reason: str | None = None


class HealthResponse(BaseModel):
    ok: bool
    chroma_index_present: bool
    groq_key_present: bool
    courses_json_present: bool = False
    """True when ``data/structured/courses.json`` exists and parses."""
    courses_generated_at: str | None = None
    """ISO timestamp from ``courses.json`` (Phase 1 bundle write)."""
    courses_latest_last_updated: str | None = None
    """Latest per-course ``last_updated`` in ``courses.json`` when present."""
