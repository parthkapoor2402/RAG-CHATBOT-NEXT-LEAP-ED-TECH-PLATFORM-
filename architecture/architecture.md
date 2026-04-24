# NextLeap RAG Chatbot — Phase-wise Architecture

This document describes the detailed phase-wise architecture for a RAG (Retrieval-Augmented Generation) chatbot that answers questions about NextLeap courses, cohorts, hours, instructors, and related information. It covers data ingestion, embedding/indexing, retrieval, generation, the **frontend and backend chat application**, a **scheduler** that refreshes data and re-runs downstream indexing, and later improvements and deployment.

---

## Phase index

| Phase | Name |
|-------|------|
| **1** | Data ingestion from nextleap.app |
| **2** | Embedding and vector store |
| **3** | Retrieval (query → embed → search → ranked context) |
| **4** | Generation (LLM, prompting, citations) |
| **5** | Chat application — **frontend + backend** |
| **6** | **Scheduler / orchestration** — refresh Phase 1, chain Phase 2, optional verification; keeps data current |
| **7** | Improvements and operations (later) |

**Batch vs online:** Phases **1** and **2** run on a schedule (Phase **6**) or manually. Phases **3** and **4** run **per user message** inside the **Phase 5** backend (or in a CLI). Phase **6** does not re-run the whole LLM over the corpus; it ensures **new structured data and a new index** so every chat turn uses up-to-date evidence.

### Design constraints (non-negotiable)

| Constraint | Requirement |
|------------|-------------|
| **LLM provider** | **Groq** for chat completion / generation (Phase 4). Use the official Groq API with a small adapter (model id configurable via environment). **Embeddings** (Phase 2–3) remain a separate model/service (Groq is not assumed for vectors unless you later standardize on a Groq-compatible embedding offering). |
| **Answers only from indexed data** | The chatbot **must not** answer from its own general knowledge or inference beyond what appears in **retrieved embedding chunks**. The LLM **synthesizes and cites** evidence from Phase 3 hits only. If retrieval returns nothing useful or scores fall below a configured threshold, return a fixed **“not in the materials”** (or similar) response and **do not** call the LLM with an empty context, or call it with an instruction that **only** allows saying information is unavailable—never invent course facts, prices, dates, or people. |
| **Personal information and out-of-scope** | Questions that ask for **personal information** (about the user, about specific individuals in a private sense, contact details, credentials, health/financial private data, etc.) or anything **clearly outside** public NextLeap course/program documentation are **out of scope**. The backend **must not** answer them as factual claims; return a short **refusal** (“I can only help with information from NextLeap’s published course materials…”). Implement with policy text in the system prompt **plus** a pre-LLM guard (lightweight rules or classifier) so such requests never get treated as course Q&A. |

---

## High-level RAG flow (target end state)

1. **Ingest (Phase 1):** Crawl/scrape NextLeap website → extract structured data → `data/structured/` (+ optional chunks).
2. **Index (Phase 2):** Embed chunks → write vector store + metadata.
3. **Retrieve (Phase 3):** User question → embed → similarity search (+ filters) → top-k chunks.
4. **Generate (Phase 4):** Retrieved chunks + question → **Groq** LLM → answer **only** grounded in those chunks, with citations.
5. **Chat app (Phase 5):** Frontend talks only to backend; backend orchestrates Phase 3 + 4 and returns streaming or full replies + sources.
6. **Scheduler (Phase 6):** On a timer or on-demand, run **Phase 1** (latest site data), then **Phase 2** (re-embed / rebuild index), then optional smoke checks; chat (Phase 5) reads the **current** index on the next query.

```mermaid
flowchart TB
  subgraph p6 [Phase 6 Scheduler]
    TR[Trigger cron manual webhook] --> L[Single-flight lock]
    L --> P1[Phase 1 Ingest]
    P1 --> P2[Phase 2 Re-index]
    P2 --> SW[Activate index version]
    SW --> OK[Optional smoke retrieve plus generate]
  end
  subgraph p5 [Phase 5 Chat FE plus BE]
    U[User] --> FE[Frontend]
    FE --> BE[Backend API]
    BE --> P3[Phase 3 Retrieve]
    P3 --> P4[Phase 4 Generate]
    P4 --> BE
  end
  P2 --> VS[(Vector store)]
  P3 --> VS
```

