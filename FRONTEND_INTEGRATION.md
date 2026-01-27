# Frontend Integration Guide

## API Configuration

Your Networkly Frontend is now configured to work with the Cloud Run Scraper API:

**Deployed Services:**
- **Scraper API**: `https://networkly-scraper-267103342849.us-central1.run.app`
- **SearXNG**: `https://searxng-52ind3t2dq-uc.a.run.app`

## Environment Variables (Already Configured)

Add these to your Frontend's `.env.local` or Vercel environment:

```bash
SCRAPER_API_URL=https://networkly-scraper-267103342849.us-central1.run.app
DISCOVERY_API_TOKEN=your-secure-token
```

## API Endpoints

### 1. Discovery Stream (Real-time SSE)
**Frontend calls:** `/api/discovery/stream?query={query}&userProfileId={optional}`
**Frontend proxies to:** `${SCRAPER_API_URL}/discover/stream`

**Event Types Emitted:**
- `layer_start` - Layer begins (query_generation, web_search, semantic_filter, parallel_crawl, ai_extraction)
- `layer_progress` - Progress update with item and status
- `layer_complete` - Layer finished with results
- `plan` - Planning/strategy updates
- `search` - Search progress
- `evaluating` - URL evaluation
- `extracting` - Extraction progress
- `opportunity_found` - New opportunity discovered (includes full card data)
- `found` - Legacy event (same as opportunity_found)
- `complete` - Discovery finished
- `error` - Error occurred

### 2. URL Evaluation
**Endpoint:** `POST ${SCRAPER_API_URL}/api/v1/evaluate`
**Body:** `{ "url": "https://example.com" }`
**Returns:** `{ "is_relevant": boolean, "reason": string, "confidence": number }`

### 3. Legacy Search (if needed)
**Endpoint:** `POST ${SCRAPER_API_URL}/api/v1/search`
**Body:** `{ "query": "internships" }`

## Frontend Files Already Updated

### ✅ Files that work correctly with the new API:
1. `app/api/discovery/stream/route.ts` - Proxies requests to scraper
2. `hooks/use-discovery-layers.ts` - Handles SSE events
3. `components/opportunities/discovery-trigger-card.tsx` - Fixed event handlers
4. `.env.local` - Contains scraper URL

### No changes needed!
Your frontend is already designed to work with the scraper API. The only change was adding the `SCRAPER_API_URL` environment variable.

## Testing the Integration

1. **Start your Frontend:**
   ```bash
   cd /path/to/Networkly-Frontend
   npm run dev
   ```

2. **Navigate to the Opportunities page**

3. **Use the Discovery search** - It will now call the Cloud Run API

4. **Monitor the console** for SSE events

## Authentication

The frontend sends the `DISCOVERY_API_TOKEN` in the `Authorization: Bearer {token}` header. Make sure both services use the same token value.

## Troubleshooting

- **403 Errors**: Check that `DISCOVERY_API_TOKEN` matches on both frontend and backend
- **CORS Issues**: The scraper allows all origins (Cloud Run default), but verify in logs
- **Timeout**: Discovery can take 30-60 seconds for complex queries
- **No results**: Check Cloud Run logs: `gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=networkly-scraper" --limit=50`
