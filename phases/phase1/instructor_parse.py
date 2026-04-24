from __future__ import annotations

import re
from typing import Any

# Lines that start a UI / non-person block inside instructor areas
_BOILERPLATE_PREFIXES = (
    "get personalised feedback",
    "have more questions",
    "request a callback",
    "1 year placement",
    "mock interviews",
    "resume reviews",
    "interview with hiring",
    "your future job title",
    "average ",
    "highest salary",
    "success stories",
    "read all success",
    "clear the cut-off",
    "every saturday",
    "every sunday",
    "learn concepts from our instructors",
    "mentor session",
    "case hours",
    "daily",
    "product challenge",
    "design challenge",
    "data challenge",
    "self paced",
    "tools you will learn",
    "program timeline",
    "frequently asked questions",
    "still have questions",
    "view portfolio",
    "read on linkedin",
)


def _looks_like_person_name(line: str) -> bool:
    s = line.strip()
    if not (4 <= len(s) <= 72):
        return False
    low = s.lower()
    if any(low.startswith(p) for p in _BOILERPLATE_PREFIXES):
        return False
    if "@" in s or "http" in low:
        return False
    # Role-heavy lines (not people's names)
    role_markers = (
        "manager",
        "director",
        "lead ",
        "engineer",
        "analyst",
        "designer",
        "founder",
        "consultant",
        "head of",
        "head ",
        "senior ",
        "principal",
        "staff ",
        "associate ",
        "product @",
        " @",
        "ex-",
        "ex ",
        "previously",
        "building ",
        "consumer ",
        "previously @",
        "live classes",
        "fellowship",
        "placement",
        "mentorship",
    )
    if any(m in low for m in role_markers):
        return False
    parts = s.split()
    if len(parts) < 2:
        return False
    # Mostly alphabetic words (allow hyphen apostrophe)
    if not all(re.match(r"^[A-Za-z][A-Za-z'.-]*$", p) for p in parts):
        return False
    caps = sum(1 for p in parts if p[:1].isupper())
    return caps >= max(1, len(parts) - 1)


def split_instructor_sections(full_text: str) -> tuple[str, str]:
    """
    Core instructors: after 'Learn Concepts From Our Instructors' until mentors header.
    Mentors: after 'Get Personalised Feedback from Mentors' until FAQ-style break.
    """
    t = full_text or ""
    low = t.lower()
    h_inst = "learn concepts from our instructors"
    # UX/PM/DA/BA use "Personalised"; GenAI bootcamp uses "Guidance"
    h_ment_variants = (
        "get personalised feedback from mentors",
        "get guidance from our mentors",
    )
    h_stop = "have more questions or need more information"

    i0 = low.find(h_inst)
    i1 = -1
    h_ment_matched = ""
    for hv in h_ment_variants:
        pos = low.find(hv)
        if pos >= 0 and (i1 < 0 or pos < i1):
            i1 = pos
            h_ment_matched = hv
    i2 = low.find(h_stop)

    core = ""
    mentors = ""
    if i0 >= 0:
        start = i0 + len(h_inst)
        end = i1 if i1 > start else (i2 if i2 > start else len(t))
        core = t[start:end].strip()
    if i1 >= 0 and h_ment_matched:
        start = i1 + len(h_ment_matched)
        end = i2 if i2 > start else len(t)
        mentors = t[start:end].strip()

    return core, mentors


def pair_instructors(block: str) -> list[dict[str, Any]]:
    """Parse alternating name / title / optional Previously @ line."""
    lines = [ln.strip() for ln in (block or "").splitlines() if ln.strip()]
    out: list[dict[str, Any]] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        low = ln.lower()
        if any(low.startswith(p) for p in _BOILERPLATE_PREFIXES):
            i += 1
            continue
        if not _looks_like_person_name(ln):
            i += 1
            continue

        name = ln
        role = ""
        affiliation = ""
        j = i + 1
        if j < len(lines):
            nxt = lines[j]
            nlow = nxt.lower()
            if not _looks_like_person_name(nxt) and not any(nlow.startswith(p) for p in _BOILERPLATE_PREFIXES):
                role = nxt
                j += 1
        if j < len(lines) and lines[j].lower().startswith("previously"):
            affiliation = lines[j]
            j += 1

        out.append({"name": name, "role": role, "affiliation": affiliation or None})
        i = j

    return out


def build_instructor_payload(visible_text: str, instructors_section_raw: str | None) -> dict[str, Any]:
    """Structured instructors + mentors; uses full page text for section split if raw is truncated."""
    src = instructors_section_raw or visible_text or ""
    core_block, mentors_block = split_instructor_sections(visible_text or "")
    if not core_block and src:
        core_block, mentors_block = split_instructor_sections(src)

    core_people = pair_instructors(core_block)
    mentor_people = pair_instructors(mentors_block)

    all_names = [p["name"] for p in core_people + mentor_people]
    return {
        "instructors_core": core_people,
        "mentors": mentor_people,
        "instructor_names_all": list(dict.fromkeys(all_names)),
    }
