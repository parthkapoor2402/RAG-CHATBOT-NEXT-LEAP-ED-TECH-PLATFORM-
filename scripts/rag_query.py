"""One-shot RAG: Phase 3 retrieve + Phase 4 Groq. Loads `.env` from repo root and/or `phases/phase4/.env`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.env_load import bootstrap_dotenv  # noqa: E402

bootstrap_dotenv()

from phases.phase3 import retrieve  # noqa: E402
from phases.phase4 import answer_with_rag  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    p = argparse.ArgumentParser(description="Run Phase 3 + 4 RAG (Groq) against the active Chroma index")
    p.add_argument("question", nargs="?", default="How long is the Product Management fellowship?")
    p.add_argument("--cohort-id", type=str, default=None, help="Filter retrieval to one cohort_id")
    p.add_argument("--top-k", type=int, default=None)
    p.add_argument("--json", action="store_true", help="Print JSON payload only")
    p.add_argument(
        "--retrieve-only",
        action="store_true",
        help="Run Phase 3 only (no Groq); prints chunk previews for debugging",
    )
    args = p.parse_args()

    if args.retrieve_only:
        chunks = retrieve(args.question, top_k=args.top_k or 5, cohort_id=args.cohort_id)
        out = [
            {
                "cohort_id": c.cohort_id,
                "chunk_type": c.chunk_type,
                "score": c.score,
                "distance": c.distance,
                "source_url": c.source_url,
                "text_preview": (c.text[:400] + "…") if len(c.text) > 400 else c.text,
            }
            for c in chunks
        ]
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return

    res = answer_with_rag(args.question, top_k=args.top_k, cohort_id=args.cohort_id)
    payload = {
        "answer": res.answer,
        "citations": [
            {"source_url": c.source_url, "cohort_id": c.cohort_id, "snippet": c.snippet} for c in res.citations
        ],
        "skipped_llm": res.skipped_llm,
        "refusal_reason": res.refusal_reason,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return

    print(res.answer)
    if res.citations:
        print("\n--- Citations ---")
        for c in res.citations:
            sn = c.snippet if len(c.snippet) <= 220 else c.snippet[:220] + "…"
            print(f"- [{c.cohort_id}] {c.source_url}\n  {sn}")


if __name__ == "__main__":
    main()
