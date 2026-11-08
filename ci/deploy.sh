#!/usr/bin/env bash
# Deploys the image of this pipeline (IMAGE_REF, digest from build.env) to one
# environment of the GKE cluster (SPEC-02 §10.3). A rollout that does not become
# ready is undone automatically and the job fails.
#
# Usage:   ci/deploy.sh staging|production
# Env:     IMAGE_REF (build.env of image:publish), GCP_SA_DEPLOYER, GKE_CLUSTER_NAME,
#          GKE_LOCATION, CI_PIPELINE_ID, CI_COMMIT_SHORT_SHA, GITLAB_USER_LOGIN and
#          the variables of ci/gcp_auth.sh. Needs gcloud, kubectl,
#          gke-gcloud-auth-plugin and kustomize.
set -euo pipefail

cd "$(dirname "$0")/.."

env_name="${1:?usage: ci/deploy.sh staging|production}"
# shellcheck source=ci/k8s_env.sh
source ci/k8s_env.sh
k8s_env "${env_name}"

: "${IMAGE_REF:?IMAGE_REF is not set (dotenv report build.env of image:publish)}"
: "${GCP_SA_DEPLOYER:?GCP_SA_DEPLOYER is not set}"
: "${CI_PIPELINE_ID:?}" "${CI_COMMIT_SHORT_SHA:?}"
rollout_timeout="${ROLLOUT_TIMEOUT:-180s}"

case "${IMAGE_REF}" in
  *@sha256:*) ;;
  *) echo "ERROR: IMAGE_REF must reference a digest, got ${IMAGE_REF}" >&2; exit 1 ;;
esac

# shellcheck source=ci/gcp_auth.sh
source ci/gcp_auth.sh
work_dir="$(mktemp -d)"
cleanup() { rm -rf "${work_dir}"; gcp_logout; }
trap cleanup EXIT

gcp_login "${GCP_SA_DEPLOYER}"
k8s_connect "${work_dir}"

echo "==> 1. Overlay ${overlay_dir} with ${IMAGE_REF}"
cp -r k8s "${work_dir}/k8s"
(cd "${work_dir}/${overlay_dir}" && kustomize edit set image "bitecheck=${IMAGE_REF}")
overlay="${work_dir}/${overlay_dir}"

echo "==> 2. Server-side dry run"
kubectl apply -k "${overlay}" --dry-run=server

echo "==> 3. Apply to namespace ${namespace}"
kubectl apply -k "${overlay}"
kubectl -n "${namespace}" annotate deployment/bitecheck --overwrite \
  kubernetes.io/change-cause="pipeline ${CI_PIPELINE_ID} commit ${CI_COMMIT_SHORT_SHA} by ${GITLAB_USER_LOGIN:-unknown}"

echo "==> 4. Rollout status (timeout ${rollout_timeout})"
if ! kubectl -n "${namespace}" rollout status deployment/bitecheck --timeout="${rollout_timeout}"; then
  echo "ERROR: rollout did not complete; collecting diagnostics, then undo" >&2
  kubectl -n "${namespace}" describe deployment/bitecheck || true
  kubectl -n "${namespace}" get pods -l app.kubernetes.io/name=bitecheck -o wide || true
  kubectl -n "${namespace}" get events --sort-by=.lastTimestamp | tail -n 25 || true
  # Logs of the newest pods only (application logs never contain secrets, SPEC-01 AC-07.3).
  kubectl -n "${namespace}" logs -l app.kubernetes.io/name=bitecheck --tail=20 --prefix --max-log-requests=4 || true
  echo "==> Automatic rollback: kubectl rollout undo" >&2
  if kubectl -n "${namespace}" rollout undo deployment/bitecheck; then
    kubectl -n "${namespace}" rollout status deployment/bitecheck --timeout="${rollout_timeout}" || true
  else
    echo "ERROR: undo not possible (no earlier revision)" >&2
  fi
  k8s_report
  exit 1
fi

k8s_report
echo "Deployed ${IMAGE_REF} to ${env_name}"
