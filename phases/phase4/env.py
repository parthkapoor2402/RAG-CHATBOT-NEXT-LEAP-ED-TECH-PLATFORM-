from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def dotenv_candidates() -> tuple[Path, Path]:
    """Preferred order: repo root, then `phases/phase4/.env` (later file wins on duplicate keys)."""
    root = _project_root()
    return (root / ".env", root / "phases" / "phase4" / ".env")


def _load_dotenv_fallback() -> bool:
    """If `backend.env_load` is not importable, load the two usual `.env` paths only."""
    loaded_any = False
    for env_path in dotenv_candidates():
        if env_path.is_file():
            load_dotenv(env_path, override=True)
            loaded_any = True
    if not (os.environ.get("GROQ_API_KEY") or "").strip():
        for alt in ("GROK_API_KEY", "GROQ_APIKEY", "GROQ_KEY", "GROQ_SECRET"):
            v = (os.environ.get(alt) or "").strip()
            if v:
                os.environ["GROQ_API_KEY"] = v
                break
    return loaded_any


def load_repo_dotenv() -> bool:
    """
    Prefer ``backend.env_load.bootstrap_dotenv()`` (multiple paths + cwd walk + key aliases).
    Falls back to repo root + ``phases/phase4/.env`` only if ``backend`` is not on ``PYTHONPATH``.
    """
    try:
        from backend.env_load import bootstrap_dotenv

        return bootstrap_dotenv()
    except ImportError:
        return _load_dotenv_fallback()


def repo_dotenv_path() -> Path:
    """Primary conventional location (root `.env`)."""
    return dotenv_candidates()[0]
