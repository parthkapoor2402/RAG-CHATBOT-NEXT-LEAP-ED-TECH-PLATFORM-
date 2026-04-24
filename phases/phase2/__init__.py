"""
Phase 2: embed Phase 1 chunks into a local Chroma vector store with versioned
collections and an `active.json` pointer (swap-friendly for Phase 6).
"""

from .chroma_store import get_active_collection, load_active_pointer
from .config import Phase2Settings
from .pipeline import Phase2Result, run_phase2

__all__ = [
    "Phase2Result",
    "Phase2Settings",
    "get_active_collection",
    "load_active_pointer",
    "run_phase2",
]
