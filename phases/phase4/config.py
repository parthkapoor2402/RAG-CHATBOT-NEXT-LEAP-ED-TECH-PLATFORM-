from __future__ import annotations

import os
from dataclasses import dataclass

from .env import dotenv_candidates, load_repo_dotenv


@dataclass(frozen=True)
class GroqSettings:
    api_key: str
    model: str
    base_url: str
    temperature: float
    max_tokens: int
    timeout_s: float

    @classmethod
    def from_env(cls) -> GroqSettings:
        dotenv_loaded = load_repo_dotenv()
        key = (os.environ.get("GROQ_API_KEY") or "").strip()
        if not key:
            root_env, p4_env = dotenv_candidates()
            lines = [
                "GROQ_API_KEY is missing or empty after loading environment.",
                f"Any dotenv file loaded: {dotenv_loaded}",
                "Checked (in order; later files override earlier for the same variable name):",
                f"  1. {root_env.resolve()} — exists={root_env.is_file()}",
                f"  2. {p4_env.resolve()} — exists={p4_env.is_file()}",
                "Fix: set GROQ_API_KEY=gsk_… in either file above (exact name; no spaces around '=').",
                "Then run from repo root: python scripts/rag_query.py \"…\"",
            ]
            raise RuntimeError("\n".join(lines))
        return cls(
            api_key=key,
            model=os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile").strip(),
            base_url=os.environ.get("GROQ_API_BASE", "https://api.groq.com/openai/v1").rstrip("/"),
            temperature=float(os.environ.get("GROQ_TEMPERATURE", "0.2")),
            max_tokens=int(os.environ.get("GROQ_MAX_TOKENS", "1024")),
            timeout_s=float(os.environ.get("GROQ_TIMEOUT_S", "60")),
        )
