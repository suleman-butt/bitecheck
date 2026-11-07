data "google_project" "this" {
  project_id = var.project_id

  # Reading the project needs the Cloud Resource Manager API, which this module
  # enables itself. On a fresh project the read is deferred until after the APIs
  # are enabled; afterwards it happens at plan time as usual.
  depends_on = [google_project_service.this]
}

locals {
  services = concat(
    [
      "artifactregistry.googleapis.com",
      "iam.googleapis.com",
      "iamcredentials.googleapis.com",
      "sts.googleapis.com",
      "container.googleapis.com",
      "compute.googleapis.com",
      "cloudresourcemanager.googleapis.com",
    ],
    var.billing_account_id == "" ? [] : ["billingbudgets.googleapis.com"],
  )
}

resource "google_project_service" "this" {
  for_each = toset(local.services)

  project = var.project_id
  service = each.value

  # Disabling an API on destroy can break resources that other modules or
  # people still use; APIs cost nothing while enabled (DR-049).
  disable_on_destroy = false
}
