#!/bin/bash
# Networkly Scraper & SearXNG - Unified Deployment Script
# Deploys SearXNG and the Scraper FastAPI app to Google Cloud Run.

set -e

# --- Configuration ---
REGION="us-central1"
SERVICE_NAME="networkly-scraper"
SEARXNG_SERVICE_NAME="searxng"
SA_NAME="networkly-scraper-sa"

echo "🚀 Starting Networkly Backend Deployment..."

# --- 1. Prerequisites Check ---
if ! command -v gcloud &> /dev/null; then
    echo "❌ Error: gcloud CLI not found."
    exit 1
fi

# Load variables from .env
if [ -f .env ]; then
    echo "📝 Loading environment variables from .env..."
    while IFS= read -r line || [[ -n "$line" ]]; do
        if [[ ! "$line" =~ ^# ]] && [[ "$line" =~ = ]]; then
            key=$(echo "$line" | cut -d '=' -f 1)
            value=$(echo "$line" | cut -d '=' -f 2- | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//")
            export "$key"="$value"
        fi
    done < .env
fi

# Detect/Set Project ID
PROJECT_ID=${GCP_PROJECT_ID:-${GCP_PROJECT:-$(gcloud config get-value project 2>/dev/null)}}
if [ -z "$PROJECT_ID" ] || [ "$PROJECT_ID" == "(unset)" ]; then
    echo "❌ Error: No GCP Project ID found."
    exit 1
fi
echo "✅ Using Project ID: $PROJECT_ID"

# --- 2. Enable Required APIs ---
echo "🔗 Enabling required Google Cloud APIs..."
gcloud services enable \
    run.googleapis.com \
    artifactregistry.googleapis.com \
    cloudbuild.googleapis.com \
    aiplatform.googleapis.com \
    --project="$PROJECT_ID"

# --- 3. IAM / Service Account Setup ---
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
if ! gcloud iam service-accounts describe "$SA_EMAIL" --project="$PROJECT_ID" &> /dev/null; then
    echo "👤 Creating Service Account: $SA_NAME"
    gcloud iam service-accounts create "$SA_NAME" --project="$PROJECT_ID"
fi

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:$SA_EMAIL" \
    --role="roles/aiplatform.user" > /dev/null

# --- 4. Deploy SearXNG ---
echo "🔍 Deploying SearXNG..."
# Backup existing Dockerfile
if [ -f "Dockerfile" ]; then mv Dockerfile Dockerfile.bak; fi

# Create a temporary Dockerfile for SearXNG that includes the settings
cat > Dockerfile <<EOF
FROM searxng/searxng:latest
COPY searxng/settings.yml /etc/searxng/settings.yml
ENV SEARXNG_SETTINGS_PATH=/etc/searxng/settings.yml
ENV SEARXNG_SECRET_KEY=n3tw0rkly_s3cr3t_k3y_2026
EOF

# Ensure settings.yml exists
if [ ! -f "searxng/settings.yml" ]; then
    echo "⚠️  Warning: searxng/settings.yml not found. Creating a default one..."
    mkdir -p searxng
    cat > searxng/settings.yml <<EOL
use_default_settings: true
server:
  secret_key: "n3tw0rkly_s3cr3t_k3y_2026"
  limiter: false
search:
  formats:
    - html
    - json
EOL
fi

gcloud run deploy "$SEARXNG_SERVICE_NAME" \
    --source . \
    --platform managed \
    --region "$REGION" \
    --allow-unauthenticated \
    --port 8080 \
    --project "$PROJECT_ID" \
    --quiet

rm Dockerfile
if [ -f "Dockerfile.bak" ]; then mv Dockerfile.bak Dockerfile; fi

SEARXNG_URL_FINAL=$(gcloud run services describe "$SEARXNG_SERVICE_NAME" --region="$REGION" --project="$PROJECT_ID" --format='value(status.url)')
echo "🔗 SearXNG URL: $SEARXNG_URL_FINAL"

# --- 5. Deploy Scraper ---
echo "📦 Deploying Scraper..."
# Use SUPABASE_KEY if SERVICE_ROLE_KEY is missing
SB_KEY=${SUPABASE_SERVICE_ROLE_KEY:-$SUPABASE_KEY}

gcloud run deploy "$SERVICE_NAME" \
    --source . \
    --region "$REGION" \
    --service-account "$SA_EMAIL" \
    --allow-unauthenticated \
    --project "$PROJECT_ID" \
    --set-env-vars="SUPABASE_URL=${SUPABASE_URL},SUPABASE_KEY=${SB_KEY},GCP_PROJECT=${PROJECT_ID},SEARXNG_URL=${SEARXNG_URL_FINAL},DISCOVERY_API_TOKEN=${DISCOVERY_API_TOKEN}" \
    --quiet

# --- 6. Summary ---
SCRAPER_URL=$(gcloud run services describe "$SERVICE_NAME" --region="$REGION" --project="$PROJECT_ID" --format='value(status.url)')

echo ""
echo "------------------------------------------------"
echo "🎉 Deployment Successful!"
echo "📡 Scraper API: $SCRAPER_URL"
echo "🔍 SearXNG:     $SEARXNG_URL_FINAL"
echo "------------------------------------------------"
echo ""
echo "👉 Update your Frontend .env with SCRAPER_API_URL=$SCRAPER_URL"
echo "------------------------------------------------"
