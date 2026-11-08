# Remote state in the same bucket as foundation, own prefix (DR-046).
#   terraform init -backend-config="bucket=<project_id>-tfstate"
terraform {
  backend "gcs" {
    prefix = "platform"
  }
}
