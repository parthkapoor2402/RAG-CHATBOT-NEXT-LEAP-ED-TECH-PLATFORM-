from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from bs4 import BeautifulSoup

from .instructor_parse import build_instructor_payload


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())


def _first(rx: str, text: str, flags: int = re.I | re.M) -> str | None:
    m = re.search(rx, text, flags)
    return m.group(1).strip() if m and m.lastindex else (m.group(0).strip() if m else None)


def _section_after_heading(text: str, heading: str, max_len: int = 4000) -> str | None:
    """Return trimmed text after a line containing `heading` (case-insensitive)."""
    t = text or ""
    low = t.lower()
    h = heading.lower()
    idx = low.find(h)
    if idx < 0:
        return None
    rest = t[idx + len(heading) :]
    # stop at next all-caps short line or big gap - simple: take next max_len chars then trim paragraphs
    rest = rest[:max_len]
    rest = re.sub(r"\n{3,}", "\n\n", rest).strip()
    return rest or None


def _parse_inr_amount(s: str | None) -> int | None:
    if not s:
        return None
    digits = re.sub(r"[^\d]", "", s)
    return int(digits) if digits else None


def _extract_duration_from_timeline(visible_text: str) -> dict[str, Any]:
    """
    Primary duration from marketing copy next to timeline labels:
    - Fellowships: \"4 months Fellowship timeline\" (same line or split across lines)
    - GenAI / bootcamps: \"10 weeks Program timeline\"
    """
    t = visible_text or ""
    out: dict[str, Any] = {}

    m = re.search(
        r"(\d+)\s*months?\s*(?:\n\s*)?Fellowship\s+timeline",
        t,
        re.I,
    )
    if m:
        n = int(m.group(1))
        out["program_duration_months"] = n
        out["program_duration_text"] = f"{n} months"
        out["duration_timeline_context"] = "fellowship_timeline"
        return out

    m2 = re.search(
        r"(\d+)\s*weeks?\s*(?:\n\s*)?Program\s+timeline",
        t,
        re.I,
    )
    if m2:
        w = int(m2.group(1))
        out["program_duration_weeks"] = w
        out["program_duration_text"] = f"{w} weeks"
        out["duration_timeline_context"] = "program_timeline"
        out["program_duration_months_approx"] = max(1, int(round(w / 4.345)))
        return out

    return out


def _extract_hero_cohort_and_prices(visible_text: str) -> dict[str, Any]:
    """
    Cohort + start date + Cost + two rupee amounts from the hero (top of page),
    avoiding footer / duplicate ₹ pairs later in the document.
    Handles:
      Cohort 27 starts on\\nApr 4\\n...\\nCost\\n₹34,999\\n₹49,999
    """
    hero = (visible_text or "")[:16_000]
    out: dict[str, Any] = {}

    m_cohort = re.search(
        r"Cohort\s*#?\s*(\d+)\s+starts?\s+on\s*(?:\n\s*)+([^\n]+)",
        hero,
        re.I,
    )
    if m_cohort:
        out["cohort_number"] = m_cohort.group(1).strip()
        out["cohort_starts_on_text"] = _norm(m_cohort.group(2))
        anchor = m_cohort.start()
    else:
        anchor = 0

    chunk = hero[anchor : anchor + 2200]
    m_cost = re.search(
        r"Cost\s*(?:\n\s*)?₹\s*([\d,]+)\s*(?:\n\s*)?₹\s*([\d,]+)",
        chunk,
        re.I,
    )
    if m_cost:
        out["price_current_inr"] = _parse_inr_amount(m_cost.group(1))
        out["price_original_inr"] = _parse_inr_amount(m_cost.group(2))
        out["price_display_raw"] = f"₹{m_cost.group(1)} ₹{m_cost.group(2)}"
    else:
        m_cost2 = re.search(
            r"Cost\s*(?:\n\s*)?₹\s*([\d,]+)\s*(?:\n\s*)?₹\s*([\d,]+)",
            hero,
            re.I,
        )
        if m_cost2:
            out["price_current_inr"] = _parse_inr_amount(m_cost2.group(1))
            out["price_original_inr"] = _parse_inr_amount(m_cost2.group(2))
            out["price_display_raw"] = f"₹{m_cost2.group(1)} ₹{m_cost2.group(2)}"

    return out


