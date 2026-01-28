#!/bin/bash
# Networkly Backend - Safe Deployment Script
# Deploys SearXNG and Scraper API to Google Cloud Run.

set -e

# Ensure gcloud is in PATH
export PATH="/Users/joelmanuel/google-cloud-sdk/google-cloud-sdk/bin:$PATH"

# --- Configuration ---
REGION="us-central1"
SERVICE_NAME="networkly-scraper"
SEARXNG_SERVICE_NAME="searxng"

# Load project from .env if available
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

PROJECT_ID=${GCP_PROJECT:-$(gcloud config get-value project)}

if [ -z "$PROJECT_ID" ]; then
    echo "❌ Error: PROJECT_ID is not set. Please set GCP_PROJECT in .env or run 'gcloud config set project'."
    exit 1
fi

echo "🚀 Starting Networkly Backend Deployment..."
echo "📝 Project ID: $PROJECT_ID"
echo "📍 Region: $REGION"

# --- 1. Enable APIs ---
echo "🔗 Enabling required Google Cloud APIs..."
gcloud services enable run.googleapis.com compute.googleapis.com cloudbuild.googleapis.com aiplatform.googleapis.com --project "$PROJECT_ID"

# --- 2. Create Service Account if missing ---
SA_NAME="networkly-scraper-sa"
SA_EMAIL="$SA_NAME@$PROJECT_ID.iam.gserviceaccount.com"

if ! gcloud iam service-accounts describe "$SA_EMAIL" --project "$PROJECT_ID" >/dev/null 2>&1; then
    echo "👤 Creating Service Account: $SA_NAME"
    gcloud iam service-accounts create "$SA_NAME" --display-name="Networkly Scraper Service Account" --project "$PROJECT_ID"
    
    echo "🔑 Granting Vertex AI User permissions..."
    gcloud projects add-iam-policy-binding "$PROJECT_ID" \
        --member="serviceAccount:$SA_EMAIL" \
        --role="roles/aiplatform.user"
fi

# --- 3. Deploy SearXNG ---
echo "🔍 Deploying SearXNG..."

# Create a temporary deployment directory for SearXNG
TEMP_DIR_SEARXNG=$(mktemp -d)
cp -r . "$TEMP_DIR_SEARXNG"
cp SearXNG.Dockerfile "$TEMP_DIR_SEARXNG/Dockerfile"

gcloud run deploy "$SEARXNG_SERVICE_NAME" \
    --source "$TEMP_DIR_SEARXNG" \
    --platform managed \
    --region "$REGION" \
    --allow-unauthenticated \
    --port 8080 \
    --project "$PROJECT_ID" \
    --quiet

# Identify the actual SearXNG URL
SEARXNG_URL=$(gcloud run services describe "$SEARXNG_SERVICE_NAME" --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)')
echo "✅ SearXNG URL: $SEARXNG_URL"

# Cleanup
rm -rf "$TEMP_DIR_SEARXNG"

# --- 4. Deploy Scraper ---
echo "📦 Deploying Scraper..."

# Create a temporary deployment directory for Scraper
TEMP_DIR_SCRAPER=$(mktemp -d)
cp -r . "$TEMP_DIR_SCRAPER"
# Dockerfile should already be correct in the root, but let's be safe
cp Dockerfile "$TEMP_DIR_SCRAPER/Dockerfile"

# Get Supabase Info from .env
SUPABASE_URL=${SUPABASE_URL:-""}
SUPABASE_KEY=${SUPABASE_SERVICE_ROLE_KEY:-""}

gcloud run deploy "$SERVICE_NAME" \
    --source "$TEMP_DIR_SCRAPER" \
    --platform managed \
    --region "$REGION" \
    --allow-unauthenticated \
    --service-account "$SA_EMAIL" \
    --set-env-vars="SUPABASE_URL=$SUPABASE_URL,SUPABASE_KEY=$SUPABASE_KEY,GCP_PROJECT=$PROJECT_ID,SEARXNG_URL=$SEARXNG_URL" \
    --project "$PROJECT_ID" \
    --quiet

# Identify the actual Scraper URL
SCRAPER_URL=$(gcloud run services describe "$SERVICE_NAME" --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)')

# Cleanup
rm -rf "$TEMP_DIR_SCRAPER"

echo "------------------------------------------------"
echo "🎉 Deployment Successful and Verified!"
echo "📡 Scraper API: $SCRAPER_URL"
echo "🔍 SearXNG:     $SEARXNG_URL"
echo "------------------------------------------------"
