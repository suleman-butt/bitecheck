# Dedicated identity for the cluster's nodes instead of the Compute Engine
# default service account, which has the broad Editor role (DR-059).
# Only additive *_iam_member resources (DR-050).

resource "google_service_account" "gke_nodes" {
  project      = var.project_id
  account_id   = "bitecheck-gke-nodes"
  display_name = "BiteCheck GKE nodes"
  description  = "Node identity of the GKE Autopilot cluster ${var.cluster_name}: logs, metrics, image pulls."
}

# Google's minimal predefined role for GKE nodes (logging, monitoring, metadata).
resource "google_project_iam_member" "gke_nodes_default" {
  project = var.project_id
  role    = "roles/container.defaultNodeServiceAccount"
  member  = google_service_account.gke_nodes.member
}

# Pull images from the bitecheck repository only, not from every repository.
resource "google_artifact_registry_repository_iam_member" "gke_nodes_reader" {
  project    = var.project_id
  location   = var.region
  repository = var.artifact_registry_repository
  role       = "roles/artifactregistry.reader"
  member     = google_service_account.gke_nodes.member
}
