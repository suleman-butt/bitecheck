#!/usr/bin/env bash
# Manual rollback on Kubernetes level (SPEC-02 §10.5, path 2): returns the
# Deployment to its previous revision and waits until it is ready. The smoke
# test runs afterwards in the same job.
#
# Usage:   ci/rollback.sh staging|production
# Env:     GCP_SA_DEPLOYER, GKE_CLUSTER_NAME, GKE_LOCATION and the variables of
#          ci/gcp_auth.sh.
set -euo pipefail

cd "$(dirname "$0")/.."

env_name="${1:?usage: ci/rollback.sh staging|production}"
# shellcheck source=ci/k8s_env.sh
source ci/k8s_env.sh
k8s_env "${env_name}"
: "${GCP_SA_DEPLOYER:?GCP_SA_DEPLOYER is not set}"

# shellcheck source=ci/gcp_auth.sh
source ci/gcp_auth.sh
work_dir="$(mktemp -d)"
cleanup() { rm -rf "${work_dir}"; gcp_logout; }
trap cleanup EXIT

gcp_login "${GCP_SA_DEPLOYER}"
k8s_connect "${work_dir}"

echo "==> Before"
k8s_report
echo "==> kubectl rollout undo deployment/bitecheck -n ${namespace}"
kubectl -n "${namespace}" rollout undo deployment/bitecheck
kubectl -n "${namespace}" rollout status deployment/bitecheck --timeout="${ROLLOUT_TIMEOUT:-180s}"
echo "==> After"
k8s_report
