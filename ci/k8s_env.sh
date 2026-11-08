#!/usr/bin/env bash
# Shared helper, sourced by ci/deploy.sh and ci/rollback.sh: maps an environment
# to its namespace and overlay (contract with SPEC-03, DR-057) and connects
# kubectl to the GKE cluster. Call gcp_login (ci/gcp_auth.sh) first.

k8s_env() {
  case "${1:-}" in
    staging)
      namespace="bitecheck-stage"
      overlay_dir="k8s/overlays/staging"
      ;;
    production)
      namespace="bitecheck-prod"
      overlay_dir="k8s/overlays/production"
      ;;
    *)
      echo "ERROR: unknown environment '${1:-}' (staging|production)" >&2
      return 1
      ;;
  esac
  export namespace overlay_dir
}

# kubeconfig in the given private directory, removed with it.
k8s_connect() {
  local dir="${1:?usage: k8s_connect DIR}"
  : "${GKE_CLUSTER_NAME:?GKE_CLUSTER_NAME is not set}"
  : "${GKE_LOCATION:?GKE_LOCATION is not set}"
  export KUBECONFIG="${dir}/kubeconfig"
  export USE_GKE_GCLOUD_AUTH_PLUGIN=True
  echo "==> Cluster ${GKE_CLUSTER_NAME} (${GKE_LOCATION})"
  gcloud container clusters get-credentials "${GKE_CLUSTER_NAME}" \
    --location "${GKE_LOCATION}" --project "${GCP_PROJECT_ID}" || return 1
  kubectl version || return 1
}

# Revision history and the running images of both environments (AC-CI-10.2:
# staging and production run the same digest).
k8s_report() {
  echo "==> Rollout history ${namespace} (last 5 revisions)"
  kubectl -n "${namespace}" rollout history deployment/bitecheck | tail -n 6 || true
  echo "==> Images"
  local ns
  for ns in bitecheck-stage bitecheck-prod; do
    printf '%s: %s\n' "${ns}" \
      "$(kubectl -n "${ns}" get deployment bitecheck -o jsonpath='{.spec.template.spec.containers[0].image}' 2> /dev/null || echo '-')"
  done
}