def extract_from_html_meta(html: str, fallback_title: str) -> dict[str, Any]:
    soup = BeautifulSoup(html or "", "html.parser")
    title_tag = soup.find("title")
    title = _norm(title_tag.get_text()) if title_tag else fallback_title
    desc_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    description = _norm(desc_tag["content"]) if desc_tag and desc_tag.get("content") else ""
    og = soup.find("meta", property="og:description")
    if not description and og and og.get("content"):
        description = _norm(og["content"])
    return {"course_name": title, "description": description}


def extract_marketing_fields(visible_text: str) -> dict[str, Any]:
    """
    Pull high-signal strings the product team called out (hours, cohort, price,
    EMI, schedules, instructors block, salary stats). Heuristic on visible text.
    """
    t = visible_text or ""
    n = _norm(t.replace("\u00a0", " "))
    hero = t[:16_000]

    out: dict[str, Any] = {}

    # --- Duration from timeline labels (authoritative for fellowships / GenAI)
    dur_tl = _extract_duration_from_timeline(t)
    out.update({k: v for k, v in dur_tl.items() if v is not None})

    # --- Cohort + prices from hero only (avoids footer / duplicate rupee pairs)
    hero_fin = _extract_hero_cohort_and_prices(t)
    out.update({k: v for k, v in hero_fin.items() if v is not None})
    if not out.get("cohort_number"):
        cn = _first(r"Cohort\s*#?\s*(\d+)", hero)
        if cn:
            out["cohort_number"] = cn
    if not out.get("cohort_starts_on_text"):
        cs = _first(r"Cohort\s*#?\s*\d+\s+starts?\s+on\s*(?:\n\s*)+([^\n]+)", hero)
        if cs:
            out["cohort_starts_on_text"] = _norm(cs)
    if not out.get("price_current_inr"):
        m_prices = re.search(r"₹\s*([\d,]+)\s*₹\s*([\d,]+)", hero)
        if m_prices:
            out["price_current_inr"] = _parse_inr_amount(m_prices.group(1))
            out["price_original_inr"] = _parse_inr_amount(m_prices.group(2))
            out["price_display_raw"] = f"₹{m_prices.group(1)} ₹{m_prices.group(2)}"

    # --- Hours + live classes + duration (e.g. "100+ Hours Live Classes" ... "4 months" / "10 weeks")
    m_hours = re.search(
        r"(\d+\+?\s*Hours?\s*(?:of\s*)?(?:Live\s*)?[Cc]lass(?:es)?(?:\s+and\s+Projects)?)",
        t,
        re.I,
    )
    if m_hours:
        out["hours_live_classes_raw"] = _norm(m_hours.group(1))
    # Hero band: 100+ / 60+ / 50+ / 12+ Hours … Live Class(es) … N months or N weeks
    m_hero = re.search(
        r"((?:100\+|60\+|50\+|12\+)\s*Hours[\s\S]{0,220}?\bLive\s*[Cc]lass(?:es)?[\s\S]{0,140}?\b\d+\s*(?:months?|weeks?)\b)",
        t,
        re.I,
    )
    if m_hero:
        out["hours_live_classes_and_duration_line"] = _norm(re.sub(r"\s+", " ", m_hero.group(1)))

    combo_candidates = re.findall(
        r"(\d+\+?\s*Hours?[^\n]{0,120}?(?:Live\s*)?[Cc]lass(?:es)?[^\n]{0,120}?(?:\d+\s*(?:months?|weeks?)))",
        t,
        re.I,
    )
    if combo_candidates and "hours_live_classes_and_duration_line" not in out:
        def _score(s: str) -> tuple[int, int]:
            u = s.upper()
            bonus = 0
            if any(x in s for x in ("100", "60", "50", "12")) and "+" in s:
                bonus += 5
            if "LIVE" in u and "CLASS" in u:
                bonus += 3
            return (bonus, len(s))

        out["hours_live_classes_and_duration_line"] = _norm(max(combo_candidates, key=_score))

    if not out.get("program_duration_text"):
        m_months = re.search(r"(\d+)\s*months?\b", hero[:9000], re.I)
        if m_months:
            out["program_duration_months"] = int(m_months.group(1))
            out["program_duration_text"] = f"{m_months.group(1)} months"
            if not out.get("duration_timeline_context"):
                out["duration_timeline_context"] = "inferred_hero_months"

    # --- Fellowship / mentorship / placement one-liners (keep raw lines containing keywords)
    lines = [ln.strip() for ln in t.splitlines() if ln.strip()]
    key_lines = []
    for ln in lines:
        low = ln.lower()
        if any(
            k in low
            for k in (
                "fellowship",
                "mentorship",
                "placement",
                "experienced",
                "live classes",
                "timeline",
            )
        ) and len(ln) < 220:
            key_lines.append(ln)
    if key_lines:
        out["fellowship_mentorship_placement_highlights"] = list(dict.fromkeys(key_lines))[:12]

    if re.search(r"support\s+for\s+1\s*year", t, re.I):
        out["placement_support_duration_text"] = "Support for 1 year"
    elif re.search(r"1\s*year\s+placement", t, re.I):
        out["placement_support_duration_text"] = "1 Year Placement Support"

    m_emi = re.search(r"EMI\s+from\s*₹\s*([\d,]+)/\s*month", hero, re.I)
    if not m_emi:
        m_emi = re.search(r"₹\s*([\d,]+)/\s*month[^\n]*checkout", hero, re.I)
    if m_emi:
        out["emi_per_month_inr"] = _parse_inr_amount(m_emi.group(1))
        emi_line = next((ln for ln in lines if "emi" in ln.lower() and "₹" in ln), None)
        if emi_line:
            out["emi_note"] = emi_line

    inc_lines = []
    for ln in lines:
        low = ln.lower()
        if "price increase" in low or "price increases" in low:
            inc_lines.append(ln.strip())
    if not inc_lines:
        m_inc = re.search(
            r"(Price\s+increases?\s*(?:from|in)?[^\n]{0,120})",
            hero,
            re.I,
        )
        if m_inc:
            inc_lines.append(_norm(m_inc.group(1)))
    if inc_lines:
        out["price_increase_lines"] = inc_lines[:8]

    # --- Live class schedule (free text block)
    sched = _section_after_heading(t, "Live Class Schedule", max_len=6000)
    if sched:
        out["live_class_schedule_text"] = sched[:8000]

    # --- Instructors / concepts block (large slice so mentors list is not truncated)
    inst = _section_after_heading(t, "Learn Concepts From Our Instructors", max_len=50_000)
    if not inst:
        inst = _section_after_heading(t, "From Our Instructors", max_len=50_000)
    if inst:
        out["instructors_section_raw"] = inst[:55_000]

    # --- Placement / graduation project cut-off
    for ln in lines:
        low = ln.lower()
        if "cut-off" in low or "cutoff" in low or "graduation project" in low:
            if "partner" in low or "job" in low or "cut" in low:
                out["placement_graduation_project_cutoff_text"] = ln
                break

    # --- Salary stats (wording varies by cohort, e.g. "Average PM Salary" vs "Average Salary")
    m_avg = re.search(
        r"Average[^\n]{0,48}Salary[^\n]{0,40}([\d\-\s]+)\s*Lakhs?",
        t,
        re.I,
    )
    if m_avg:
        out["average_salary_range_lakhs_text"] = _norm(m_avg.group(1)) + " Lakhs"
    m_high = re.search(
        r"Highest\s+Salary[^\n]{0,72}([\d\s]+)\s*Lakhs?",
        t,
        re.I,
    )
    if m_high:
        out["highest_salary_lakhs_text"] = _norm(m_high.group(1)) + " Lakhs"

    # --- Raw capture for anything missed (bounded)
    out["page_text_excerpt"] = n[:25_000]

    return out


