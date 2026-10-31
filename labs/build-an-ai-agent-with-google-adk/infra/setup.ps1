<#
.SYNOPSIS
  One-time project prep for deploying the ADK blogger agent to Cloud Run.
.DESCRIPTION
  Enables Cloud Run, Artifact Registry, Cloud Build, and Vertex AI (the codelab
  omits Vertex AI, which the deployed agent needs: GOOGLE_GENAI_USE_VERTEXAI=TRUE), then grants the default
  compute service account the roles needed for source builds (Cloud Build) and
  for calling Gemini on Vertex AI without an API key.
  Does not change the active gcloud configuration; every call passes --project.
.EXAMPLE
  ./setup.ps1 -ProjectId my-project-id
#>
param(
    [Parameter(Mandatory)][string]$ProjectId
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

Write-Host "Enabling required APIs in $ProjectId..."
gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com aiplatform.googleapis.com --project $ProjectId

$projectNumber = gcloud projects describe $ProjectId --format="value(projectNumber)"
$serviceAccount = "serviceAccount:$projectNumber-compute@developer.gserviceaccount.com"

foreach ($role in 'roles/cloudbuild.builds.builder', 'roles/aiplatform.user') {
    Write-Host "Granting $role to the default compute service account..."
    gcloud projects add-iam-policy-binding $ProjectId --member $serviceAccount --role $role --condition=None --format=none
}
Write-Host 'Setup complete.'
