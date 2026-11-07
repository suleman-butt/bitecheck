# Values for the GitLab CI/CD variables (all Protected). None of them is a secret.

output "gcp_project_id" {
  description = "GitLab variable GCP_PROJECT_ID"
  value       = var.project_id
}

output "gcp_project_number" {
  description = "GitLab variable GCP_PROJECT_NUMBER"
  value       = data.google_project.this.number
}

output "gcp_region" {
  description = "GitLab variable GCP_REGION"
  value       = var.region
}

output "gcp_wif_provider" {
  description = "GitLab variable GCP_WIF_PROVIDER (full resource name)"
  value       = google_iam_workload_identity_pool_provider.gitlab_com.name
}

output "gcp_sa_publisher" {
  description = "GitLab variable GCP_SA_PUBLISHER"
  value       = google_service_account.ci_publisher.email
}

output "gcp_sa_deployer" {
  description = "GitLab variable GCP_SA_DEPLOYER"
  value       = google_service_account.ci_deployer.email
}

output "artifact_registry_repo_url" {
  description = "Docker host and path of the repository"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.bitecheck.repository_id}"
}

output "image_repo" {
  description = "Image path used by the pipeline (IMAGE_REPO, derived in CI)"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.bitecheck.repository_id}/bitecheck"
}
