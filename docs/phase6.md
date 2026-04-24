# Phase 6 — scheduler / orchestration

Phase 6 chains **Phase 1** (crawl + `data/structured/courses.json` + `data/chunks/course_chunks.jsonl`) and **Phase 2** (embed + new Chroma collection + **active** pointer swap). Only one run at a time: an exclusive lock file under `data/.phase6_refresh.lock`.

## Run manually (repo root)

```bash
python scripts/run_phase6.py
```

Options:

- `--wait-ms` — extra Playwright wait per course page (default `8000`).
- `--run-id` — optional fixed Phase 2 collection suffix; default is a UTC timestamp.

## Cron / Task Scheduler

Point the job at the repo root and the same venv Python, e.g. daily:

```text
C:\path\to\.venv\Scripts\python.exe C:\path\to\repo\scripts\run_phase6.py
```

## Failure behavior

- If **Phase 1** fails (network, parse, validation), **Phase 2 is not started**; existing structured data and index are left as-is (Phase 1 raises before overwriting invalid partials in normal failure paths — see `phases/phase1/pipeline.py`).
- If **Phase 2** fails after Phase 1 succeeded, `active.json` is only updated after a successful `run_phase2`; the previous collection remains active until then.

## Logs

Successful runs append one JSON line per run to `data/logs/phase6_runs.jsonl` (gitignored except `.gitkeep`).

## UI freshness

The Phase 5 frontend reads **`GET /api/health`**, which includes `courses_generated_at` and `courses_latest_last_updated` parsed from `data/structured/courses.json`. After each Phase 6 (or Phase 1) completion, refresh the page or wait up to **60 seconds** for the UI poll to pick up the new timestamps.
