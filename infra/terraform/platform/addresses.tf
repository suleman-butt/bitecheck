# One global static IPv4 address per environment for the GKE Ingress
# (k8s/overlays/*/ingress.yaml, annotation global-static-ip-name).
# Reserved addresses are billed while unused, so they live here and are
# released by terraform destroy together with the cluster.

resource "google_compute_global_address" "staging" {
  project      = var.project_id
  name         = "bitecheck-stage-ip"
  description  = "BiteCheck staging Ingress (bitecheck-stage.sulemanb.com)"
  address_type = "EXTERNAL"
  ip_version   = "IPV4"
}

resource "google_compute_global_address" "production" {
  project      = var.project_id
  name         = "bitecheck-prod-ip"
  description  = "BiteCheck production Ingress (bitecheck.sulemanb.com)"
  address_type = "EXTERNAL"
  ip_version   = "IPV4"
}
