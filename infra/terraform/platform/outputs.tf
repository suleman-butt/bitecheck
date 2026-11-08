# Values for the GitLab CI/CD variables (Protected) and the Cloudflare DNS records.

output "gke_cluster_name" {
  description = "GitLab variable GKE_CLUSTER_NAME"
  value       = google_container_cluster.bitecheck.name
}

output "gke_location" {
  description = "GitLab variable GKE_LOCATION"
  value       = google_container_cluster.bitecheck.location
}

output "staging_ip" {
  description = "Cloudflare A record bitecheck-stage.sulemanb.com (DNS only)"
  value       = google_compute_global_address.staging.address
}

output "production_ip" {
  description = "Cloudflare A record bitecheck.sulemanb.com (DNS only)"
  value       = google_compute_global_address.production.address
}

output "gke_nodes_service_account" {
  description = "Node service account of the cluster"
  value       = google_service_account.gke_nodes.email
}

output "get_credentials_command" {
  description = "Fetch kubectl credentials for the cluster"
  value       = "gcloud container clusters get-credentials ${google_container_cluster.bitecheck.name} --region ${google_container_cluster.bitecheck.location} --project ${var.project_id}"
}
