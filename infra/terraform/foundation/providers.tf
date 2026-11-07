# Credentials: the owner's Application Default Credentials
# (gcloud auth application-default login). No service-account keys.
provider "google" {
  project = var.project_id
  region  = var.region

  # Bill API quota to this project instead of the ADC client's project. The
  # Billing Budgets API refuses user credentials without a quota project.
  user_project_override = true
  billing_project       = var.project_id
}
