# Networkly Scraper API

FastAPI-based opportunity discovery service that powers the Networkly platform. Searches the web for internships, competitions, research programs, and other opportunities using AI-powered extraction and semantic filtering.

## 🚀 Features

- **Real-time Streaming Discovery**: Server-Sent Events (SSE) for live progress updates
- **AI-Powered Extraction**: Uses Google Vertex AI (Gemini 2.5) for intelligent content extraction
- **Semantic Filtering**: Evaluates URL relevance before scraping to reduce noise
- **Multi-Layer Processing**: Query generation → Web search → Filtering → Scraping → Extraction → Storage
- **Meta-Search Integration**: Uses SearXNG for privacy-focused web searching
- **Supabase Integration**: Stores discovered opportunities in PostgreSQL with structured schema

## 📋 Architecture

```
┌─────────────┐
│  Frontend   │
│  (Next.js)  │
└──────┬──────┘
       │ HTTP/SSE
       ▼
┌─────────────────┐      ┌──────────────┐
│  Scraper API    │─────▶│   SearXNG    │
│  (FastAPI)      │      │ Meta-Search  │
└────┬────┬───┬───┘      └──────────────┘
     │    │   │
     ▼    ▼   ▼
┌─────┐ ┌────────┐ ┌──────────┐
│ Vertex AI│ Supabase│  Web     │
│ (Gemini) │ (DB)    │  Scraper │
└──────┘ └─────────┘ └──────────┘
```

## 🛠️ Tech Stack

- **Framework**: FastAPI (Python 3.11)
- **AI/ML**: Google Vertex AI (Gemini 2.5 Flash)
- **Database**: Supabase (PostgreSQL)
- **Search**: SearXNG
- **Web Scraping**: httpx + BeautifulSoup4
- **Deployment**: Google Cloud Run

## 📦 Installation

### Prerequisites
- Python 3.11+
- Google Cloud Project with Vertex AI enabled
- Supabase project

### Local Development

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Networkly-scrape
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

4. **Run locally**
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
   ```

## ☁️ Deployment to Google Cloud Run

### Quick Deploy
```bash
# Make the script executable
chmod +x deploy.sh

# Run deployment
./deploy.sh
```

The script will:
1. Enable required Google Cloud APIs
2. Create a service account with Vertex AI permissions
3. Deploy SearXNG meta-search engine
4. Deploy the Scraper API
5. Output the service URLs

### Manual Deploy
```bash
gcloud run deploy networkly-scraper \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars="SUPABASE_URL=...,SUPABASE_KEY=...,GCP_PROJECT=...,SEARXNG_URL=..."
```

## 🔌 API Endpoints

### Discovery Stream (SSE)
```
GET /discover/stream?query={query}&userProfileId={optional}
```

Streams real-time events:
- `layer_start` - Processing layer begins
- `layer_progress` - Item progress update
- `opportunity_found` - New opportunity discovered
- `complete` - Discovery finished

### URL Evaluation
```
POST /api/v1/evaluate
Body: { "url": "https://example.com" }
```

Returns relevance assessment for a URL.

### Health Check
```
GET /health
```

## 🔐 Environment Variables

Required variables (see `.env.example`):

```bash
# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key

# Google Cloud / Vertex AI
GCP_PROJECT_ID=your-gcp-project-id
GCP_LOCATION=us-central1

# Search Engine
SEARXNG_URL=http://localhost:8080

# Security
DISCOVERY_API_TOKEN=your-secure-token

# Logging
LOG_LEVEL=INFO
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run integration tests only
pytest tests/integration/
```

## 📚 Documentation

- [Frontend Integration Guide](FRONTEND_INTEGRATION.md) - How to connect the Next.js frontend
- [Deployment Guide](DEPLOYMENT.md) - Detailed deployment instructions

## 🏗️ Project Structure

```
.
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Settings and configuration
│   ├── routers/             # API route handlers
│   │   ├── discovery.py     # Discovery streaming endpoint
│   │   ├── search.py        # Search endpoints
│   │   └── jobs.py          # Background job endpoints
│   └── services/            # Business logic
│       ├── vertex_ai.py     # Gemini AI integration
│       ├── searxng.py       # Meta-search client
│       ├── scraper.py       # Web scraping
│       ├── extractor.py     # Content extraction
│       ├── evaluator.py     # URL filtering
│       └── supabase.py      # Database operations
├── tests/                   # Test suite
├── Dockerfile               # Container definition
├── deploy.sh                # Cloud Run deployment script
└── requirements.txt         # Python dependencies
```

## 🤝 Contributing

This is a private repository. For access, contact the maintainers.

## 📄 License

Proprietary - All rights reserved

## 🔗 Related Projects

- [Networkly Frontend](https://github.com/WindowsRefundDay/networkly) - Next.js web application
