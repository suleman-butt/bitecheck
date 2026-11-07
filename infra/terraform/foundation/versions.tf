terraform {
  # Exact pins (DR-031). Upgrades are a deliberate change in a merge request.
  required_version = "= 1.16.7"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "= 8.8.1"
    }
  }
}
