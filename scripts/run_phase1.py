"""Run Phase 1 crawl + extract for all cohort course URLs. Execute from repo root."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from phases.phase1.pipeline import run_phase1  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description="NextLeap Phase 1 — crawl course pages and write data/structured/courses.json")
    p.add_argument("--wait-ms", type=int, default=8000, help="Extra wait after domcontentloaded for SPA (default 8000)")
    args = p.parse_args()

    recs = run_phase1(wait_ms=args.wait_ms)
    print(f"Wrote {len(recs)} course records to data/structured/courses.json")


if __name__ == "__main__":
    main()
