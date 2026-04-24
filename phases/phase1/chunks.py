from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_course_chunks(records: list[dict], out_path: Path) -> None:
    """
    One JSONL line per RAG-oriented chunk.

    Each line includes `source_url` and `information_source_url` (same value): the
    canonical nextleap.app course page the text was derived from. Downstream
    retrieval / generation should surface this URL in user-facing answers.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []

    for r in records:
        cid = r.get("cohort_id")
        url = r.get("source_url")
        base_meta: dict[str, Any] = {
            "cohort_id": cid,
            "source_url": url,
            "information_source_url": url,
            "last_updated": r.get("last_updated"),
        }

        pd = r.get("program_duration") or {}
        cl = r.get("cohort_launch") or {}
        pi = r.get("price_info") or {}
        ss = r.get("salary_stats") or {}
        hero_hours = r.get("hours_live_classes_and_duration_line")
        hours_total = r.get("hours_total")
        if hero_hours and hours_total and str(hours_total) in str(hero_hours):
            hours_total = None
        overview_bits = [
            r.get("course_name"),
            r.get("cohort_name"),
            r.get("description"),
            hero_hours,
            hours_total,
            r.get("course_duration_text") or pd.get("text"),
            f"Cohort {cl.get('cohort_number')} starts {cl.get('starts_on_text')}" if cl.get("cohort_number") else None,
            pi.get("display_raw"),
            pi.get("emi_note"),
            " | ".join(pi.get("price_increase_lines") or []) or None,
            f"Average salary {ss.get('average_range_lakhs_text')}" if ss.get("average_range_lakhs_text") else None,
            f"Highest salary {ss.get('highest_lakhs_text')}" if ss.get("highest_lakhs_text") else None,
            r.get("placement_support_duration_text"),
            r.get("placement_graduation_project_cutoff_text"),
        ]
        ic = r.get("instructors_count")
        if isinstance(ic, int) and ic > 0:
            overview_bits.append(f"Instructors and mentors listed: {ic}")
        overview = " ".join(x for x in overview_bits if x)
        if overview.strip():
            row = {
                **base_meta,
                "chunk_type": "overview",
                "text": overview.strip()[:8000],
            }
            lines.append(json.dumps(row, ensure_ascii=False))

        inst = r.get("instructors_section_raw") or ""
        if inst.strip():
            row = {**base_meta, "chunk_type": "instructors", "text": inst.strip()[:32_000]}
            lines.append(json.dumps(row, ensure_ascii=False))

        core = r.get("instructors_core") or []
        men = r.get("mentors") or []
        if core or men:
            structured = {
                "cohort_id": cid,
                "instructors_core": core,
                "mentors": men,
            }
            row = {
                **base_meta,
                "chunk_type": "instructors_structured",
                "text": json.dumps(structured, ensure_ascii=False),
            }
            lines.append(json.dumps(row, ensure_ascii=False))

        sched = r.get("live_class_schedule_text") or ""
        if sched.strip():
            row = {**base_meta, "chunk_type": "schedule", "text": sched.strip()[:8000]}
            lines.append(json.dumps(row, ensure_ascii=False))

        ex = r.get("raw_text_excerpt") or ""
        if len(ex) > 500:
            row = {**base_meta, "chunk_type": "page_excerpt", "text": ex.strip()[:12000]}
            lines.append(json.dumps(row, ensure_ascii=False))

    out_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
