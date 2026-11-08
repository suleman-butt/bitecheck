# Inputs from foundation are passed as plain variables, not through
# terraform_remote_state (DR-058).

variable "project_id" {
  description = "Google Cloud project ID that hosts BiteCheck."
  type        = string
}

variable "region" {
  description = "Region of the cluster (data residency: Frankfurt)."
  type        = string
  default     = "europe-west3"
}

variable "cluster_name" {
  description = "Name of the GKE Autopilot cluster (GitLab variable GKE_CLUSTER_NAME)."
  type        = string
  default     = "bitecheck"
}

variable "artifact_registry_repository" {
  description = "Artifact Registry repository created by foundation; the nodes may pull from it."
  type        = string
  default     = "bitecheck"
}

variable "deletion_protection" {
  description = "Block terraform destroy of the cluster. False on purpose: the platform is destroyed and recreated (DR-060)."
  type        = bool
  default     = false
}
