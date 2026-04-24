"""Unit tests for Phase 4 generation (mocked Groq — no API key, no network)."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from phases.phase3.types import RetrievedChunk
from phases.phase4.config import GroqSettings
from phases.phase4.generate import generate


def _fake_chunks() -> list[RetrievedChunk]:
    text = (
        "Cost ₹37,999 ₹49,999 EMI from ₹1,577/month. "
        "Cohort 49 starts May 2. Product Manager Fellowship."
    )
    return [
        RetrievedChunk(
            text=text,
            source_url="https://nextleap.app/course/product-management-course",
            information_source_url="https://nextleap.app/course/product-management-course",
            cohort_id="product-management",
            chunk_type="overview",
            score=0.9,
            distance=0.1,
        )
    ]


def test_generate_parses_json_citations_and_strips_unknown_urls():
    fake_response = {
        "choices": [
            {
                "message": {
                    "content": """{
  "answer": "The listed cost is ₹37,999 (discounted from ₹49,999).",
  "citations": [
    {
      "source_url": "https://nextleap.app/course/product-management-course",
      "cohort_id": "product-management",
      "snippet": "Cost ₹37,999 ₹49,999"
    },
    {
      "source_url": "https://evil.example/phishing",
      "cohort_id": "product-management",
      "snippet": "should be dropped"
    }
  ]
}"""
                }
            }
        ]
    }
    settings = GroqSettings(
        api_key="x",
        model="test",
        base_url="https://example.com",
        temperature=0.0,
        max_tokens=100,
        timeout_s=5.0,
    )
    with patch("phases.phase4.generate.chat_completions", return_value=fake_response):
        out = generate("What is the price?", _fake_chunks(), settings=settings)
    assert "37,999" in out.answer or "37999" in out.answer.replace(",", "")
    assert len(out.citations) == 1
    assert out.citations[0].source_url == "https://nextleap.app/course/product-management-course"
