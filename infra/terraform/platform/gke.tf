# GKE Autopilot: Google manages nodes, scaling, upgrades and node security;
# billing is per pod resource request.

# Accepted: public control-plane endpoint without authorised networks; GitLab.com
# runners have no fixed IP ranges. Access is protected by IAM (DR-061).
#trivy:ignore:GCP-0061
resource "google_container_cluster" "bitecheck" {
  project  = var.project_id
  name     = var.cluster_name
  location = var.region # regional control plane

  enable_autopilot = true

  release_channel {
    channel = "REGULAR"
  }

  # Autopilot nodes run as the dedicated node service account (DR-059).
  cluster_autoscaling {
    auto_provisioning_defaults {
      service_account = google_service_account.gke_nodes.email
      oauth_scopes    = ["https://www.googleapis.com/auth/cloud-platform"]
    }
  }

  # False on purpose: the platform is destroyed and recreated with Terraform
  # (DR-060). Production-grade setups keep this true.
  deletion_protection = var.deletion_protection

  # Nodes must be allowed to write logs and pull images before the first
  # node comes up; otherwise the first pods fail with image-pull errors.
  depends_on = [
    google_project_iam_member.gke_nodes_default,
    google_artifact_registry_repository_iam_member.gke_nodes_reader,
  ]
}
