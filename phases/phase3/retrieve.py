from __future__ import annotations

import os
from typing import Any

from chromadb.api.models.Collection import Collection

from phases.phase2.chroma_store import get_active_collection

from .types import RetrievedChunk


def _score_from_distance(distance: float) -> float:
    """Higher = closer match (heuristic; Chroma returns lower-is-closer L2 by default)."""
    if distance < 0:
        return 0.0
    return float(1.0 / (1.0 + distance))


def _build_where(
    cohort_id: str | None,
    chunk_types: list[str] | None,
) -> dict[str, Any] | None:
    if cohort_id and chunk_types:
        return {
            "$and": [
                {"cohort_id": cohort_id},
                {"chunk_type": {"$in": chunk_types}},
            ]
        }
    if cohort_id:
        return {"cohort_id": cohort_id}
    if chunk_types:
        return {"chunk_type": {"$in": chunk_types}}
    return None


def retrieve(
    query: str,
    *,
    top_k: int | None = None,
    cohort_id: str | None = None,
    chunk_types: list[str] | None = None,
    collection: Collection | None = None,
    pointer: dict[str, Any] | None = None,
    min_score: float | None = None,
) -> list[RetrievedChunk]:
    """
    Dense similarity search over the active Phase 2 index.

    Returns ordered chunks (best first) with `score` derived from Chroma distance.
    """
    k = top_k if top_k is not None else int(os.environ.get("NEXTLEAP_TOP_K", "5"))
    ms = min_score
    if ms is None:
        ms = float(os.environ.get("NEXTLEAP_MIN_RETRIEVAL_SCORE", "0"))

    col, _ptr = (collection, pointer) if collection is not None else get_active_collection()
    where = _build_where(cohort_id, chunk_types)

    q_kw: dict[str, Any] = {
        "query_texts": [query.strip()],
        "n_results": k,
        "include": ["documents", "metadatas", "distances"],
    }
    if where is not None:
        q_kw["where"] = where
    raw = col.query(**q_kw)

    docs = (raw.get("documents") or [[]])[0]
    metas = (raw.get("metadatas") or [[]])[0]
    dists = (raw.get("distances") or [[]])[0]

    out: list[RetrievedChunk] = []
    for text, meta, dist in zip(docs, metas, dists, strict=False):
        if not text or not isinstance(meta, dict):
            continue
        d = float(dist) if dist is not None else 0.0
        sc = _score_from_distance(d)
        if ms > 0 and sc < ms:
            continue
        url = str(meta.get("source_url") or meta.get("information_source_url") or "")
        iurl = str(meta.get("information_source_url") or meta.get("source_url") or url)
        out.append(
            RetrievedChunk(
                text=text,
                source_url=url,
                information_source_url=iurl,
                cohort_id=str(meta.get("cohort_id") or ""),
                chunk_type=str(meta.get("chunk_type") or ""),
                score=sc,
                distance=d,
            )
        )
    return out
