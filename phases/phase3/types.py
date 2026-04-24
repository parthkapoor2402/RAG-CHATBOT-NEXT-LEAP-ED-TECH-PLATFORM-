from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievedChunk:
    """One evidence item from the vector store for Phase 4."""

    text: str
    source_url: str
    information_source_url: str
    cohort_id: str
    chunk_type: str
    score: float
    distance: float
