#!/usr/bin/env bash
# Creates the Terraform state bucket gs://<GCP_PROJECT_ID>-tfstate once (SPEC-04 §4).
# Terraform cannot create the bucket that holds its own state (DR-046).
# Idempotent: if the bucket exists, it only prints its settings.
#
# Usage: GCP_PROJECT_ID=<project> infra/terraform/bootstrap_state.sh
set -euo pipefail

project="${GCP_PROJECT_ID:?set GCP_PROJECT_ID to the Google Cloud project ID}"
location="europe-west3"
bucket="gs://${project}-tfstate"
keep_noncurrent_versions=10

echo "==> Project ${project}, bucket ${bucket}, location ${location}"

echo "==> Enabling the Cloud Storage API (no-op if already enabled)"
gcloud services enable storage.googleapis.com --project "${project}"

if gcloud storage buckets describe "${bucket}" --project "${project}" > /dev/null 2>&1; then
  echo "==> ${bucket} already exists, nothing to change"
else
  echo "==> Creating ${bucket}"
  gcloud storage buckets create "${bucket}" \
    --project "${project}" \
    --location "${location}" \
    --uniform-bucket-level-access \
    --public-access-prevention

  echo "==> Enabling object versioning"
  gcloud storage buckets update "${bucket}" --versioning

  echo "==> Lifecycle rule: keep only the ${keep_noncurrent_versions} newest non-current versions"
  lifecycle_file="$(mktemp)"
  trap 'rm -f "${lifecycle_file}"' EXIT
  cat > "${lifecycle_file}" << EOF
{
  "rule": [
    {
      "action": { "type": "Delete" },
      "condition": { "isLive": false, "numNewerVersions": ${keep_noncurrent_versions} }
    }
  ]
}
EOF
  gcloud storage buckets update "${bucket}" --lifecycle-file="${lifecycle_file}"
fi

echo "==> Current settings"
gcloud storage buckets describe "${bucket}" \
  --format="yaml(name,location,versioning_enabled,uniform_bucket_level_access,public_access_prevention,lifecycle_config)"
