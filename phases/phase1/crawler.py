from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright


def _safe_filename(url: str) -> str:
    slug = re.sub(r"^https?://", "", url)
    slug = re.sub(r"[^\w.\-]+", "_", slug).strip("_")
    return slug[:120] or "page"


def fetch_course_page(
    url: str,
    raw_dir: Path,
    *,
    wait_ms: int = 8000,
    timeout_ms: int = 60000,
) -> tuple[str, str]:
    """
    Load URL in headless Chromium; return (html, visible_inner_text).
    Saves HTML snapshot under raw_dir for debugging.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = _safe_filename(url)
    html_path = raw_dir / f"{base}_{stamp}.html"
    text_path = raw_dir / f"{base}_{stamp}.txt"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 2000},
            )
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.wait_for_timeout(wait_ms)
            html = page.content()
            inner = page.evaluate("() => document.body && document.body.innerText ? document.body.innerText : ''")
        finally:
            browser.close()

    html_path.write_text(html, encoding="utf-8")
    text_path.write_text(inner or "", encoding="utf-8")
    return html, inner or ""
