from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_chunks_jsonl(path: Path) -> list[dict[str, Any]]:
    """Load Phase 1 JSONL chunk lines; skip empty lines."""
    if not path.is_file():
        raise FileNotFoundError(f"Chunks file not found: {path}")
    rows: list[dict[str, Any]] = []
    text = path.read_text(encoding="utf-8")
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows
