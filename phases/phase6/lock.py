"""Exclusive refresh lock for Phase 6 (cross-platform, stale-safe)."""

from __future__ import annotations

import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        try:
            out = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            ).stdout
        except (OSError, subprocess.TimeoutExpired):
            return True
        return str(pid) in (out or "")
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _lock_path(root: Path) -> Path:
    return root / "data" / ".phase6_refresh.lock"


@contextmanager
def phase6_refresh_lock(repo_root: Path):
    """
    Acquire an exclusive lock so only one Phase 6 run mutates ingest + index at a time.

    Uses ``O_CREAT | O_EXCL`` on a lock file plus PID ownership; stale locks from dead
    processes are removed.
    """
    root = repo_root.resolve()
    path = _lock_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)

    if path.is_file():
        raw = path.read_text(encoding="utf-8").strip()
        try:
            old = int(raw.split()[0])
        except ValueError:
            old = 0
        if old and _pid_alive(old):
            raise RuntimeError(f"Phase 6 refresh already in progress (pid {old}).")
        path.unlink(missing_ok=True)

    fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        os.write(fd, str(os.getpid()).encode("ascii"))
    finally:
        os.close(fd)

    try:
        yield
    finally:
        path.unlink(missing_ok=True)
