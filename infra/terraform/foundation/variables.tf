variable "project_id" {
  description = "Google Cloud project ID that hosts BiteCheck."
  type        = string
}

variable "region" {
  description = "Region for all resources (data residency: Frankfurt)."
  type        = string
  default     = "europe-west3"
}

variable "gitlab_project_id" {
  description = "Numeric ID of the GitLab project. Workload Identity Federation only trusts tokens from this project (DR-047)."
  type        = string

  validation {
    condition     = can(regex("^[0-9]+$", var.gitlab_project_id))
    error_message = "gitlab_project_id must be the numeric project ID, not the path."
  }
}

variable "gitlab_project_path" {
  description = "Path of the GitLab project; used only in descriptions."
  type        = string
  default     = "sulemanb/devops-cloud/bitecheck"
}

variable "billing_account_id" {
  description = "Billing account ID (XXXXXX-XXXXXX-XXXXXX) for the budget. Empty = no budget in Terraform (set it in the console instead)."
  type        = string
  default     = ""
}

variable "budget_amount_eur" {
  description = "Monthly budget in EUR (alerts at 50, 90 and 100 %)."
  type        = number
  default     = 30
}

variable "cleanup_policy_dry_run" {
  description = "Artifact Registry cleanup policies only report what they would delete while true (DR-048)."
  type        = bool
  default     = false
}
