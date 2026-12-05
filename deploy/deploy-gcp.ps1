# Turnkey Hardened Google Cloud Run Deployment (PowerShell) for MyVoice MyCyberSecurity v2.2
# Deploys as separate Cloud Run services (myvoice-backend + myvoice-frontend) with:
# - Mandatory X-API-Key protection, strict CORS, per-IP DDoS rate limits & daily AI/TTS cost caps
# - Cloud Run --max-instances=2 & --concurrency=40 billing protection
# - Indian-style Chirp 3 HD + Gemini 2.5 Flash TTS + Gemini Live Native Audio + edge-tts fallback
#
# Usage:
#   .\deploy\deploy-gcp.ps1 -ProjectId "stable-ring-515218-r3"
#
param(
    [string]$ProjectId = "stable-ring-515218-r3",
    [string]$Region = "asia-south1",
    [string]$ApiAccessKey = ""
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
Set-Location $RootDir
$Repo = "myvoice-repo"

if (-not $ApiAccessKey) {
    $bytes = New-Object byte[] 24
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $ApiAccessKey = "mv_" + ([System.BitConverter]::ToString($bytes).Replace("-", "").ToLower())
}

Write-Host ">> 1/7 Enabling required Google Cloud APIs..." -ForegroundColor Cyan
gcloud services enable `
    run.googleapis.com `
    cloudbuild.googleapis.com `
    artifactregistry.googleapis.com `
    aiplatform.googleapis.com `
    speech.googleapis.com `
    texttospeech.googleapis.com `
    --project=$ProjectId

Write-Host ">> 2/7 Ensuring Artifact Registry repository ($Repo) exists..." -ForegroundColor Cyan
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

Write-Host ">> 3/7 Granting Vertex AI permissions to Cloud Run compute service account..." -ForegroundColor Cyan
$ProjectNumber = (gcloud projects describe $ProjectId --format="value(projectNumber)").Trim()
$ComputeSa = "$ProjectNumber-compute@developer.gserviceaccount.com"
gcloud projects add-iam-policy-binding $ProjectId `
    --member="serviceAccount:$ComputeSa" `
    --role="roles/aiplatform.user" `
    --quiet | Out-Null

$BackendImage = "$Region-docker.pkg.dev/$ProjectId/$Repo/myvoice-backend:latest"
$FrontendImage = "$Region-docker.pkg.dev/$ProjectId/$Repo/myvoice-frontend:latest"

Write-Host ">> 4/7 Building & deploying hardened Core Orchestrator + Gemini Live Bridge (myvoice-backend)..." -ForegroundColor Cyan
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
    --max-instances=2 `
    --concurrency=40 `
    --timeout=3600 `
    --session-affinity `
    --set-env-vars="GOOGLE_CLOUD_PROJECT=$ProjectId,GOOGLE_CLOUD_REGION=$Region,VERTEX_PROJECT=$ProjectId,VERTEX_LOCATION=global,GEMINI_MODEL=gemini-3-flash-preview,GEMINI_LIVE_LOCATION=us-central1,GEMINI_LIVE_MODEL=gemini-live-2.5-flash-native-audio,USE_VERTEX_AI=true,API_ACCESS_KEY=$ApiAccessKey,RATE_LIMIT_GENERAL_PER_MIN=120,RATE_LIMIT_AI_PER_MIN=35,RATE_LIMIT_AUTH_PER_MIN=20,RATE_LIMIT_VOICE_PER_MIN=40,QUOTA_AI_PER_IP_HOUR=120,QUOTA_TTS_PER_IP_HOUR=120,QUOTA_GEMINI_DAILY_GLOBAL=600,QUOTA_TTS_DAILY_GLOBAL=600,MAX_CONCURRENT_LIVE_WS=4,MAX_LIVE_WS_PER_IP=2" `
    --project=$ProjectId `
    --quiet

$BackendUrl = (gcloud run services describe myvoice-backend --region=$Region --project=$ProjectId --format="value(status.url)").Trim()
Write-Host "   Backend Live:   $BackendUrl" -ForegroundColor Green

Write-Host ">> 5/7 Building Next.js Officer Voice Console with baked NEXT_PUBLIC_API_URL & API Key..." -ForegroundColor Cyan
gcloud builds submit `
    --config=frontend/cloudbuild.yaml `
    --substitutions="_IMAGE=$FrontendImage,_NEXT_PUBLIC_API_URL=$BackendUrl,_NEXT_PUBLIC_API_KEY=$ApiAccessKey" `
    --project=$ProjectId `
    ./frontend

Write-Host ">> 6/7 Deploying Next.js Officer Voice Console (myvoice-frontend, --max-instances=2)..." -ForegroundColor Cyan
gcloud run deploy myvoice-frontend `
    --image=$FrontendImage `
    --region=$Region `
    --allow-unauthenticated `
    --memory=512Mi `
    --cpu=1 `
    --max-instances=2 `
    --project=$ProjectId `
    --quiet

$FrontendUrl = (gcloud run services describe myvoice-frontend --region=$Region --project=$ProjectId --format="value(status.url)").Trim()

Write-Host ">> 7/7 Locking strict CORS ALLOWED_ORIGINS on myvoice-backend to $FrontendUrl..." -ForegroundColor Cyan
gcloud run services update myvoice-backend `
    --region=$Region `
    --update-env-vars="ALLOWED_ORIGINS=$FrontendUrl" `
    --project=$ProjectId `
    --quiet

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Green
Write-Host " MyVoice MyCyberSecurity v2.2 Deployed Successfully!" -ForegroundColor Green
Write-Host " Web Voice Console: $FrontendUrl" -ForegroundColor Yellow
Write-Host " Backend API Docs:  $BackendUrl/docs" -ForegroundColor Yellow
Write-Host " Health & Security: $BackendUrl/api/health" -ForegroundColor Yellow
Write-Host "==================================================================" -ForegroundColor Green