---

## Phase 1: Data ingestion from nextleap.app

**Goal:** Reliably collect and structure data for all target cohorts so the RAG can answer questions about courses, hours, instructors, and cohort-specific details.

### 1.1 Target cohorts and URLs

| Cohort | Canonical URL | Notes |
|--------|-----------------|--------|
| Product Management | https://nextleap.app/course/product-management-course | Product Manager Fellowship |
| UX Design / Product Design | https://nextleap.app/course/ui-ux-design-course | Product Designer Fellowship |
| Data Analytics | https://nextleap.app/course/data-analyst-course | Data Analyst Fellowship |
| Business Analytics | https://nextleap.app/course/business-analyst-course | Business Analyst Fellowship |
| GenAI Bootcamp | https://nextleap.app/course/generative-ai-course | Applied Generative AI Bootcamp |

**Additional discovery:**

- **Courses index:** https://nextleap.app/courses — use for link discovery and cross-checking.
- **Blog:** https://nextleap.app/blog/ — optional for “about NextLeap” and program context; can be Phase 1 or Phase 2.

### 1.2 Data to extract (schema)

To support questions on courses, hours, and instructors, the ingestion pipeline must capture at least:

| Field | Description | Source page(s) |
|-------|-------------|----------------|
| `cohort_id` | e.g. `product-management`, `ui-ux-design`, `data-analyst`, `business-analyst`, `genai-bootcamp` | Derived from URL/slug |
| `cohort_name` | Display name (e.g. “Product Manager Fellowship”) | Course page title / headings |
| `course_name` | Full course/program name | Course page |
| `description` | Program/course description (full or summary) | Course page body |
| `duration_weeks` | Program length in weeks (if shown) | Course page |
| `hours_total` | Total hours (e.g. “100+ hours”) | Course page |
| `hours_live` | Live class hours (if separate) | Course page |
| `instructors` | List of instructor names and optional roles/bios | Course page, “Instructors” / “Mentors” section |
| `curriculum` | Modules/topics (titles + short descriptions) | Course page curriculum section |
| `features` | Placement support, mentorship, projects, etc. | Course page bullets/list |
| `price_info` | Optional: price range or “under X INR” if public | Course page |
| `source_url` | Canonical URL of the page | Crawler |
| `last_updated` | Date of crawl | Pipeline |

**Output formats:**

- **Structured records** (JSON/Parquet/DB): one document per cohort/course, plus optional one row per instructor for “instructor” queries.
- **Text chunks for RAG:** chunks derived from the above (e.g. “Course X is a Y-week program with Z hours… Instructors: A, B…”). Each chunk should include `cohort_id`, **`source_url`**, and **`information_source_url`** (same canonical course page) so Phase 4–5 can cite the exact URL in every answer.

### 1.3 Technical approach for Phase 1

**Code location:** `phases/phase1/` (import as `phases.phase1`). Other phases use sibling folders under `phases/` (e.g. `phases/phase2/`). Entry point: `python scripts/run_phase1.py`.

The NextLeap site appears to be a **client-rendered SPA** (fetching raw HTML returns minimal content). Therefore:

| Option | Approach |
|--------|----------|
| **A — Headless browser (recommended for Phase 1)** | Use Playwright or Puppeteer to load each course URL, wait for the main content to render, then extract via DOM selectors (e.g. sections for “Instructors”, “Curriculum”, “Duration”, “Hours”). Parse into the schema above (e.g. with a small Python/Node layer). |
| **B — Static export / sitemap** | If NextLeap provides a sitemap or static HTML for crawlers, use that to get full HTML and parse with BeautifulSoup/lxml (no browser). |
| **C — Official API** | If an API or partner feed exists for course data, prefer it for stability; still map responses to the same schema. |

**Recommended:** Start with **Option A (Playwright)** for the five cohort URLs plus `/courses` and `/blog` if needed, with retries, rate limiting, and a single **“run”** script that outputs:

