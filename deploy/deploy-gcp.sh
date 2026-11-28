#!/usr/bin/env bash
# Turnkey Google Cloud Run Deployment (asia-south1 Mumbai) for MyVoice MyCyberSecurity v2.1
# - Keyless Vertex AI authentication via Cloud Run IAM Service Account (no hardcoded API keys!)
# - Builds backend with backend/Dockerfile + frontend with baked NEXT_PUBLIC_API_URL
# - Enables WebSocket streaming (--timeout=3600 --session-affinity) for Gemini Live (/ws/live)
#
# Usage:
#   GCP_PROJECT=stable-ring-515218-r3 ./deploy/deploy-gcp.sh
#
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PROJECT_ID="${GCP_PROJECT:-$(gcloud config get-value project 2>/dev/null || echo '')}"
REGION="${GCP_REGION:-asia-south1}"
REPO="myvoice-repo"

if [ -z "$PROJECT_ID" ]; then
  echo "Usage: GCP_PROJECT=<project-id> ./deploy/deploy-gcp.sh"
  exit 1
fi

echo ">> 1/6 Enabling required Google Cloud APIs..."
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  aiplatform.googleapis.com \
  speech.googleapis.com \
  texttospeech.googleapis.com \
  --project="$PROJECT_ID"

echo ">> 2/6 Ensuring Artifact Registry repository (${REPO}) exists..."
gcloud artifacts repositories describe "$REPO" --location="$REGION" --project="$PROJECT_ID" >/dev/null 2>&1 || \
  gcloud artifacts repositories create "$REPO" \
    --repository-format=docker \
    --location="$REGION" \
    --description="MyVoice MyCyberSecurity container images" \
    --project="$PROJECT_ID"

echo ">> 3/6 Granting Vertex AI & Speech permissions to Cloud Run compute service account..."
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
COMPUTE_SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${COMPUTE_SA}" \
  --role="roles/aiplatform.user" \
  --quiet >/dev/null

BACKEND_IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/myvoice-backend:latest"
FRONTEND_IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/myvoice-frontend:latest"

echo ">> 4/6 Building & deploying Core Orchestrator + Gemini Live Bridge (myvoice-backend)..."
gcloud builds submit \
  --config=backend/cloudbuild.yaml \
  --substitutions="_IMAGE=${BACKEND_IMAGE}" \
  --project="$PROJECT_ID" \
  .

gcloud run deploy myvoice-backend \
  --image="$BACKEND_IMAGE" \
  --region="$REGION" \
  --allow-unauthenticated \
  --memory=1Gi \
  --cpu=1 \
  --timeout=3600 \
  --session-affinity \
  --set-env-vars="GOOGLE_CLOUD_PROJECT=${PROJECT_ID},GOOGLE_CLOUD_REGION=${REGION},VERTEX_PROJECT=${PROJECT_ID},VERTEX_LOCATION=global,GEMINI_MODEL=gemini-3-flash-preview,GEMINI_LIVE_LOCATION=us-central1,GEMINI_LIVE_MODEL=gemini-live-2.5-flash-native-audio,USE_VERTEX_AI=true" \
  --project="$PROJECT_ID" \
  --quiet

BACKEND_URL="$(gcloud run services describe myvoice-backend --region="$REGION" --project="$PROJECT_ID" --format='value(status.url)')"
echo "   Backend Live:   $BACKEND_URL"
echo "   Gemini Live WS: ${BACKEND_URL/https:/wss:}/ws/live"

echo ">> 5/6 Building Next.js Officer Voice Console with baked NEXT_PUBLIC_API_URL..."
gcloud builds submit \
  --config=frontend/cloudbuild.yaml \
  --substitutions="_IMAGE=${FRONTEND_IMAGE},_NEXT_PUBLIC_API_URL=${BACKEND_URL}" \
  --project="$PROJECT_ID" \
  ./frontend

echo ">> 6/6 Deploying Next.js Officer Voice Console (myvoice-frontend)..."
gcloud run deploy myvoice-frontend \
  --image="$FRONTEND_IMAGE" \
  --region="$REGION" \
  --allow-unauthenticated \
  --memory=1Gi \
  --cpu=1 \
  --project="$PROJECT_ID" \
  --quiet

FRONTEND_URL="$(gcloud run services describe myvoice-frontend --region="$REGION" --project="$PROJECT_ID" --format='value(status.url)')"
echo ""
echo "=================================================================="
echo " MyVoice MyCyberSecurity v2.1 Deployed Successfully!"
echo " Web Voice Console: $FRONTEND_URL"
echo " Backend API Docs:  ${BACKEND_URL}/docs"
echo " ROI Metrics API:   ${BACKEND_URL}/api/metrics"
echo "=================================================================="
