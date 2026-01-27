#!/bin/bash
set -e

# Configuration
PROJECT_ID="your-project-id"
REGION="us-central1"
SERVICE_NAME="networkly-api"
IMAGE_NAME="networkly-api"
TAG="${GITHUB_SHA:-latest}"

# Build
gcloud builds submit --tag "${REGION}-docker.pkg.dev/${PROJECT_ID}/cloud-run-source-deploy/${IMAGE_NAME}:${TAG}"

# Deploy
gcloud run deploy "${SERVICE_NAME}" \
  --image="${REGION}-docker.pkg.dev/${PROJECT_ID}/cloud-run-source-deploy/${IMAGE_NAME}:${TAG}" \
  --platform=managed \
  --region="${REGION}" \
  --service-account="${SERVICE_NAME}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --allow-unauthenticated # Or --no-allow-unauthenticated if internal only
