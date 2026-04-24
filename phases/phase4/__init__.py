"""Phase 4: Groq-backed generation with strict grounding on Phase 3 chunks."""

from .config import GroqSettings
from .generate import Citation, GenerationResult, generate
from .guards import REFUSAL_NO_CONTEXT, REFUSAL_OUT_OF_SCOPE, is_out_of_scope_or_pii
from .rag_turn import answer_with_rag

__all__ = [
    "Citation",
    "GenerationResult",
    "GroqSettings",
    "REFUSAL_NO_CONTEXT",
    "REFUSAL_OUT_OF_SCOPE",
    "answer_with_rag",
    "generate",
    "is_out_of_scope_or_pii",
]
