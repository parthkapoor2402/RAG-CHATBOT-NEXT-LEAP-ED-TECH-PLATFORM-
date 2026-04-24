"""Phase 6: Phase 1 ingest → Phase 2 re-index (single-flight lock)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from phases.phase1.pipeline import run_phase1
from phases.phase2.config import Phase2Settings
from phases.phase2.pipeline import Phase2Result, run_phase2

from .lock import phase6_refresh_lock


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


@dataclass
class Phase6Result:
    """Outcome of a full refresh (ingest + index swap)."""

    duration_s: float
    phase1_record_count: int
    phase2: Phase2Result
    log_path: Path | None


def _append_run_log(root: Path, payload: dict) -> Path | None:
    log_dir = root / "data" / "logs"
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        path = log_dir / "phase6_runs.jsonl"
        line = json.dumps(payload, ensure_ascii=False) + "\n"
        with path.open("a", encoding="utf-8") as f:
            f.write(line)
        return path
    except OSError:
        return None


def run_phase6(
    *,
    repo_root: Path | None = None,
    wait_ms: int = 8000,
    phase2_run_id: str | None = None,
    skip_lock: bool = False,
) -> Phase6Result:
    """
    Run Phase 1 then Phase 2. Phase 2 runs only if Phase 1 completes without error.

    If ``skip_lock`` is True (e.g. tests), the refresh lock is not acquired.
    """
    root = (repo_root or _project_root()).resolve()
    t0 = perf_counter()

    def _run() -> Phase6Result:
        records = run_phase1(wait_ms=wait_ms)
        cfg = Phase2Settings.from_env()
        p2 = run_phase2(settings=cfg, run_id=phase2_run_id)
        elapsed = perf_counter() - t0
        log_payload = {
            "ok": True,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "duration_s": round(elapsed, 3),
            "phase1_records": len(records),
            "phase2_run_id": p2.run_id,
            "phase2_collection": p2.collection_name,
            "phase2_chunks": p2.chunk_count,
        }
        log_path = _append_run_log(root, log_payload)
        return Phase6Result(
            duration_s=elapsed,
            phase1_record_count=len(records),
            phase2=p2,
            log_path=log_path,
        )

    if skip_lock:
        return _run()

    with phase6_refresh_lock(root):
        return _run()
