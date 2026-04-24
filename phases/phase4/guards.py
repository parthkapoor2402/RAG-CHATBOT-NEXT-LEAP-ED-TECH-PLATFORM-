from __future__ import annotations

import re

# Lightweight pre-LLM guard: obvious personal / off-topic patterns (not exhaustive).
_PII_PATTERNS = re.compile(
    r"\b("
    r"my\s+(ssn|social security|passport|bank account|credit card|debit card|pan card|aadhaar)|"
    r"what\s+is\s+my\s+(password|pin|salary|income|address|phone|email)|"
    r"(tell|give|send)\s+me\s+(your|their)\s+(password|otp|pin)|"
    r"hack|illegal|bomb|weapon"
    r")\b",
    re.I,
)


def is_out_of_scope_or_pii(message: str) -> bool:
    """True → do not call Groq; return policy refusal."""
    t = (message or "").strip()
    if len(t) < 3:
        return True
    return bool(_PII_PATTERNS.search(t))


REFUSAL_OUT_OF_SCOPE = (
    "I can only help with information from NextLeap’s published course materials "
    "(programs, cohorts, curriculum, and related details). I can’t answer that request."
)

REFUSAL_NO_CONTEXT = (
    "I don’t have matching information in the current course materials for that question. "
    "Try rephrasing, or ask about a specific NextLeap fellowship or bootcamp."
)
