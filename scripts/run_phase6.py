"""Phase 6 — crawl (Phase 1) then re-embed + swap active index (Phase 2). Run from repo root."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from phases.phase6.orchestrator import run_phase6  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(
        description="NextLeap Phase 6 — Phase 1 ingest then Phase 2 re-index (exclusive lock)",
    )
    p.add_argument("--wait-ms", type=int, default=8000, help="Playwright extra wait per page (default 8000)")
    p.add_argument(
        "--run-id",
        type=str,
        default=None,
        help="Optional fixed Phase 2 collection run id (default: UTC timestamp)",
    )
    args = p.parse_args()

    res = run_phase6(wait_ms=args.wait_ms, phase2_run_id=args.run_id)
    print(
        f"Phase 6 done in {res.duration_s:.1f}s — {res.phase1_record_count} courses, "
        f"index {res.phase2.collection_name!r} ({res.phase2.chunk_count} chunks).\n"
        f"Active pointer: {res.phase2.active_pointer_path}"
    )
    if res.log_path:
        print(f"Run log appended: {res.log_path}")


if __name__ == "__main__":
    main()
