from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _default_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Phase2Settings:
    """Defaults align with architecture: local embeddings + file-backed vector store."""

    project_root: Path
    chunks_jsonl: Path
    chroma_persist_dir: Path
    active_pointer_path: Path
    embedding_model: str

    @classmethod
    def from_env(cls, project_root: Path | None = None) -> Phase2Settings:
        root = project_root or _default_project_root()
        return cls(
            project_root=root,
            chunks_jsonl=Path(
                os.environ.get("NEXTLEAP_CHUNKS_JSONL", str(root / "data" / "chunks" / "course_chunks.jsonl"))
            ),
            chroma_persist_dir=Path(
                os.environ.get("NEXTLEAP_CHROMA_DIR", str(root / "data" / "embeddings" / "chroma_db"))
            ),
            active_pointer_path=Path(
                os.environ.get("NEXTLEAP_ACTIVE_INDEX", str(root / "data" / "embeddings" / "active.json"))
            ),
            embedding_model=os.environ.get(
                "NEXTLEAP_EMBEDDING_MODEL",
                "onnx-minilm-l6-v2",
            ),
        )
