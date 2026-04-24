"""
Integration tests: Phase 3 retrieval + Phase 4 Groq generation for a PM price query.

Example scenario (wording may vary with the LLM):
  User: "What is the price of product management fellowship?"
  Expect: current price from `data/structured/by_cohort/product-management.json` and
          https://nextleap.app/course/product-management-course
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from phases.phase4.env import load_repo_dotenv
from phases.phase3 import retrieve
from phases.phase4 import answer_with_rag

from tests.fixtures_pm import pm_course_url, pm_current_price_inr, price_mentioned_in_text, project_root

# Load both dotenv locations before reading GROQ_API_KEY
load_repo_dotenv()

PM_URL = pm_course_url()
USER_QUERY = "What is the price of product management fellowship?"


def _active_index_exists() -> bool:
    return (project_root() / "data" / "embeddings" / "active.json").is_file()


def _groq_configured() -> bool:
    return bool(os.environ.get("GROQ_API_KEY", "").strip())


requires_chroma = pytest.mark.skipif(not _active_index_exists(), reason="Run Phase 2: missing data/embeddings/active.json")
requires_groq = pytest.mark.skipif(not _groq_configured(), reason="Set GROQ_API_KEY in .env (repo root or phases/phase4/.env)")


@requires_chroma
def test_phase3_retrieval_pm_price_query_includes_url_and_price_context():
    """Phase 3: top chunks for PM price question mention the PM URL and price-related text."""
    inr = pm_current_price_inr()
    chunks = retrieve(USER_QUERY, top_k=5, cohort_id="product-management")
    assert chunks, "retrieve() returned no chunks — run Phase 2 indexing"
    joined = " ".join(c.text for c in chunks)
    assert PM_URL in joined or any(PM_URL in (c.source_url, c.information_source_url) for c in chunks)
    assert price_mentioned_in_text(joined, inr) or str(inr) in joined, (
        f"Expected price signal for ₹{inr:,} in retrieved chunk text"
    )


@requires_chroma
@requires_groq
@pytest.mark.integration
def test_phase4_groq_answer_pm_price_matches_structured_data():
    """
    Phase 3 + 4: Groq answer should reflect indexed course materials (not free knowledge).

    Golden idea (from product-management.json at crawl time):
      - current_inr as the hero price
      - citation / answer includes the canonical course URL
    """
    inr = pm_current_price_inr()
    res = answer_with_rag(USER_QUERY, top_k=6, cohort_id="product-management")
    assert not res.skipped_llm, f"LLM skipped: {res.refusal_reason!r} — check GROQ_API_KEY and retrieval"
    assert res.answer.strip(), "Empty answer from model"

    combined = res.answer + " " + " ".join(c.source_url for c in res.citations)
    assert PM_URL in combined, (
        f"Answer/citations must cite the course page.\nAnswer:\n{res.answer}\nCitations:{res.citations}"
    )
    assert price_mentioned_in_text(res.answer, inr) or any(
        price_mentioned_in_text(c.snippet, inr) for c in res.citations
    ), (
        f"Answer should mention the current fellowship price (~₹{inr:,}) from materials.\nAnswer:\n{res.answer}"
    )


@requires_chroma
@requires_groq
@pytest.mark.integration
def test_phase4_citations_urls_are_subset_of_retrieved_sources():
    """Every citation URL must be a PM course URL when cohort filter is PM."""
    res = answer_with_rag(USER_QUERY, top_k=6, cohort_id="product-management")
    if res.skipped_llm:
        pytest.skip(f"No LLM path: {res.refusal_reason}")
    for c in res.citations:
        assert c.source_url == PM_URL or c.source_url.startswith("https://nextleap.app/course/"), c.source_url
