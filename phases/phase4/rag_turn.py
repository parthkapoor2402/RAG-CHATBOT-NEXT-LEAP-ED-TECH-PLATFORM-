from __future__ import annotations

from dataclasses import replace

from phases.phase3 import retrieve
from phases.phase3.types import RetrievedChunk

from .config import GroqSettings
from .generate import Citation, GenerationResult, generate
from .guards import REFUSAL_NO_CONTEXT, REFUSAL_OUT_OF_SCOPE, is_out_of_scope_or_pii


def answer_with_rag(
    user_message: str,
    *,
    top_k: int | None = None,
    cohort_id: str | None = None,
    chunk_types: list[str] | None = None,
    history: list[dict[str, str]] | None = None,
    settings: GroqSettings | None = None,
) -> GenerationResult:
    """
    Guardrails → retrieve (Phase 3) → generate (Phase 4) in one call.
    Suitable for Phase 5 backend or CLI smoke tests.
    """
    if is_out_of_scope_or_pii(user_message):
        return GenerationResult(
            answer=REFUSAL_OUT_OF_SCOPE,
            citations=[],
            skipped_llm=True,
            refusal_reason="out_of_scope_or_pii",
        )

    chunks: list[RetrievedChunk] = retrieve(
        user_message,
        top_k=top_k,
        cohort_id=cohort_id,
        chunk_types=chunk_types,
    )
    if not chunks:
        return GenerationResult(
            answer=REFUSAL_NO_CONTEXT,
            citations=[],
            skipped_llm=True,
            refusal_reason="no_retrieval_hits",
        )

    gen = generate(user_message, chunks, settings=settings, history=history)
    if gen.skipped_llm:
        return gen
    # If model left answer empty but had chunks, fall back to no-context wording
    if not gen.answer.strip():
        return replace(
            gen,
            answer=REFUSAL_NO_CONTEXT,
            skipped_llm=True,
            refusal_reason="empty_model_answer",
        )
    return gen
