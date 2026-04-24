from __future__ import annotations

from typing import Any

import httpx

from .config import GroqSettings


def chat_completions(
    messages: list[dict[str, str]],
    settings: GroqSettings,
) -> dict[str, Any]:
    """OpenAI-compatible chat completions on Groq."""
    url = f"{settings.base_url}/chat/completions"
    payload: dict[str, Any] = {
        "model": settings.model,
        "messages": messages,
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {settings.api_key}",
        "Content-Type": "application/json",
    }
    with httpx.Client(timeout=settings.timeout_s) as client:
        r = client.post(url, json=payload, headers=headers)
    if r.status_code >= 400:
        raise RuntimeError(f"Groq API error {r.status_code}: {r.text[:500]}")
    return r.json()


def extract_message_text(response: dict[str, Any]) -> str:
    choices = response.get("choices") or []
    if not choices:
        return ""
    msg = choices[0].get("message") or {}
    return (msg.get("content") or "").strip()