- `data/raw/` — raw HTML or snapshot per URL (for debugging and re-parsing).
- `data/structured/` — JSON (or Parquet) per cohort matching the schema.
- Optional: `data/chunks/` — pre-built text chunks with metadata for later RAG indexing.

### 1.4 Phase 1 pipeline steps (detail)

1. **Crawl**  
   - Seed URLs: five course URLs + https://nextleap.app/courses.  
   - Use headless browser; wait for main content container (e.g. by selector or timeout).  
   - Save raw HTML (and optionally screenshot) per URL with timestamp.

2. **Parse and normalize**  
   For each saved HTML, run extractors for: title and cohort name; duration (weeks/months); hours (total, live); instructor/mentor names (and bios if present); curriculum list; features (placement, mentorship, projects, etc.).  
   Map to canonical schema; handle missing fields (e.g. “Not specified”).

3. **Validate**  
   - Ensure all five cohorts have at least one record.  
   - Check required fields: `cohort_id`, `course_name`, `source_url`; at least one of `hours_total`, `duration_weeks`, or `description`.

4. **Export**  
   - Write `data/structured/courses.json` (or one JSON per cohort).  
   - Optionally produce `data/chunks/course_chunks.jsonl` (one JSONL line per chunk with `text`, `cohort_id`, `source_url`, `information_source_url`, `chunk_type` e.g. `overview`, `instructors`, `curriculum`). Chunks are emitted from the **same run** as `courses.json` so they stay aligned unless someone edits files out of band.

5. **Idempotency and freshness**  
   Re-running the pipeline should overwrite outputs; use `last_updated` so downstream RAG can reflect data freshness. No deployment yet — local or CI run.

### 1.5 Phase 1 deliverables (no deployment)

- **Crawler:** Script(s) to fetch the five cohort pages + courses index via headless browser.  
- **Parsers:** Extractors for the schema above (courses, hours, instructors, curriculum, features).  
- **Structured output:** `data/structured/` with one canonical representation per cohort.  
- **Chunks (optional):** `data/chunks/` for later RAG indexing.  
- **Docs:** Short README in repo describing how to run the pipeline and the schema (e.g. in `docs/`).

---

## Phase 2: Embedding and vector store (ingestion side)

**Goal:** Turn Phase 1 outputs into retrievable embeddings.

- **Chunking:** Use Phase 1 chunks or chunk the structured JSON (e.g. by section: overview, instructors, curriculum, features). Keep chunk size modest (e.g. 256–512 tokens) with overlap if needed.  
- **Embedding model:** Choose one (e.g. OpenAI `text-embedding-3-small`, or open-source like sentence-transformers) and embed each chunk.  
- **Vector store:** Store vectors + metadata (`cohort_id`, `source_url`, `chunk_type`) in a vector DB (e.g. Chroma, FAISS, Pinecone, Weaviate). No deployment: local or file-based store is enough.  
- **Indexing script:** Run once (or on schedule) after Phase 1 pipeline; reads `data/structured/` or `data/chunks/` and writes to the vector store.  
- **Versioning (for Phase 6):** Support building a **new** index generation and swapping an “active” alias so refresh never serves a half-built index.

### 2.1 Implementation in this repo

| Item | Location / command |
|------|----------------------|
| Code | `phases/phase2/` — `run_phase2()`, `get_active_collection()` |
| Run | `python scripts/run_phase2.py` (after Phase 1 or whenever `course_chunks.jsonl` changes) |
| Chunks input | `data/chunks/course_chunks.jsonl` (override with `--chunks` or `NEXTLEAP_CHUNKS_JSONL`) |
| Vector DB | **Chroma** persistent client under `data/embeddings/chroma_db/` (gitignored) |
| Default embedder | **ONNX MiniLM** (`all-MiniLM-L6-v2` space via `onnxruntime` — no PyTorch). Optional **sentence-transformers** HuggingFace ids via `NEXTLEAP_EMBEDDING_MODEL` + `pip install sentence-transformers` |
| Active generation | `data/embeddings/active.json` — relative paths, names the **current** collection (`nl_courses_<run_id>`). Re-running Phase 2 creates a new collection and **rewrites** this pointer (swap). |

