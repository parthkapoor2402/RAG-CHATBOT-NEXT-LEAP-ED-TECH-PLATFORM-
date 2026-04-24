from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .chunks import write_course_chunks
from .cohorts import COHORTS
from .crawler import fetch_course_page
from .extractors import build_course_record


def _project_root() -> Path:
    # phases/phase1/pipeline.py -> repo root
    return Path(__file__).resolve().parents[2]


def run_phase1(
    *,
    raw_dir: Path | None = None,
    structured_dir: Path | None = None,
    wait_ms: int = 8000,
) -> list[dict]:
    root = _project_root()
    raw_dir = raw_dir or (root / "data" / "raw")
    structured_dir = structured_dir or (root / "data" / "structured")
    structured_dir.mkdir(parents=True, exist_ok=True)

    records: list[dict] = []
    errors: list[str] = []

    for c in COHORTS:
        try:
            html, text = fetch_course_page(c.url, raw_dir, wait_ms=wait_ms)
            rec = build_course_record(
                cohort_id=c.cohort_id,
                cohort_display_name=c.display_name,
                source_url=c.url,
                html=html,
                visible_text=text,
            )
            records.append(rec)
        except Exception as e:  # noqa: BLE001 - surface all crawl failures
            errors.append(f"{c.url}: {e!s}")

    if errors:
        raise RuntimeError("Phase 1 failed: " + "; ".join(errors))

    validate_records(records)

    out_path = structured_dir / "courses.json"
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "courses": records,
        "errors": [],
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    by_cohort = structured_dir / "by_cohort"
    by_cohort.mkdir(parents=True, exist_ok=True)
    index_entries = []
    for r in records:
        cid = r["cohort_id"]
        fp = by_cohort / f"{cid}.json"
        fp.write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
        index_entries.append({"cohort_id": cid, "source_url": r.get("source_url"), "file": fp.name})
    (by_cohort / "_index.json").write_text(
        json.dumps({"cohorts": index_entries, "generated_at": payload["generated_at"]}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    chunks_dir = root / "data" / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    # Same in-memory `records` as written to courses.json — chunks always match this run.
    write_course_chunks(records, chunks_dir / "course_chunks.jsonl")

    return records


def validate_records(records: list[dict]) -> None:
    """Minimal gates from architecture.md."""
    by_id = {r["cohort_id"]: r for r in records if "cohort_id" in r}
    required_ids = {c.cohort_id for c in COHORTS}
    missing = required_ids - set(by_id)
    if missing:
        raise ValueError(f"Missing cohort records: {missing}")
    for cid, r in by_id.items():
        if not r.get("course_name"):
            raise ValueError(f"{cid}: missing course_name")
        if not r.get("source_url"):
            raise ValueError(f"{cid}: missing source_url")
        excerpt = r.get("raw_text_excerpt") or ""
        has_signal = bool(
            r.get("description")
            or r.get("hours_total")
            or r.get("program_duration", {}).get("months")
            or r.get("price_info", {}).get("current_inr")
            or r.get("salary_stats", {}).get("average_range_lakhs_text")
            or len(excerpt) > 400
        )
        if not has_signal:
            raise ValueError(f"{cid}: no description/hours/duration/price/salary — page may not have rendered")
