# Phase 5 — Chat backend + frontend

Dark dashboard UI (nav, chat list, main thread, sources panel) aligned with the product reference. All model calls go through the **Python API**; the browser never sees `GROQ_API_KEY`.

## Prerequisites

- Phase 1 → 2 → 3 → 4 working locally (`courses.json`, Chroma `active.json`, `GROQ_API_KEY` in `.env` or `phases/phase4/.env`).
- Python deps: `pip install -r requirements.txt`
- Node 20+ recommended.

## Run backend (FastAPI)

From repo root:

```powershell
python scripts/run_backend.py
```

Or: `uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000`

- `GET /api/health` — Chroma index file present + Groq key present (boolean only).
- `POST /api/chat` — body `{ "message": "…", "cohort_id": null | "product-management", "messages": [ { "role": "user"|"assistant", "content": "…" } ] }`.

CORS defaults to Vite dev ports; override with `NEXTLEAP_CORS_ORIGINS` (comma-separated).

**Groq API key:** Put `GROQ_API_KEY=gsk_…` in repo-root `.env`, `phases/phase4/.env`, or `backend/.env`. The server also walks **up from the current working directory** looking for `.env` (so starting uvicorn from `frontend/` still finds the repo file). Alternate names `GROK_API_KEY` / `GROQ_APIKEY` are mapped to `GROQ_API_KEY` automatically.

## Run frontend (Vite + React)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` → `http://127.0.0.1:8000`.

Production build:

```powershell
cd frontend
npm run build
npm run preview
```

Serve `frontend/dist` with any static host and point API calls to your deployed backend (adjust `vite.config.ts` / env for production base URL).

## UI notes

- **Left:** single pinned “NextLeap Course Assistant” thread + search (filters preview text).
- **Center:** user bubbles (blue gradient) vs assistant (navy card) + citation chips.
- **Right (lg+):** source cards from the latest reply + quick “Suggestions” that send a prefilled question with cohort filter.

Tweak colors in `frontend/tailwind.config.js` (`navy-*` scale).