---

## Phase 3: Retrieval (query side)

**Goal:** Given a user question (and optional filters), return the best matching evidence from the vector store.

- **Inputs:** Natural-language query; optional `cohort_id` or metadata filters; `top_k`.  
- **Steps:** Optional query rewrite or expansion → **embed query** with the same embedding model as Phase 2 → **similarity search** (dense; optional BM25 / hybrid fusion) → optional **rerank** (cross-encoder or score fusion) → ordered list of chunks with scores.  
- **Outputs:** List of `{ text, source_url, cohort_id, chunk_type, score }` for Phase 4.  
- **Interfaces:** Callable as a **library or microservice** from the Phase 5 backend, from a CLI smoke tool, or from Phase 6 optional verification.  
- **Deliverable:** Stable API or function contract, e.g. `retrieve(query, filters?, k) -> chunks[]`.

### 3.1 Implementation in this repo

| Item | Location |
|------|----------|
| API | `phases.phase3.retrieve.retrieve(query, top_k=?, cohort_id=?, chunk_types=?)` → `list[RetrievedChunk]` |
| Store | Uses `phases.phase2.get_active_collection()` (same Chroma embedder as indexing) |
| Env | `NEXTLEAP_TOP_K`, `NEXTLEAP_MIN_RETRIEVAL_SCORE` (optional score floor; `0` = off) |
| CLI | `python scripts/rag_query.py "your question"` (runs Phase 3 + 4 together) |

---

## Phase 4: Generation (Groq LLM and citations)

**Goal:** Turn retrieved chunks + user message into a natural-language answer that is **strictly** supported by those chunks—never “freestyle” general knowledge.

- **LLM:** **Groq** for generation (chat completions). One adapter module (e.g. `phases/phase4/` when implemented) that maps `model`, `temperature`, and messages to Groq’s HTTP API; secrets via environment variables.  
- **Prompting:** System instructions: you are a NextLeap **course-information** assistant; you **may only** use the provided context blocks (from embeddings / vector retrieval); if context does not contain the answer, say so clearly and **do not** guess. Include `source_url` / `information_source_url` / cohort labels in each context block; require **citations** tied to those URLs for factual claims.  
- **No retrieval → no fabricated answer:** If Phase 3 returns no chunks (or none above a similarity threshold), **skip Groq** or call Groq with a template that only allows a refusal—never hallucinate program details.  
- **Output:** Final answer string + structured **citations** (snippets + URLs + cohort) for the Phase 5 API response.  
- **Interfaces:** Same as Phase 3 — invoked only from backend (Phase 5) or CLI; **not** run as a batch job over the whole corpus in Phase 6 (except optional **smoke**: one or a few fixed questions).  
- **Deliverable:** `generate(query, chunks[], history?) -> { answer, citations[] }` (shape can match your stack), with Groq as the default backend.

### 4.1 Implementation in this repo

| Item | Location |
|------|----------|
| Env | **`GROQ_API_KEY`** in repo-root `.env` and/or `phases/phase4/.env` (both loaded; phase4 file overrides duplicates). Optional: `GROQ_MODEL` (default `llama-3.3-70b-versatile`), `GROQ_TEMPERATURE`, `GROQ_MAX_TOKENS`, `GROQ_TIMEOUT_S`, `GROQ_API_BASE` |
| Load | `python-dotenv` via `phases.phase4.env.load_repo_dotenv()` when `GroqSettings.from_env()` or `scripts/rag_query.py` runs |
| HTTP | `phases/phase4/groq_client.py` — OpenAI-compatible `POST …/chat/completions` via **httpx** |
| Generate | `phases.phase4.generate.generate(query, chunks, history?)` → `GenerationResult` (JSON citations validated against chunk URLs) |
| Orchestration | `phases.phase4.rag_turn.answer_with_rag(message, …)` — PII/light guard → retrieve → generate; skips Groq if no hits or guard triggers |
| CLI | `python scripts/rag_query.py "…"` or `python scripts/rag_query.py --json "…"` |
| Tests | `pytest tests/` — Phase 3 retrieval + mocked Phase 4 (`tests/test_phase4_generate_unit.py`); Groq integration tests (`@pytest.mark.integration`) run when `GROQ_API_KEY` is set (`tests/test_rag_pm_price_integration.py`). |

