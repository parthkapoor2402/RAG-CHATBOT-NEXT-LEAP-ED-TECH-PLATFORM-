"""Read catalog freshness from ``data/structured/courses.json`` (Phase 1 output)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


def _parse_iso(s: str) -> datetime | None:
    t = s.strip()
    if not t:
        return None
    try:
        return datetime.fromisoformat(t.replace("Z", "+00:00"))
    except ValueError:
        return None


def read_courses_catalog_meta(structured_path: Path) -> tuple[bool, str | None, str | None]:
    """
    Return ``(file_ok, generated_at, latest_course_last_updated)``.

    ``generated_at`` is the bundle timestamp written when Phase 1 finishes.
    ``latest_course_last_updated`` is the max of per-course ``last_updated`` fields when present.
    """
    if not structured_path.is_file():
        return False, None, None
    try:
        raw = structured_path.read_text(encoding="utf-8")
        data: dict[str, Any] = json.loads(raw)
    except (OSError, UnicodeError, json.JSONDecodeError):
        return False, None, None

    gen = data.get("generated_at")
    generated_at = gen.strip() if isinstance(gen, str) and gen.strip() else None

    latest: datetime | None = None
    courses = data.get("courses")
    if isinstance(courses, list):
        for c in courses:
            if not isinstance(c, dict):
                continue
            lu = c.get("last_updated")
            if not isinstance(lu, str) or not lu.strip():
                continue
            dt = _parse_iso(lu)
            if dt is not None and (latest is None or dt > latest):
                latest = dt

    latest_s = latest.isoformat() if latest is not None else None
    return True, generated_at, latest_s