def build_course_record(
    *,
    cohort_id: str,
    cohort_display_name: str,
    source_url: str,
    html: str,
    visible_text: str,
) -> dict[str, Any]:
    meta = extract_from_html_meta(html, cohort_display_name)
    marketing = extract_marketing_fields(visible_text)
    excerpt = (marketing.pop("page_text_excerpt", None) or "")[:12_000]

    last_updated = datetime.now(timezone.utc).isoformat()

    inst_payload = build_instructor_payload(visible_text, marketing.get("instructors_section_raw"))
    combined_people = inst_payload["instructors_core"] + inst_payload["mentors"]
    instructors_bylines = [
        (p["name"] + (f" — {p['role']}" if p.get("role") else "")).strip() for p in combined_people
    ]

    record: dict[str, Any] = {
        "cohort_id": cohort_id,
        "cohort_name": cohort_display_name,
        "course_name": meta.get("course_name") or cohort_display_name,
        "description": meta.get("description") or "",
        "duration_weeks": None,
        "course_duration_text": marketing.get("program_duration_text"),
        "hours_total": marketing.get("hours_live_classes_raw"),
        "hours_live": marketing.get("hours_live_classes_raw"),
        "instructors": inst_payload["instructor_names_all"],
        "instructors_core": inst_payload["instructors_core"],
        "mentors": inst_payload["mentors"],
        "instructors_bylines": instructors_bylines,
        "instructors_count": len(combined_people),
        "curriculum": [],
        "features": marketing.get("fellowship_mentorship_placement_highlights") or [],
        "price_info": {
            "display_raw": marketing.get("price_display_raw"),
            "current_inr": marketing.get("price_current_inr"),
            "original_inr": marketing.get("price_original_inr"),
            "emi_per_month_inr": marketing.get("emi_per_month_inr"),
            "emi_note": marketing.get("emi_note"),
            "price_increase_lines": marketing.get("price_increase_lines"),
        },
        "cohort_launch": {
            "cohort_number": marketing.get("cohort_number"),
            "starts_on_text": marketing.get("cohort_starts_on_text"),
        },
        "program_duration": {
            "months": marketing.get("program_duration_months"),
            "weeks": marketing.get("program_duration_weeks"),
            "text": marketing.get("program_duration_text"),
            "timeline_context": marketing.get("duration_timeline_context"),
            "months_approx_from_weeks": marketing.get("program_duration_months_approx"),
        },
        "live_class_schedule_text": marketing.get("live_class_schedule_text"),
        "instructors_section_raw": marketing.get("instructors_section_raw"),
        "placement_graduation_project_cutoff_text": marketing.get("placement_graduation_project_cutoff_text"),
        "placement_support_duration_text": marketing.get("placement_support_duration_text"),
        "salary_stats": {
            "average_range_lakhs_text": marketing.get("average_salary_range_lakhs_text"),
            "highest_lakhs_text": marketing.get("highest_salary_lakhs_text"),
        },
        "hours_live_classes_and_duration_line": marketing.get("hours_live_classes_and_duration_line"),
        "marketing_details": marketing,
        "raw_text_excerpt": excerpt,
        "source_url": source_url,
        "last_updated": last_updated,
    }

    pw = marketing.get("program_duration_weeks")
    pm = record["program_duration"].get("months")
    if isinstance(pw, int):
        record["duration_weeks"] = pw
    elif isinstance(pm, int):
        record["duration_weeks"] = int(round(pm * 4.345))

    return record
