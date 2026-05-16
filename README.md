# AI Digest

Daily AI research digest powered by **FastAPI**, **LangGraph**, **ChromaDB**, and a local **Ollama** runtime.  
Designed to run end-to-end at **$0/month** using local LLMs and open-source tooling.

## Highlights

- 6 specialized agents orchestrated by LangGraph (Crawler → Filter → Summarizer → RAG Enrich → Fact Checker → Synthesizer → Delivery)
- Vector RAG store backed by ChromaDB and `sentence-transformers/all-MiniLM-L6-v2`
- SQLite metadata store + Markdown digest archive
- FastAPI HTTP API with background pipeline execution
- Streamlit UI for browsing digests and running RAG queries
- Optional GitHub Actions cron + Telegram delivery
- Dockerfile + docker-compose for one-command bring-up

```
ai-digest/
├── backend/         # FastAPI + agents + ChromaDB + SQLite
├── frontend/        # Streamlit UI
├── scripts/         # Setup, init_db, end-to-end test
├── digests/         # Generated Markdown digests
└── .github/workflows/
    ├── ci.yml          # backend test workflow
    └── trigger.yml     # daily digest cron
```

## Architecture

```
┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│  Streamlit   │   │ Telegram Bot │   │ HTTP clients │
└──────┬───────┘   └──────┬───────┘   └──────┬───────┘
       └───────────┬──────┴────────────┬─────┘
                   ▼                    ▼
            ┌──────────────────────────────┐
            │       FastAPI Backend         │
            │  /webhook/digest /digest/...  │
            │  /search /agents/status       │
            └──────────────┬───────────────┘
                           ▼
            ┌──────────────────────────────┐
            │   LangGraph Orchestrator      │
            │ Crawler → Filter → Summarizer │
            │ → RAG Enrich → Fact Checker   │
            │ → Synthesizer → Delivery      │
            └──┬────────────┬────────────┬──┘
               ▼            ▼            ▼
          ChromaDB      SQLite       Markdown
        (vector RAG)  (metadata)    (digests/)
               ▲            ▲
               └─── Ollama  └─── sentence-transformers
                    (local LLM)
```

## Quickstart

### 1. Prerequisites

- Python 3.10+ (3.12 recommended)
- [Ollama](https://ollama.com) running locally
- ~12 GB disk for the two models below (`mistral:7b` + `qwen2.5:14b`)

### 2. Install models

```bash
bash scripts/setup_ollama.sh
```

This installs Ollama if needed and pulls `mistral:7b` and `qwen2.5:14b`.

### 3. Install Python dependencies

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -r frontend/requirements.txt
```

### 4. Configure environment

```bash
cp .env.example backend/.env
# edit backend/.env if needed
```

### 5. Initialize the database

```bash
python scripts/init_db.py
```

### 6. Run the stack locally

```bash
# Terminal 1: Ollama (or `ollama serve` already running)
ollama serve

# Terminal 2: Backend
cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 3: Frontend
cd frontend && streamlit run app.py
```

- API docs:   http://localhost:8000/docs
- Streamlit:  http://localhost:8501

### 7. Trigger a digest run

```bash
curl -X POST http://localhost:8000/webhook/digest \
  -H "Authorization: Bearer change-me-to-a-secret-key" \
  -H "Content-Type: application/json" \
  -d '{"target_date": "2024-01-15"}'
```

Or click **Trigger pipeline** in the Streamlit sidebar.

## API

| Method | Path                          | Description                              |
| ------ | ----------------------------- | ---------------------------------------- |
| GET    | `/health`                     | Aggregated health of dependencies        |
| POST   | `/webhook/digest`             | Trigger a background pipeline run        |
| GET    | `/digest/{date}`              | Get a stored digest for `YYYY-MM-DD`     |
| GET    | `/digests`                    | List recent digests                      |
| POST   | `/search`                     | RAG similarity search                    |
| POST   | `/search/answer`              | RAG search + LLM-grounded answer         |
| GET    | `/agents/status`              | Orchestrator + per-agent live status     |
| GET    | `/agents/jobs/{job_id}`       | Single job status                        |

## Agents

| # | Agent          | Model           | Purpose                                              |
| - | -------------- | --------------- | ---------------------------------------------------- |
| 1 | Crawler        | —               | Pull items from ArXiv + RSS                          |
| 2 | Filter         | `mistral:7b`    | Score relevance (0-10), keep ≥ threshold             |
| 3 | Summarizer     | `mistral:7b`    | 2–3 sentence summary + key points                    |
| 4 | RAG Enrich     | embeddings      | Attach related papers from ChromaDB                  |
| 5 | Fact Checker   | `mistral:7b`    | Validate summary vs. abstract; trigger retry on fail |
| 6 | Synthesizer    | `qwen2.5:14b`   | Compose final markdown digest                        |
| 7 | Delivery       | —               | Persist (SQLite + Chroma + .md) and notify Telegram  |

The Fact Checker uses a conditional edge: invalid summaries route back to the
Summarizer, up to `MAX_RETRIES` (default `2`).

## Testing

```bash
cd backend && pytest -q
```

The test suite stubs out Ollama / Chroma so it can run in CI.

## Deployment

### Local (zero cost)

See [Quickstart](#quickstart).

### Docker Compose

```bash
docker compose up --build
docker compose exec ollama ollama pull mistral:7b
docker compose exec ollama ollama pull qwen2.5:14b
```

### GitHub Actions cron

`.github/workflows/trigger.yml` hits your backend's `/webhook/digest` at 06:00 UTC.
Set `API_URL` and `API_KEY` repository secrets to enable it.

## Configuration

See [`.env.example`](./.env.example) for all knobs. Key variables:

| Variable                  | Default                       | Notes                                |
| ------------------------- | ----------------------------- | ------------------------------------ |
| `OLLAMA_BASE_URL`         | `http://localhost:11434`      | Ollama HTTP endpoint                 |
| `OLLAMA_MODEL_DEFAULT`    | `mistral:7b`                  | Used by agents 2, 3, 5, 7            |
| `OLLAMA_MODEL_SYNTHESIZER`| `qwen2.5:14b`                 | Used by agent 6                      |
| `CHROMA_PERSIST_DIR`      | `./chroma_data`               | Vector DB location                   |
| `EMBEDDINGS_MODEL`        | `sentence-transformers/...`   | Local embedding model                |
| `SQLITE_DB_PATH`          | `digest.db`                   | Metadata store                       |
| `ARXIV_CATEGORIES`        | `cs.AI,cs.LG,cs.CL`           | ArXiv categories to crawl            |
| `RSS_FEEDS`               | empty                         | Comma-separated feed URLs            |
| `FILTER_SCORE_THRESHOLD`  | `6`                           | Minimum filter score to keep an item |
| `TELEGRAM_BOT_TOKEN`      | empty                         | Optional Telegram delivery           |

## License

MIT
