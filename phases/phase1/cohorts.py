from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CohortTarget:
    cohort_id: str
    cohort_slug: str
    display_name: str
    url: str


COHORTS: list[CohortTarget] = [
    CohortTarget(
        cohort_id="product-management",
        cohort_slug="product-management-course",
        display_name="Product Manager Fellowship",
        url="https://nextleap.app/course/product-management-course",
    ),
    CohortTarget(
        cohort_id="ui-ux-design",
        cohort_slug="ui-ux-design-course",
        display_name="Product Designer Fellowship",
        url="https://nextleap.app/course/ui-ux-design-course",
    ),
    CohortTarget(
        cohort_id="data-analyst",
        cohort_slug="data-analyst-course",
        display_name="Data Analyst Fellowship",
        url="https://nextleap.app/course/data-analyst-course",
    ),
    CohortTarget(
        cohort_id="business-analyst",
        cohort_slug="business-analyst-course",
        display_name="Business Analyst Fellowship",
        url="https://nextleap.app/course/business-analyst-course",
    ),
    CohortTarget(
        cohort_id="genai-bootcamp",
        cohort_slug="generative-ai-course",
        display_name="Applied Generative AI Bootcamp",
        url="https://nextleap.app/course/generative-ai-course",
    ),
]

DISCOVERY_URLS = [
    "https://nextleap.app/courses",
]
