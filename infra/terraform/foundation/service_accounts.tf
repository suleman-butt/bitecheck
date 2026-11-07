# Two CI identities with least privilege. Only additive *_iam_member resources:
# *_iam_policy / *_iam_binding would replace existing bindings (DR-050).

locals {
  # Every CI job of the GitLab project that passed the provider's attribute condition.
  gitlab_principal_set = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.gitlab.name}/attribute.project_id/${var.gitlab_project_id}"
}

resource "google_service_account" "ci_publisher" {
  project      = var.project_id
  account_id   = "bitecheck-ci-publisher"
  display_name = "BiteCheck CI publisher"
  description  = "Pushes and tags images in Artifact Registry (GitLab CI, image:publish and release:retag)."

  depends_on = [google_project_service.this]
}

resource "google_service_account" "ci_deployer" {
  project      = var.project_id
  account_id   = "bitecheck-ci-deployer"
  display_name = "BiteCheck CI deployer"
  description  = "Deploys to GKE (GitLab CI, deploy and rollback jobs)."

  depends_on = [google_project_service.this]
}

resource "google_artifact_registry_repository_iam_member" "publisher_writer" {
  project    = var.project_id
  location   = google_artifact_registry_repository.bitecheck.location
  repository = google_artifact_registry_repository.bitecheck.name
  role       = "roles/artifactregistry.writer"
  member     = google_service_account.ci_publisher.member
}

resource "google_project_iam_member" "deployer_container_developer" {
  project = var.project_id
  role    = "roles/container.developer"
  member  = google_service_account.ci_deployer.member
}

resource "google_artifact_registry_repository_iam_member" "deployer_reader" {
  project    = var.project_id
  location   = google_artifact_registry_repository.bitecheck.location
  repository = google_artifact_registry_repository.bitecheck.name
  role       = "roles/artifactregistry.reader"
  member     = google_service_account.ci_deployer.member
}

resource "google_service_account_iam_member" "publisher_wif" {
  service_account_id = google_service_account.ci_publisher.name
  role               = "roles/iam.workloadIdentityUser"
  member             = local.gitlab_principal_set
}

resource "google_service_account_iam_member" "deployer_wif" {
  service_account_id = google_service_account.ci_deployer.name
  role               = "roles/iam.workloadIdentityUser"
  member             = local.gitlab_principal_set
}
