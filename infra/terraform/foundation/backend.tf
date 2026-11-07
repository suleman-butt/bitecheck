# Remote state in the bucket created by ../bootstrap_state.sh (DR-046).
# The bucket name is project-specific and passed at init time:
#   terraform init -backend-config="bucket=<project_id>-tfstate"
terraform {
  backend "gcs" {
    prefix = "foundation"
  }
}
