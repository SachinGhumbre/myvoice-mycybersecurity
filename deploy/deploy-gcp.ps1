# Turnkey Google Cloud Run Deployment (PowerShell) for MyVoice MyCyberSecurity v2.1
# Usage:
#   .\deploy\deploy-gcp.ps1 -ProjectId "stable-ring-515218-r3"
#
param(
    [string]$ProjectId = "stable-ring-515218-r3",
    [string]$Region = "asia-south1"
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
Set-Location $RootDir
$Repo = "myvoice-repo"

Write-Host ">> 1/6 Enabling required Google Cloud APIs..." -ForegroundColor Cyan
gcloud services enable `
    run.googleapis.com `
    cloudbuild.googleapis.com `
    artifactregistry.googleapis.com `
    aiplatform.googleapis.com `
    speech.googleapis.com `
    texttospeech.googleapis.com `
    --project=$ProjectId

Write-Host ">> 2/6 Ensuring Artifact Registry repository ($Repo) exists..." -ForegroundColor Cyan
$ErrorActionPreference = "Continue"
gcloud artifacts repositories describe $Repo --location=$Region --project=$ProjectId 2>$null | Out-Null
$exists = $LASTEXITCODE -eq 0
$ErrorActionPreference = "Stop"
if (-not $exists) {
    gcloud artifacts repositories create $Repo `
        --repository-format=docker `
        --location=$Region `
        --description="MyVoice MyCyberSecurity container images" `
        --project=$ProjectId
}

Write-Host ">> 3/6 Granting Vertex AI permissions to Cloud Run compute service account..." -ForegroundColor Cyan
$ProjectNumber = (gcloud projects describe $ProjectId --format="value(projectNumber)").Trim()
$ComputeSa = "$ProjectNumber-compute@developer.gserviceaccount.com"
gcloud projects add-iam-policy-binding $ProjectId `
    --member="serviceAccount:$ComputeSa" `
    --role="roles/aiplatform.user" `
    --quiet | Out-Null

$BackendImage = "$Region-docker.pkg.dev/$ProjectId/$Repo/myvoice-backend:latest"
$FrontendImage = "$Region-docker.pkg.dev/$ProjectId/$Repo/myvoice-frontend:latest"

Write-Host ">> 4/6 Building & deploying Core Orchestrator + Gemini Live Bridge (myvoice-backend)..." -ForegroundColor Cyan
gcloud builds submit `
    --config=backend/cloudbuild.yaml `
    --substitutions="_IMAGE=$BackendImage" `
    --project=$ProjectId `
    .

gcloud run deploy myvoice-backend `
    --image=$BackendImage `
    --region=$Region `
    --allow-unauthenticated `
    --memory=1Gi `
    --cpu=1 `
    --timeout=3600 `
    --session-affinity `
    --set-env-vars="GOOGLE_CLOUD_PROJECT=$ProjectId,GOOGLE_CLOUD_REGION=$Region,VERTEX_PROJECT=$ProjectId,VERTEX_LOCATION=global,GEMINI_MODEL=gemini-3-flash-preview,GEMINI_LIVE_LOCATION=us-central1,GEMINI_LIVE_MODEL=gemini-live-2.5-flash-native-audio,USE_VERTEX_AI=true" `
    --project=$ProjectId `
    --quiet

$BackendUrl = (gcloud run services describe myvoice-backend --region=$Region --project=$ProjectId --format="value(status.url)").Trim()
Write-Host "   Backend Live:   $BackendUrl" -ForegroundColor Green

Write-Host ">> 5/6 Building Next.js Officer Voice Console with baked NEXT_PUBLIC_API_URL..." -ForegroundColor Cyan
gcloud builds submit `
    --config=frontend/cloudbuild.yaml `
    --substitutions="_IMAGE=$FrontendImage,_NEXT_PUBLIC_API_URL=$BackendUrl" `
    --project=$ProjectId `
    ./frontend

Write-Host ">> 6/6 Deploying Next.js Officer Voice Console (myvoice-frontend)..." -ForegroundColor Cyan
gcloud run deploy myvoice-frontend `
    --image=$FrontendImage `
    --region=$Region `
    --allow-unauthenticated `
    --memory=1Gi `
    --cpu=1 `
    --project=$ProjectId `
    --quiet

$FrontendUrl = (gcloud run services describe myvoice-frontend --region=$Region --project=$ProjectId --format="value(status.url)").Trim()
Write-Host ""
Write-Host "==================================================================" -ForegroundColor Green
Write-Host " MyVoice MyCyberSecurity v2.1 Deployed Successfully!" -ForegroundColor Green
Write-Host " Web Voice Console: $FrontendUrl" -ForegroundColor Yellow
Write-Host " Backend API Docs:  $BackendUrl/docs" -ForegroundColor Yellow
Write-Host " ROI Metrics API:   $BackendUrl/api/metrics" -ForegroundColor Yellow
Write-Host "==================================================================" -ForegroundColor Green
