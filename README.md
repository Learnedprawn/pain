# Pain Mining Engine

Pain Mining Engine ingests public complaint-like content, extracts structured problems, clusters duplicates, ranks them, and exposes daily results through an API and CLI.

## What is included

- Reddit-first ingestion adapter with a normalized source model
- Heuristic pain filter
- OpenAI-compatible LLM adapter plus deterministic mock provider
- Extraction, clustering, and ranking pipeline
- FastAPI service
- Typer CLI
- APScheduler-based daily job runner
- Tests for pipeline behavior and API output

## Quick start

1. Install dependencies:

   `pip install -e ".[dev]"`

2. Set environment variables as needed:

   - `PAIN_DATABASE_URL` defaults to `postgresql+psycopg://postgres:postgres@localhost:5432/pain_engine`
   - `PAIN_LLM_PROVIDER` defaults to `mock`
   - `PAIN_REDDIT_SUBREDDITS` defaults to `["smallbusiness", "entrepreneur", "freelance"]`

3. Initialize the database:

   `pain-engine init-db`

4. Run a daily pipeline pass:

   `pain-engine run-daily`

5. Start the API:

   `uvicorn pain_engine.api:create_app --factory --reload`

## Notes

- Production is configured around Postgres, but tests and local smoke runs can use SQLite.
- The OpenAI-compatible provider expects a chat-completions endpoint and a model that can return JSON.
