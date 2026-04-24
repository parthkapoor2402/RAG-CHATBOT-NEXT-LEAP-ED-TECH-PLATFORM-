# NextLeap RAG Course Assistant

A retrieval-augmented assistant that answers questions about **NextLeap** public course pages (cohorts, hours, instructors, curriculum). Answers are grounded in embedded excerpts from your ingested data and cite source URLs—not in unconstrained model memory.

**Live UI (Vercel):** [Open the deployed app](https://rag-chatbot-nextleap-gdhpmcddq-parthkapoor2402s-projects.vercel.app/) — the chat needs a running API (`VITE_API_BASE_URL` in Vercel + CORS on the server). Preview URLs can change per deploy; assign a **production** or **custom domain** in Vercel when you want a stable link.

## What is in this repository

| Area | Role |
|------|------|
| `phases/phase1` | Crawl course URLs (Playwright), structured JSON, chunk export |
| `phases/phase2` | Embeddings + Chroma index, versioned `active.json` pointer |
| `phases/phase3`–`phase4` | Retrieval + Groq generation with citations and guardrails |
| `phases/phase6` | Orchestrated refresh: Phase 1 → Phase 2 + run log |
| `backend/` | FastAPI: `GET /api/health`, `POST /api/chat` |
| `frontend/` | React (Vite) chat UI |
| `architecture/architecture.md` | Phase model and constraints |

## Prerequisites

- **Python 3.12+** (virtual environment recommended)
- **Node.js 20+** (for the frontend)
- **Playwright** browsers after install: `playwright install chromium`
- **Groq API key** ([Groq Console](https://console.groq.com/keys)) for chat completion

## Local setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
playwright install chromium
```

Copy `.env.example` to `.env` (repo root and/or `phases/phase4/.env`) and set `GROQ_API_KEY`.

### Data and index (first run)

```bash
python scripts/run_phase1.py          # writes data/structured/courses.json + chunks
python scripts/run_phase2.py          # builds Chroma + data/embeddings/active.json
```

Scheduled full refresh (ingest + re-index):

```bash
python scripts/run_phase6.py
```

### Run the chat app

Terminal A:

```bash
python scripts/run_backend.py
```

Terminal B:

```bash
cd frontend && npm install && npm run dev
```

Open `http://localhost:5173`. The dev server proxies `/api` to `http://127.0.0.1:8000`.

### Tests

```bash
pytest
```

Integration tests that call Groq run only when `GROQ_API_KEY` is set (see `pytest.ini` / test markers).

## Configuration (backend)

| Variable | Purpose |
|----------|---------|
| `GROQ_API_KEY` | Groq API key (required for generation) |
| `GROQ_MODEL`, `GROQ_TEMPERATURE`, … | Optional Groq tuning (see `phases/phase4/config.py`) |
| `NEXTLEAP_CORS_ORIGINS` | Comma-separated browser origins allowed to call the API |
| `NEXTLEAP_CORS_ORIGIN_REGEX` | Optional single regex (e.g. Vercel preview hosts) |
| `NEXTLEAP_CHUNKS_JSONL`, `NEXTLEAP_CHROMA_DIR`, `NEXTLEAP_ACTIVE_INDEX` | Override paths for chunks and Chroma (defaults under `data/`) |

## Deployment

### Why the stack is split

The **vector index (Chroma)** and **structured files** live on disk under `data/`. **Vercel** is suited to the **static/Vite frontend** and short-lived serverless workloads; it is not a good fit for serving this FastAPI + local Chroma stack as-is (large dependencies, persistent DB directory, ingestion browsers).

**Recommended layout:**

1. **Vercel** — host the built `frontend` (see `vercel.json`).
2. **Your API host** — same repo: run `uvicorn` (or Docker) on a machine or container platform with a **persistent volume** (or bind mount) for `data/embeddings/chroma_db` and the rest of `data/`, with `GROQ_API_KEY` and paths set via environment.

### Vercel (frontend)

**Deployed UI:** `https://rag-chatbot-nextleap-gdhpmcddq-parthkapoor2402s-projects.vercel.app/`  
(Same link at the top of this README; replace when you promote **Production** or add a custom domain.)

1. Import the Git repository in Vercel.
2. Use the included **`vercel.json`** (build runs in `frontend/`, output `frontend/dist`).
3. Add a production environment variable:
   - **`VITE_API_BASE_URL`** — full origin of your API, **no trailing slash**, e.g. `https://api.yourdomain.com`  
     Leave unset locally so `/api` uses the Vite dev proxy.

Redeploy the frontend after changing `VITE_API_BASE_URL`.

### API host (CORS)

Set `NEXTLEAP_CORS_ORIGINS` to your live site origin, e.g. `https://rag-chatbot-nextleap-gdhpmcddq-parthkapoor2402s-projects.vercel.app` (no trailing slash).  
For many preview URLs, you can add:

`NEXTLEAP_CORS_ORIGIN_REGEX=https://.*\.vercel\.app`

(You can list production origins explicitly in `NEXTLEAP_CORS_ORIGINS` in addition to the regex.)

### Production API process (example)

```bash
export GROQ_API_KEY=...
export NEXTLEAP_CORS_ORIGINS=https://rag-chatbot-nextleap-gdhpmcddq-parthkapoor2402s-projects.vercel.app
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Point `VITE_API_BASE_URL` at that origin.

## Documentation

- `docs/phase5.md` — chat API and local UI
- `docs/phase6.md` — scheduler / `run_phase6.py`
- `architecture/architecture.md` — full phase design

## License / data

Course content is derived from public pages on [nextleap.app](https://nextleap.app/). This project does not redistribute proprietary materials beyond what you scrape locally; comply with their terms and robots policy when crawling.

---

Repository layout and phase boundaries follow `architecture/architecture.md`.
