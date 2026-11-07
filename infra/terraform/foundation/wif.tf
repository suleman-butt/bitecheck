# Keyless access from GitLab CI: jobs exchange their OIDC ID token for short-lived
# Google credentials (DR-047).

resource "google_iam_workload_identity_pool" "gitlab" {
  project                   = var.project_id
  workload_identity_pool_id = "gitlab-pool"
  display_name              = "GitLab CI"
  description               = "OIDC tokens from GitLab.com CI jobs of ${var.gitlab_project_path}"

  depends_on = [google_project_service.this]
}

resource "google_iam_workload_identity_pool_provider" "gitlab_com" {
  project                            = var.project_id
  workload_identity_pool_id          = google_iam_workload_identity_pool.gitlab.workload_identity_pool_id
  workload_identity_pool_provider_id = "gitlab-com"
  display_name                       = "gitlab.com"

  oidc {
    issuer_uri        = "https://gitlab.com"
    allowed_audiences = ["https://gitlab.com"]
  }

  attribute_mapping = {
    "google.subject"          = "assertion.sub"
    "attribute.project_id"    = "assertion.project_id"
    "attribute.project_path"  = "assertion.project_path"
    "attribute.ref"           = "assertion.ref"
    "attribute.ref_protected" = "assertion.ref_protected"
    "attribute.ref_type"      = "assertion.ref_type"
  }

  # Only this project (by its numeric ID, which survives renames and moves) and
  # only protected refs. Google rejects every other token at the exchange.
  attribute_condition = "assertion.project_id == \"${var.gitlab_project_id}\" && assertion.ref_protected == \"true\""
}
