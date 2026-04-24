from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2, SentenceTransformerEmbeddingFunction


def _embedding_function(model_key: str):
    """
    Default: Chroma's ONNX MiniLM (same space as all-MiniLM-L6-v2, no PyTorch).
    Set NEXTLEAP_EMBEDDING_MODEL to a HuggingFace sentence-transformers id for ST backend.
    """
    k = (model_key or "").strip().lower()
    if k in ("", "default", "onnx-minilm-l6-v2", "onnx", "all-minilm-l6-v2"):
        return ONNXMiniLM_L6_V2()
    return SentenceTransformerEmbeddingFunction(model_name=model_key)


def _safe_collection_suffix(run_id: str) -> str:
    s = re.sub(r"[^\w.\-]+", "_", run_id).strip("_")
    return s[:80] or "default"


def build_collection(
    *,
    chunks: list[dict[str, Any]],
    persist_directory: Path,
    run_id: str,
    embedding_model: str,
) -> tuple[Collection, int]:
    """
    Create a new Chroma collection (name includes run_id), embed documents,
    and return (collection, num_added).
    """
    persist_directory.mkdir(parents=True, exist_ok=True)
    ef = _embedding_function(embedding_model)
    client = chromadb.PersistentClient(path=str(persist_directory))
    suffix = _safe_collection_suffix(run_id)
    name = f"nl_courses_{suffix}"
    # Drop if re-run same id (dev convenience)
    try:
        client.delete_collection(name)
    except Exception:  # noqa: BLE001 - collection may not exist
        pass
    col = client.create_collection(name=name, embedding_function=ef, metadata={"run_id": run_id})

    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict[str, Any]] = []

    for i, row in enumerate(chunks):
        text = (row.get("text") or "").strip()
        if not text:
            continue
        cid = row.get("cohort_id") or "unknown"
        ctype = row.get("chunk_type") or "unknown"
        chunk_id = f"{cid}:{ctype}:{i}"
        ids.append(chunk_id)
        documents.append(text)
        meta: dict[str, Any] = {
            "cohort_id": str(cid),
            "chunk_type": str(ctype),
            "source_url": str(row.get("source_url") or row.get("information_source_url") or ""),
            "information_source_url": str(row.get("information_source_url") or row.get("source_url") or ""),
        }
        if row.get("last_updated") is not None:
            meta["last_updated"] = str(row["last_updated"])
        metadatas.append(meta)

    if not ids:
        raise ValueError("No non-empty chunk texts to index")

    # Chroma add in one batch (small corpus)
    col.add(ids=ids, documents=documents, metadatas=metadatas)
    return col, len(ids)


def _try_relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def write_active_pointer(
    path: Path,
    *,
    project_root: Path,
    persist_directory: Path,
    collection_name: str,
    run_id: str,
    embedding_model: str,
    chunk_count: int,
    chunks_source: Path | str,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cs = Path(chunks_source)
    payload = {
        "persist_directory": _try_relative(persist_directory, project_root),
        "collection_name": collection_name,
        "run_id": run_id,
        "embedding_model": embedding_model,
        "chunk_count": chunk_count,
        "chunks_source": _try_relative(cs, project_root),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_active_pointer(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"No active index pointer at {path} — run Phase 2 first.")
    return json.loads(path.read_text(encoding="utf-8"))


def _resolve_under_root(path_str: str, root: Path) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p
    return (root / p).resolve()


def get_active_collection(pointer_path: Path | None = None) -> tuple[Collection, dict[str, Any]]:
    """
    Resolve `active.json` and return (Chroma collection, pointer dict) for Phase 3.
    """
    from .config import Phase2Settings

    settings = Phase2Settings.from_env()
    ptr_path = pointer_path or settings.active_pointer_path
    ptr = load_active_pointer(ptr_path)
    persist = _resolve_under_root(str(ptr["persist_directory"]), settings.project_root)
    name = ptr["collection_name"]
    model = ptr.get("embedding_model", settings.embedding_model)
    ef = _embedding_function(str(model))
    client = chromadb.PersistentClient(path=str(persist))
    col = client.get_collection(name=name, embedding_function=ef)
    return col, ptr
