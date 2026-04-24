"""Build embeddings index from Phase 1 chunks. Execute from repo root."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from phases.phase2.config import Phase2Settings  # noqa: E402
from phases.phase2.pipeline import run_phase2  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description="NextLeap Phase 2 — embed course_chunks.jsonl into Chroma")
    p.add_argument(
        "--chunks",
        type=Path,
        default=None,
        help="Path to course_chunks.jsonl (default: data/chunks/course_chunks.jsonl)",
    )
    p.add_argument("--run-id", type=str, default=None, help="Optional fixed run id (default: UTC timestamp)")
    args = p.parse_args()

    cfg = Phase2Settings.from_env()
    chunks_path = args.chunks or cfg.chunks_jsonl
    res = run_phase2(settings=cfg, chunks_jsonl=chunks_path, run_id=args.run_id)
    print(
        f"Indexed {res.chunk_count} chunks into collection {res.collection_name!r} "
        f"(run_id={res.run_id})\nEmbedding model: {res.embedding_model}\n"
        f"Active pointer: {res.active_pointer_path}"
    )


if __name__ == "__main__":
    main()
