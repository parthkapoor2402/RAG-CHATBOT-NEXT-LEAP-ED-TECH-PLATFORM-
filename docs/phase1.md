# Phase 1 — Data ingestion

## Prerequisites

- Python 3.11+ recommended
- Network access to https://nextleap.app/

## Setup

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium
```

## Run

```powershell
python scripts/run_phase1.py
```

Then embed chunks for retrieval (Phase 2): `python scripts/run_phase2.py` — see `docs/phase2.md`.

If the SPA loads slowly, increase the wait:

```powershell
python scripts/run_phase1.py --wait-ms 12000
```

## Outputs

| Path | Purpose |
|------|---------|
| `data/raw/*.html` | Latest HTML snapshot per URL (timestamped) |
| `data/raw/*.txt` | Same fetch: `body.innerText` for debugging |
| `data/structured/courses.json` | **All five cohorts** in one array under `courses` |
| `data/structured/by_cohort/*.json` | **One file per cohort** (`product-management.json`, `ui-ux-design.json`, …) plus `_index.json` |
| `data/chunks/course_chunks.jsonl` | RAG chunks: `overview`, `instructors`, `instructors_structured`, `schedule`, `page_excerpt` |

### Citations (source URL)

Every course record and every JSONL chunk includes **`source_url`**: the exact `https://nextleap.app/course/...` page that was crawled. Chunks also set **`information_source_url`** to the same value for retrieval layers that expect an explicit citation field. **Phase 5 generation** should attach the URL(s) from the retrieved chunk metadata to each answer so users always see where the information came from.

### `courses.json` vs `course_chunks.jsonl`

On a normal **`python scripts/run_phase1.py`** run, both files are produced from the **same in-memory list** in one pass: `courses.json` is written first, then `course_chunks.jsonl`. They therefore **match that run**. If you edit `courses.json` by hand and do **not** re-run Phase 1 (or regenerate chunks), the JSONL can become **stale** until you crawl again.

### Duration and pricing

- **Duration:** Parsed from **`N months Fellowship timeline`** (fellowships) or **`N weeks Program timeline`** (GenAI). Exposed as `program_duration` (`months`, `weeks`, `text`, `timeline_context`) and top-level `course_duration_text` plus `duration_weeks` (weeks from timeline, or derived from months).
- **Cohort + prices:** Taken from the **page hero** (first ~16k characters): `Cohort … starts on` + start date, then **`Cost`** + two `₹` amounts, EMI, and price-increase lines. This avoids picking unrelated rupee pairs from the footer. **Re-run the crawler** to refresh numbers when the site changes (amounts differ by promotion and date).

### Instructor fields

Each course record includes:

- `instructors_core` — people under **Learn Concepts From Our Instructors** (`name`, `role`, optional `affiliation`)
- `mentors` — people under **Get Personalised Feedback from Mentors** (or **Get Guidance from our Mentors** on GenAI)
- `instructors` — deduplicated name list; `instructors_count`; `instructors_bylines` for quick embedding text

## Cohort URLs

Configured in `phases/phase1/cohorts.py` (five course pages + display names).

## Code layout

Phase implementations live under **`phases/phase1/`**, **`phases/phase2/`**, … (see `phases/__init__.py`). Future phases add their own package under `phases/`.

## Extending extractors

Heuristic parsers live in `phases/phase1/extractors.py` (`extract_marketing_fields`). Tighten selectors or add cohort-specific regex there if the site copy changes.
