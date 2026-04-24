"""
Load Groq / app secrets from `.env` files reliably (uvicorn cwd, multiple paths).

Call `bootstrap_dotenv()` at process start and before `/api/health` so edits to `.env`
are picked up without guessing which working directory started the server.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


def _repo_root() -> Path:
    """`backend/env_load.py` -> parent is `backend/`, parent.parent is repo root."""
    return Path(__file__).resolve().parent.parent


def apply_groq_key_aliases() -> None:
    """If ``GROQ_API_KEY`` is empty, copy from common alternate names (typos / older docs)."""
    if (os.environ.get("GROQ_API_KEY") or "").strip():
        return
    for alt in ("GROK_API_KEY", "GROQ_APIKEY", "GROQ_KEY", "GROQ_SECRET"):
        v = (os.environ.get(alt) or "").strip()
        if v:
            os.environ["GROQ_API_KEY"] = v
            return


def _candidate_env_files() -> list[Path]:
    root = _repo_root()
    paths: list[Path] = [
        root / ".env",
        root / "phases" / "phase4" / ".env",
        root / "backend" / ".env",
    ]
    # Also search upward from cwd (e.g. `uvicorn` started from `frontend/`).
    d = Path.cwd().resolve()
    for _ in range(8):
        paths.append(d / ".env")
        if d.parent == d:
            break
        d = d.parent
    return paths


def bootstrap_dotenv() -> bool:
    """
    Load the first existing `.env` files found (deduped by resolved path), in order.
    Later files override earlier ones for duplicate keys.

    Normalizes alternate env var names into ``GROQ_API_KEY``.
    """
    seen: set[str] = set()
    loaded = False
    for raw in _candidate_env_files():
        p = raw.resolve()
        if not raw.is_file():
            continue
        key = str(p)
        if key in seen:
            continue
        seen.add(key)
        load_dotenv(raw, override=True)
        loaded = True

    apply_groq_key_aliases()
    return loaded


def groq_key_configured() -> bool:
    bootstrap_dotenv()
    return bool((os.environ.get("GROQ_API_KEY") or "").strip())
