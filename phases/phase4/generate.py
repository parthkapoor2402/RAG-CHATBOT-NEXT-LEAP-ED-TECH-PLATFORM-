from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from phases.phase3.types import RetrievedChunk

from .config import GroqSettings
from .groq_client import chat_completions, extract_message_text


@dataclass
class Citation:
    source_url: str
    cohort_id: str
    snippet: str


@dataclass
class GenerationResult:
    answer: str
    citations: list[Citation] = field(default_factory=list)
    skipped_llm: bool = False
    refusal_reason: str | None = None
    raw_model_text: str | None = None


def _truncate(s: str, max_len: int) -> str:
    s = s.strip()
    if len(s) <= max_len:
        return s
    return s[: max_len - 3] + "..."


def _build_context_blocks(chunks: list[RetrievedChunk], *, max_chars_per_chunk: int = 3500) -> str:
    parts: list[str] = []
    for i, c in enumerate(chunks, start=1):
        url = c.information_source_url or c.source_url
        header = f"### Source {i}\n- cohort_id: {c.cohort_id}\n- chunk_type: {c.chunk_type}\n- information_source_url: {url}\n\n"
        parts.append(header + _truncate(c.text, max_chars_per_chunk))
    return "\n\n".join(parts)


def _parse_json_response(text: str) -> dict[str, Any] | None:
    t = text.strip()
    # Strip optional markdown fence
    t = re.sub(r"^```(?:json)?\s*", "", t, flags=re.I)
    t = re.sub(r"\s*```\s*$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}\s*$", t)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                return None
    return None


def generate(
    user_query: str,
    chunks: list[RetrievedChunk],
    *,
    settings: GroqSettings | None = None,
    history: list[dict[str, str]] | None = None,
) -> GenerationResult:
    """
    Call Groq with strict instructions: only use provided sources; emit JSON
    with answer + citations (URLs must match provided sources).
    """
    if not chunks:
        return GenerationResult(
            answer="",
            citations=[],
            skipped_llm=True,
            refusal_reason="no_chunks",
        )

    cfg = settings or GroqSettings.from_env()
    context = _build_context_blocks(chunks)

    system = (
        "You are the NextLeap course-information assistant.\n"
        "Rules:\n"
        "- Answer ONLY using the provided CONTEXT blocks. Do not use outside knowledge.\n"
        "- If the answer is not contained in CONTEXT, say clearly that the materials do not contain that information.\n"
        "- For factual claims, cite using the URLs given in CONTEXT (information_source_url).\n"
        "- Reply with a single JSON object ONLY, no markdown fences, with keys:\n"
        '  "answer": string (plain text for the user),\n'
        '  "citations": array of { "source_url": string, "cohort_id": string, "snippet": string }\n'
        "- snippet must be a short verbatim quote from CONTEXT (max ~240 characters).\n"
        "- source_url in citations must exactly match one of the information_source_url values from CONTEXT.\n"
    )

    user = f"USER QUESTION:\n{user_query.strip()}\n\nCONTEXT:\n{context}"

    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    if history:
        for h in history[-8:]:
            role = h.get("role", "user")
            content = h.get("content", "")
            if role in ("user", "assistant") and content.strip():
                messages.append({"role": role, "content": content.strip()})
    messages.append({"role": "user", "content": user})

    raw = chat_completions(messages, cfg)
    text = extract_message_text(raw)

    parsed = _parse_json_response(text)
    if isinstance(parsed, dict) and "answer" in parsed:
        answer = str(parsed.get("answer") or "").strip()
        raw_cites = parsed.get("citations") or []
        citations: list[Citation] = []
        if isinstance(raw_cites, list):
            allowed_urls = {c.information_source_url or c.source_url for c in chunks}
            for item in raw_cites:
                if not isinstance(item, dict):
                    continue
                url = str(item.get("source_url") or "").strip()
                if url and url not in allowed_urls:
                    continue
                citations.append(
                    Citation(
                        source_url=url,
                        cohort_id=str(item.get("cohort_id") or ""),
                        snippet=_truncate(str(item.get("snippet") or ""), 280),
                    )
                )
        return GenerationResult(answer=answer, citations=citations, raw_model_text=text)

    # Fallback: model did not return valid JSON — do not invent; surface safe message
    return GenerationResult(
        answer=(
            "I could not format a grounded reply from the model output. "
            "Please try again or ask a more specific question about a NextLeap course."
        ),
        citations=[],
        raw_model_text=text,
    )
