from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .chroma_store import build_collection, write_active_pointer
from .config import Phase2Settings
from .io import load_chunks_jsonl


@dataclass
class Phase2Result:
    run_id: str
    collection_name: str
    chunk_count: int
    persist_directory: Path
    active_pointer_path: Path
    embedding_model: str


def run_phase2(
    *,
    settings: Phase2Settings | None = None,
    chunks_jsonl: Path | None = None,
    run_id: str | None = None,
) -> Phase2Result:
    """
    Read Phase 1 `course_chunks.jsonl`, embed with sentence-transformers via Chroma,
    write a new versioned collection, and atomically point `active.json` at it
    (swap pattern for Phase 6).
    """
    cfg = settings or Phase2Settings.from_env()
    path = chunks_jsonl or cfg.chunks_jsonl
    rid = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    chunks = load_chunks_jsonl(path)
    col, n = build_collection(
        chunks=chunks,
        persist_directory=cfg.chroma_persist_dir,
        run_id=rid,
        embedding_model=cfg.embedding_model,
    )

    write_active_pointer(
        cfg.active_pointer_path,
        project_root=cfg.project_root,
        persist_directory=cfg.chroma_persist_dir,
        collection_name=col.name,
        run_id=rid,
        embedding_model=cfg.embedding_model,
        chunk_count=n,
        chunks_source=path,
    )

    return Phase2Result(
        run_id=rid,
        collection_name=col.name,
        chunk_count=n,
        persist_directory=cfg.chroma_persist_dir,
        active_pointer_path=cfg.active_pointer_path,
        embedding_model=cfg.embedding_model,
    )
