<#
.SYNOPSIS
  Remove the Cloud Run resources created by deploy.ps1.
.DESCRIPTION
  Deletes the Cloud Run service, the cloud-run-source-deploy Artifact Registry
  repository (this removes ALL images in it, including any from other source deploys
  in that region), and the run-sources-<project>-<region> source staging bucket.
  Optionally removes the IAM bindings added by setup.ps1.
  Enabled APIs are left on (no cost while unused).
.EXAMPLE
  ./cleanup.ps1 -ProjectId my-project-id
  ./cleanup.ps1 -ProjectId my-project-id -RemoveIamBindings
#>
param(
    [Parameter(Mandatory)][string]$ProjectId,
    [string]$Region = 'us-east1',
    [string]$ServiceName = 'bloggeragent',
    [switch]$RemoveIamBindings
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

Write-Host "Deleting Cloud Run service $ServiceName..."
gcloud run services delete $ServiceName --project $ProjectId --region $Region --quiet

Write-Host 'Deleting Artifact Registry repository cloud-run-source-deploy...'
gcloud artifacts repositories delete cloud-run-source-deploy --project $ProjectId --location $Region --quiet

# Source deploys also upload the source zip to an auto-created staging bucket.
$sourceBucket = "gs://run-sources-$ProjectId-$Region"
if (gcloud storage buckets list --project $ProjectId --filter="name=run-sources-$ProjectId-$Region" --format="value(name)") {
    Write-Host "Deleting source staging bucket $sourceBucket..."
    gcloud storage rm --recursive $sourceBucket --quiet
}

if ($RemoveIamBindings) {
    $projectNumber = gcloud projects describe $ProjectId --format="value(projectNumber)"
    $serviceAccount = "serviceAccount:$projectNumber-compute@developer.gserviceaccount.com"
    foreach ($role in 'roles/cloudbuild.builds.builder', 'roles/aiplatform.user') {
        Write-Host "Removing $role from the default compute service account..."
        gcloud projects remove-iam-policy-binding $ProjectId --member $serviceAccount --role $role --condition=None --format=none
    }
}
Write-Host 'Cleanup complete.'