---

## Phase 5: Chat application — frontend and backend

**Goal:** A full **product** layer: users interact through a **web UI**; all RAG and model calls go through a **backend** you control.

### 5.1 Backend

- **API:** REST and/or WebSocket for streaming. Examples: `POST /chat` or `POST /api/query`, `GET /health` (optionally report vector store connectivity, **Groq** reachability, **data `last_updated`** / last successful Phase 6 run).  
- **Per-request pipeline:** Authenticate (if any) → parse body → resolve session / thread → **guardrails** (see below) → call **Phase 3** → **only if** retrieval yields usable evidence, call **Phase 4 (Groq)** with that evidence → persist messages → return JSON or SSE/WebSocket stream.  
- **Guardrails (before or instead of LLM):** (1) **Out-of-scope / personal information:** If the message asks for personal or private information, or is clearly outside NextLeap’s published course content, return a fixed refusal **without** calling Groq (vector retrieval optional for logging only; the user-facing reply remains a scope refusal). (2) **Strict RAG:** If retrieval is empty or low-confidence, return a standard “not found in course materials” response; do not use Groq to invent content.  
- **Modularity:** Implement Phases 3–4 in dedicated modules or services so **CLI**, **Phase 5**, and **Phase 6 smoke** reuse the same code.  
- **Response payload:** `answer`, `citations[]` (`source_url`, `cohort_id`, `snippet`), optional `last_updated` / `index_version`. When refusing, `citations` may be empty and `answer` should still be honest (no fake sources).  
- **Operational:** Rate limits, timeouts, structured logging with correlation ids.

### 5.2 Frontend

- **Chat UI:** Message list (user / assistant), composer, send; optional streaming rendering.  
- **Citations:** Surface links and cohort names from the backend payload.  
- **UX:** Loading states, retries, accessible layout; **no** direct calls to vector DB or LLM keys from the browser.  
- **Stack:** Any suitable pairing (e.g. React/Next.js/Vue + FastAPI/Flask/Node).

### 5.3 Deliverables

- Running **backend** with documented request/response schema.  
- **Frontend** that only calls your backend.  
- Local or staging end-to-end demo (deployment remains Phase 7).

### 5.4 Implementation in this repo

| Layer | Location | Run |
|--------|-----------|-----|
| **Backend** | `backend/main.py` — FastAPI, `POST /api/chat`, `GET /api/health` | `python scripts/run_backend.py` (uvicorn reload) |
| **Frontend** | `frontend/` — React 18 + Vite 5 + Tailwind + lucide-react | `cd frontend && npm install && npm run dev` |
| **Proxy** | `frontend/vite.config.ts` — `/api` → `http://127.0.0.1:8000` | Browser uses origin `5173` only |
| **Docs** | `docs/phase5.md` | CORS via `NEXTLEAP_CORS_ORIGINS` if needed |

UI mirrors the reference layout: **top nav** (logo, Feedback, utility icons), **left chat list** (Direct / search), **center thread** (gradient user bubbles, assistant cards, citation links), **right panel** (sources + suggestion chips). Dark **navy** theme with **blue–indigo** accents.

---

## Phase 6: Scheduler and orchestration (always-latest data)

**Goal:** Run on a **schedule** or **on-demand** so **Phase 1** pulls the **latest** nextleap.app content, **Phase 2** rebuilds or updates embeddings and the vector store, and the running system **switches** to that new snapshot without manual steps. This gives **fresh course, hours, and instructor** answers for every subsequent chat in **Phase 5**.

### 6.1 Orchestrated flow (what runs, in order)

