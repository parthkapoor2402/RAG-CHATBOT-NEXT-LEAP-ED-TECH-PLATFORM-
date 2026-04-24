# Phase 2 — Embeddings and vector store

## Goal

Turn Phase 1 `data/chunks/course_chunks.jsonl` into a **local Chroma** index. Default embeddings use Chroma’s **ONNX MiniLM** (`all-MiniLM-L6-v2` space, `onnxruntime` only — no PyTorch), matching the architecture’s “open-source embedding” option. You can switch to **sentence-transformers** by setting `NEXTLEAP_EMBEDDING_MODEL` to a HuggingFace model id and installing that package.

## Prerequisites

- Phase 1 chunks present (`python scripts/run_phase1.py` or existing `course_chunks.jsonl`).
- Same Python venv as Phase 1; install deps:

```powershell
pip install -r requirements.txt
```

The first run downloads the ONNX bundle (~80MB) into Chroma’s cache under your user profile.

## Run

From repo root:

```powershell
python scripts/run_phase2.py
```

Optional:

```powershell
python scripts/run_phase2.py --chunks path\to\other.jsonl
python scripts/run_phase2.py --run-id 20260425_manual
```

## Environment overrides

| Variable | Purpose |
|----------|---------|
| `NEXTLEAP_CHUNKS_JSONL` | Default chunks file path |
| `NEXTLEAP_CHROMA_DIR` | Chroma persist directory (default `data/embeddings/chroma_db`) |
| `NEXTLEAP_ACTIVE_INDEX` | Pointer file (default `data/embeddings/active.json`) |
| `NEXTLEAP_EMBEDDING_MODEL` | `onnx-minilm-l6-v2` (default) or any **sentence-transformers** HuggingFace id if you install `sentence-transformers` |

## Outputs

| Path | Purpose |
|------|---------|
| `data/embeddings/chroma_db/` | Chroma SQLite + index files (gitignored) |
| `data/embeddings/active.json` | **Active** collection name, `run_id`, model, paths — Phase 3 reads this |

Each index run creates a **new** collection `nl_courses_<run_id>` then updates `active.json` (swap pattern for Phase 6). Older collections remain in `chroma_db` until you delete them manually for disk hygiene.

## API for Phase 3

```python
from phases.phase2 import get_active_collection

col, pointer = get_active_collection()
results = col.query(query_texts=["What is the PM fellowship duration?"], n_results=5)
```

Use `results["documents"]`, `results["metadatas"]`, `results["distances"]` (or ids) as retrieval evidence.

## Next: Phase 3 & 4

- **Phase 3:** `from phases.phase3 import retrieve` — see `architecture/architecture.md` §3.1.
- **Phase 4 + Groq:** `from phases.phase4 import answer_with_rag` — set `GROQ_API_KEY` in `.env`, then run `python scripts/rag_query.py "your question"` (or `--retrieve-only` to debug retrieval without calling Groq).
