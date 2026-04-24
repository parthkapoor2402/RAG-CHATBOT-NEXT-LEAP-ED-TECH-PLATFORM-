"""Ground truth for Product Management cohort from Phase 1 structured JSON."""

from __future__ import annotations

import json
from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_product_management_facts() -> dict:
    """Raises FileNotFoundError if Phase 1 output is missing."""
    p = project_root() / "data" / "structured" / "by_cohort" / "product-management.json"
    if not p.is_file():
        raise FileNotFoundError(f"Run Phase 1 first; missing {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def pm_course_url() -> str:
    return "https://nextleap.app/course/product-management-course"


def pm_current_price_inr() -> int:
    rec = load_product_management_facts()
    pi = rec.get("price_info") or {}
    v = pi.get("current_inr")
    if v is None:
        v = (rec.get("marketing_details") or {}).get("price_current_inr")
    if v is None:
        raise ValueError("No current_inr in product-management.json")
    return int(v)


def price_mentioned_in_text(text: str, inr: int) -> bool:
    """True if common human/model spellings of the INR amount appear."""
    t = text.replace("₹", "").replace("Rs.", "").replace("INR", "")
    if str(inr) in t.replace(",", "").replace(" ", ""):
        return True
    formatted = f"{inr:,}"
    if formatted in t:
        return True
    # e.g. 37,999 with thin space
    parts = f"{inr:,}".split(",")
    if len(parts) == 2 and parts[0] in t and parts[1] in t:
        return True
    return False