1. **Trigger:** Cron, workflow schedule, admin button, or webhook.  
2. **Acquire lock:** Only one refresh at a time (file lock, DB advisory lock, or distributed lock).  
3. **Phase 1 — Ingest:** Full ingestion pipeline → validated `data/structured/` and optional `data/chunks/` with new `last_updated`.  
4. **Phase 2 — Re-index:** Read fresh artifacts → embed → build **new** index generation (full rebuild or incremental, if your store supports it safely).  
5. **Activate:** Point “active” index / collection / alias to the new build (**stage then swap**); keep previous generation for rollback until TTL.  
6. **Optional verification:** Run a **smoke** path: fixed test queries through **Phase 3 + Phase 4** against the new index; on failure, **rollback** alias to previous generation.  
7. **Notify / record:** Log run id, duration, success/failure; optional Slack/email; expose **last successful run** and **data last updated** via health or admin (feeds Phase 5 UI if desired).

**Clarification:** Phases **3** and **4** are not “scheduled batch jobs” over all documents. Phase **6** schedules **1 → 2 → activate** (plus optional smoke using 3+4). User traffic continues to invoke **3 + 4 per message** in Phase **5** against whatever index is currently active.

### 6.2 Implementation options

- **Shell + cron:** e.g. `python scripts/run_phase1.py` then Phase 2 embed script, then index swap (see `phases/phase1/`, `phases/phase2/`).  
- **Workflow engines:** Airflow, Prefect, Dagster, GitHub Actions `schedule`.  
- **In-process:** APScheduler / node-cron inside a worker process (ensure it does not block request threads).

### 6.3 Design considerations

- **Failure isolation:** If Phase 1 fails (site down, parse error), **do not** publish empty data over good data; skip Phase 2 cutover.  
- **Idempotency:** Re-runs overwrite run-scoped outputs; index builds are keyed by `run_id` or timestamp.  
- **Freshness UX:** Phase 5 health or UI can show **data last updated** from the latest successful Phase 6 completion or from chunk metadata.

### 6.4 Deliverables

- Documented **DAG** (steps above) as code or diagram.  
- Scheduler config + **manual refresh** procedure.  
- Run log / metrics: last success, last failure reason, promoted `index_version`.

---

## Phase 7: Improvements and operations (later)

- **Evaluation:** Golden questions (course names, hours, instructors); citation accuracy; **regression tests** for strict-RAG refusals (no chunks → no invented facts) and for **PII / out-of-scope** refusals.  
- **Caching:** Query embedding cache; optional response cache for identical questions.  
- **Deployment:** Containerize backend, frontend, and worker; run Phase 6 in the same environment or as Kubernetes `CronJob` / scheduled Lambda. Store **Groq** API keys only server-side.

---

## Summary

| Phase | Focus |
|-------|--------|
| **1** | **Data ingestion** — Crawl nextleap.app for the five cohorts; structured + optional chunks. |
| **2** | **Embedding and vector store** — Chunk, embed, index; support versioned cutover for refresh. |
| **3** | **Retrieval** — `phases/phase3`: Chroma query on active index; optional `cohort_id` / `chunk_types`; `retrieve()` → scored chunks. |
| **4** | **Generation** — `phases/phase4`: **Groq** (httpx); `generate` / `answer_with_rag`; JSON citations; skips LLM when no evidence or guard hit. |
| **5** | **Chat frontend + backend** — `backend/` (FastAPI) + `frontend/` (React/Vite); `docs/phase5.md`; orchestrates Phase 3 + 4 per message. |
| **6** | **Scheduler / orchestration** — Re-run **Phase 1** (latest data), then **Phase 2** (re-index), activate index, optional smoke; locking and rollback. |
| **7** | **Improvements and operations** — Eval, caching, production deployment. |

---

## Data sources

All references and data sources are from the public NextLeap site: **https://nextleap.app/**

The chatbot’s **authoritative** answers come only from **embedded** content derived from that scope (plus explicit citations). It does **not** answer from unconstrained model knowledge, and it does **not** handle personal-information requests (see **Design constraints** above).

---

## Document control

| Field | Value |
|-------|--------|
| Primary source | https://nextleap.app/ (public) |
| Last updated | 2026-04-25 |
