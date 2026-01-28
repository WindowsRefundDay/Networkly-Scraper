#!/bin/bash
set -euo pipefail

REGION="${REGION:-us-central1}"
PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project)}"
SERVICE_NAME="${SERVICE_NAME:-networkly-scraper}"
JOB_NAME="networkly-daily-crawl"

SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
  --region="$REGION" \
  --format="value(status.url)" 2>/dev/null || echo "")

if [ -z "$SERVICE_URL" ]; then
  echo "ERROR: Could not find Cloud Run service '$SERVICE_NAME' in region '$REGION'"
  echo "Make sure the service is deployed first."
  exit 1
fi

TARGET_URL="${SERVICE_URL}/api/v1/jobs/daily-crawl"

SERVICE_ACCOUNT="${SERVICE_NAME}-scheduler@${PROJECT_ID}.iam.gserviceaccount.com"

if ! gcloud iam service-accounts describe "$SERVICE_ACCOUNT" --project="$PROJECT_ID" &>/dev/null; then
  echo "Creating service account: $SERVICE_ACCOUNT"
  gcloud iam service-accounts create "${SERVICE_NAME}-scheduler" \
    --display-name="Networkly Scheduler Service Account" \
    --project="$PROJECT_ID"
  
  gcloud run services add-iam-policy-binding "$SERVICE_NAME" \
    --region="$REGION" \
    --member="serviceAccount:$SERVICE_ACCOUNT" \
    --role="roles/run.invoker"
fi

EXISTING_JOB=$(gcloud scheduler jobs list \
  --location="$REGION" \
  --filter="name:$JOB_NAME" \
  --format="value(name)" 2>/dev/null || echo "")

if [ -n "$EXISTING_JOB" ]; then
  echo "Updating existing scheduler job: $JOB_NAME"
  gcloud scheduler jobs update http "$JOB_NAME" \
    --location="$REGION" \
    --schedule="0 6 * * *" \
    --uri="$TARGET_URL" \
    --http-method=POST \
    --oidc-service-account-email="$SERVICE_ACCOUNT" \
    --oidc-token-audience="$SERVICE_URL"
else
  echo "Creating new scheduler job: $JOB_NAME"
  gcloud scheduler jobs create http "$JOB_NAME" \
    --location="$REGION" \
    --schedule="0 6 * * *" \
    --uri="$TARGET_URL" \
    --http-method=POST \
    --oidc-service-account-email="$SERVICE_ACCOUNT" \
    --oidc-token-audience="$SERVICE_URL"
fi

echo ""
echo "Cloud Scheduler job configured successfully!"
echo "  Job Name: $JOB_NAME"
echo "  Schedule: 0 6 * * * (6 AM UTC daily)"
echo "  Target: $TARGET_URL"
echo ""
echo "To test manually:"
echo "  gcloud scheduler jobs run $JOB_NAME --location=$REGION"
