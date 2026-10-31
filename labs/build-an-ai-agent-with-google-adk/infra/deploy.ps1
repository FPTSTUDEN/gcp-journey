<#
.SYNOPSIS
  Deploy the ADK blogger agent (with the ADK Web UI) to Cloud Run.
.DESCRIPTION
  `adk deploy cloud_run` copies the whole agent folder into the image. To keep the
  local .env (API key, local MODEL override) and .venv out of the container, this
  script stages only the agent source files in a temp folder and deploys from there.
  The deployed service uses Vertex AI (service-account auth), not an API key.
  Run ./setup.ps1 once per project first.
.EXAMPLE
  ./deploy.ps1 -ProjectId my-project-id
#>
param(
    [Parameter(Mandatory)][string]$ProjectId,
    [string]$Region = 'us-east1',
    [string]$ServiceName = 'bloggeragent',
    [string]$Model = 'gemini-3.5-flash',
    [string]$GeminiLocation = 'global'
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

$agentDir = Join-Path $PSScriptRoot '..\bloggeragent' | Resolve-Path
$adk = Join-Path $agentDir '.venv\Scripts\adk.exe'
if (-not (Test-Path $adk)) { throw "ADK CLI not found at $adk. Create the venv and install requirements first." }

# Stage a clean copy: the folder name becomes the ADK app name.
$stageRoot = Join-Path $env:TEMP "adk-deploy-$ServiceName"
$stageAgent = Join-Path $stageRoot 'bloggeragent'
if (Test-Path $stageRoot) { Remove-Item -Recurse -Force $stageRoot }
New-Item -ItemType Directory -Path $stageAgent | Out-Null
foreach ($file in 'agent.py', '__init__.py', 'requirements.txt') {
    Copy-Item (Join-Path $agentDir $file) $stageAgent
}

try {
    Write-Host "Deploying $ServiceName to Cloud Run in $Region (model: $Model)..."
    # --quiet accepts creation of the cloud-run-source-deploy Artifact Registry repo;
    # --allow-unauthenticated makes the Web UI publicly reachable (codelab behavior).
    & $adk deploy cloud_run `
        --project=$ProjectId `
        --region=$Region `
        --service_name=$ServiceName `
        --with_ui `
        $stageAgent `
        -- `
        --set-env-vars "GOOGLE_GENAI_USE_VERTEXAI=TRUE,MODEL=$Model,GOOGLE_CLOUD_LOCATION=$GeminiLocation" `
        --allow-unauthenticated `
        --quiet
}
finally {
    Remove-Item -Recurse -Force $stageRoot -ErrorAction SilentlyContinue
}

$url = gcloud run services describe $ServiceName --project $ProjectId --region $Region --format="value(status.url)"
Write-Host "Service URL: $url"
