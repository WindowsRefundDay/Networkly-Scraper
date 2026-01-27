# Networkly Opportunity Discovery Platform

A production-ready platform for discovering high-school opportunities (competitions, internships, research) using Vertex AI and Supabase pgvector.

## Architecture

- **Backend**: FastAPI (Python 3.11)
- **Database**: Supabase (PostgreSQL + pgvector)
- **AI/ML**: Vertex AI Gemini 2.5-flash (LLM) & gemini-embedding-001 (Embeddings)
- **Search**: SearXNG (Meta-search engine)
- **Infrastructure**: Google Cloud Run + Cloud Scheduler

## Pipelines

1. **On-Demand Search**:
   - User query -> Semantic DB Search -> Live Web Discovery -> Extract -> Upsert -> Return
   - Latency: < 30s target

2. **Daily Crawl**:
   - Scheduled job (Cloud Scheduler) -> SearXNG -> Scrape -> Extract -> Upsert -> Cleanup
   - Runs daily at 2 AM

## Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Google Cloud Project with Vertex AI API enabled
- Supabase Project

## Setup

1. **Environment Variables**
   ```bash
   cp .env.example .env
   # Fill in your credentials
   ```

2. **Run Locally (Docker)**
   ```bash
   docker-compose up -d --build
   ```
   - API: http://localhost:8080
   - SearXNG: http://localhost:8081

3. **Run Locally (Python)**
   ```bash
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

4. **Run Tests**
   ```bash
   pytest tests/
   ```

## Deployment

### 1. Database Migration
Run the SQL scripts in `supabase/migrations/` in your Supabase SQL Editor.

### 2. Cloud Run
```bash
./deploy.sh
```

### 3. Cloud Scheduler
```bash
./scripts/setup-scheduler.sh
```

## API Documentation

Once running, visit `/docs` for the interactive Swagger UI.

- `POST /api/v1/search`: On-demand search
- `POST /api/v1/jobs/daily-crawl`: Trigger daily crawl

## License

Proprietary.
