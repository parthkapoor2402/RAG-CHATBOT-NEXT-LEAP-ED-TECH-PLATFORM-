from __future__ import annotations

import json
from pathlib import Path

from backend.courses_catalog import read_courses_catalog_meta


def test_read_courses_catalog_meta_missing(tmp_path: Path) -> None:
    ok, gen, latest = read_courses_catalog_meta(tmp_path / "nope.json")
    assert ok is False
    assert gen is None
    assert latest is None


def test_read_courses_catalog_meta_parses(tmp_path: Path) -> None:
    p = tmp_path / "courses.json"
    payload = {
        "generated_at": "2026-04-24T12:00:00+00:00",
        "courses": [
            {"cohort_id": "a", "last_updated": "2026-04-24T10:00:00+00:00"},
            {"cohort_id": "b", "last_updated": "2026-04-24T11:30:00+00:00"},
        ],
    }
    p.write_text(json.dumps(payload), encoding="utf-8")
    ok, gen, latest = read_courses_catalog_meta(p)
    assert ok is True
    assert gen == "2026-04-24T12:00:00+00:00"
    assert latest == "2026-04-24T11:30:00+00:00"
