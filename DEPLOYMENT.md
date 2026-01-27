# Networkly Deployment Guide

This guide details how to deploy the Networkly Scraper backend and SearXNG to Google Cloud Run.

## Prerequisites

1.  **Google Cloud CLI (`gcloud`)**: [Install Guide](https://cloud.google.com/sdk/docs/install)
2.  **Docker**: Required for local testing, optional for Cloud Run (Cloud Build handles it).
3.  **Supabase Project**: You need your `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`.
4.  **Google Cloud Project**: You need a project with billing enabled.

## 1. Initial Setup

### Authenticate with Google Cloud
```bash
gcloud auth login
gcloud config set project [YOUR_PROJECT_ID]
```

### Configure Environment
Ensure your `.env` file in this directory contains the following:

```env
# Required for Deployment
GCP_PROJECT_ID=your-project-id
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key  # Critical: Must be the service_role key, not anon
DISCOVERY_API_TOKEN=your-secret-token            # Secure token for API access

# Optional (defaults used if omitted)
# GCP_REGION=us-central1
```

## 2. Deploy

We have automated the deployment process in `deploy.sh`. This script will:
1.  Enable required Google Cloud APIs (Cloud Run, Artifact Registry, AI Platform).
2.  Create a Service Account (`networkly-scraper-sa`) and grant it Vertex AI User roles.
3.  Deploy **SearXNG** (Meta-search engine) to Cloud Run.
4.  Deploy **Networkly Scraper** to Cloud Run, connected to SearXNG and Supabase.

Run the script:

```bash
chmod +x deploy.sh
./deploy.sh
```

## 3. Post-Deployment

After a successful deployment, the script will output two URLs:
- **Scraper API**: `https://networkly-scraper-xyz-uc.a.run.app`
- **SearXNG**: `https://networkly-searxng-xyz-uc.a.run.app`

### Update Frontend Configuration

Go to your `Networkly-Frontend` directory (or Vercel dashboard) and update the environment variables:

1.  **`SCRAPER_API_URL`**: Set this to the **Scraper API** URL output by the script.
    - Example: `SCRAPER_API_URL=https://networkly-scraper-xyz-uc.a.run.app`
    - *Note: Do not add trailing slash.*

2.  **`DISCOVERY_API_TOKEN`**: Ensure this matches the token you set in the backend `.env`.

3.  **Redeploy Frontend**: If using Vercel/Netlify, trigger a new deployment to pick up the changes.

## Troubleshooting

- **503 Service Unavailable**: The service might be starting up (cold start). Wait 10-20 seconds and retry.
- **Permission Denied (Vertex AI)**: Ensure the Service Account `networkly-scraper-sa` has `roles/aiplatform.user`. The script attempts to set this, but you may need to verify in IAM.
- **Database Connection Error**: Verify `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` are correct. Check Supabase logs.
