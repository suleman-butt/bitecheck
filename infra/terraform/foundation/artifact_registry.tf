resource "google_artifact_registry_repository" "bitecheck" {
  project       = var.project_id
  location      = var.region
  repository_id = "bitecheck"
  description   = "BiteCheck container images, built by GitLab CI (${var.gitlab_project_path})"
  format        = "DOCKER"

  docker_config {
    # A pushed tag can never point to another image.
    immutable_tags = true
  }

  # 15 kept versions are far more than are ever deployed at once in this
  # project, so cleanup never removes a running image (DR-048).
  cleanup_policy_dry_run = var.cleanup_policy_dry_run

  cleanup_policies {
    id     = "keep-15-most-recent"
    action = "KEEP"
    most_recent_versions {
      keep_count = 15
    }
  }

  cleanup_policies {
    id     = "delete-untagged-after-7-days"
    action = "DELETE"
    condition {
      tag_state  = "UNTAGGED"
      older_than = "604800s"
    }
  }

  depends_on = [google_project_service.this]
}
