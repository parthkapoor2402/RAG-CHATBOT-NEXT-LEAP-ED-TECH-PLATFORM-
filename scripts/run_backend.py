"""Run Phase 5 API: uvicorn backend.main:app — from repo root."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="127.0.0.1",
        port=int(__import__("os").environ.get("PORT", "8000")),
        reload=True,
        reload_dirs=[str(ROOT / "backend"), str(ROOT / "phases")],
    )


if __name__ == "__main__":
    main()
