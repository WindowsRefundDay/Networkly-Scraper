#!/bin/bash
set -e

# Configuration
PROJECT_ID="your-project-id"
REGION="us-central1"
SERVICE_NAME="networkly-api"
SERVICE_URL="https://networkly-api-xyz-uc.a.run.app" # Replace with actual URL after deploy
JOB_NAME="networkly-daily-crawl"
SERVICE_ACCOUNT="networkly-scheduler-sa"

# Create service account
gcloud iam service-accounts create "${SERVICE_ACCOUNT}" \
    --display-name="Networkly Scheduler Service Account" || true

# Grant invoker role
gcloud run services add-iam-policy-binding "${SERVICE_NAME}" \
    --member="serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/run.invoker" \
    --region="${REGION}"

# Create scheduler job
gcloud scheduler jobs create http "${JOB_NAME}" \
    --schedule="0 2 * * *" \
    --uri="${SERVICE_URL}/api/v1/jobs/daily-crawl" \
    --http-method=POST \
    --oidc-service-account-email="${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --location="${REGION}" \
    --description="Trigger daily crawl of extracurricular opportunities"

echo "Cloud Scheduler job ${JOB_NAME} created successfully."
