# Networkly Scraper API Endpoints

This document lists all available API endpoints for the Networkly Scraper backend.

## Base URL
Local: `http://localhost:8080`
Cloud: `https://networkly-scraper-267103342849.us-central1.run.app`

---

## 🔍 Discovery & Search

### Live Discovery Stream (SSE)
**`GET /discover/stream?query={query}&userProfileId={userId}`**
- Streams real-time updates of the discovery process.
- **Events**: `layer_start`, `layer_progress`, `plan`, `search`, `evaluating`, `extracting`, `opportunity_found`, `complete`, `error`.

### On-Demand Search (Live + DB)
**`POST /api/v1/search`**
- Performs a hybrid search. If DB results are insufficient (<5), triggers a live search & scrape.
- **Body**: `{ "query": "string", "profile": { "interests": [] }, "limit": 10 }`

### Semantic Database Search
**`GET /api/v1/search?query={query}&limit=10&threshold=0.78`**
- Performs a vector similarity search in the Supabase `opportunities` table.

### URL Evaluation
**`POST /api/v1/evaluate`**
- Checks if a specific URL is a valid/relevant opportunity (not a guide or listicle).
- **Body**: `{ "url": "https://example.com" }`

---

## 🧠 Recommendations & Mentors

### Mentor / Professor Search
**`GET /api/v1/mentors/search?query={query}&limit=10`**
- Searches for research mentors, professors, or labs using vector search.

### Similar Opportunities
**`GET /api/v1/opportunities/{id}/similar?limit=5`**
- Finds opportunities similar to a specific one based on vector embeddings.

---

## ⚙️ Background Jobs

### Daily Crawl
**`POST /api/v1/jobs/daily-crawl`**
- Triggers the automated background scraper to find new opportunities across predefined categories.
- Handles expiration and archiving of old events.

---

## 🧪 System Health

### Health Check
**`GET /health`**
- Returns `{"status": "healthy"}`. Used by Cloud Run for health monitoring.
