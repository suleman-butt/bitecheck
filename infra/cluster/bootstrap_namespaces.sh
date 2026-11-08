#!/usr/bin/env bash
# Prepares the cluster for BiteCheck after `terraform apply` in infra/terraform/platform:
#   1. applies the namespaces with Pod Security Admission (k8s/cluster/namespaces.yaml),
#   2. creates the staging Secret bitecheck-off-auth (key OFF_BASIC_AUTH).
# Run by the owner, not by CI: namespaces are cluster-scoped and need more rights
# than the CI deployer has. The Secret value is read from a hidden prompt (or the
# environment variable OFF_BASIC_AUTH), never echoed and never stored in Git.
# Safe to run again: namespaces are re-applied, an existing Secret is kept unless
# REPLACE_SECRET=true.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
expected_cluster="${CLUSTER_NAME:-bitecheck}"
staging_ns="bitecheck-stage"
secret_name="bitecheck-off-auth"

die() { echo "ERROR: $*" >&2; exit 1; }

command -v kubectl >/dev/null || die "kubectl not found"

# Refuse to touch any cluster other than the BiteCheck GKE cluster.
context="$(kubectl config current-context 2>/dev/null)" \
  || die "no current kubectl context; run the get_credentials_command output of the platform module"
[[ "${context}" == gke_*_"${expected_cluster}" ]] \
  || die "current context '${context}' is not the GKE cluster '${expected_cluster}'"
echo "==> kubectl context: ${context}"

echo "==> Namespaces"
kubectl apply -f "${repo_root}/k8s/cluster/namespaces.yaml"

echo "==> Secret ${staging_ns}/${secret_name}"
secret_exists=false
if kubectl -n "${staging_ns}" get secret "${secret_name}" >/dev/null 2>&1; then
  secret_exists=true
fi
if [[ "${secret_exists}" == "true" && "${REPLACE_SECRET:-false}" != "true" ]]; then
  echo "exists, kept (set REPLACE_SECRET=true to replace it)"
  exit 0
fi

value="${OFF_BASIC_AUTH:-}"
if [[ -z "${value}" ]]; then
  read -r -s -p "OFF_BASIC_AUTH for the Open Food Facts staging server (user:password): " value
  echo
fi
[[ -n "${value}" ]] || die "empty value"

# The manifest goes through stdin, so the value never appears on a command line
# (process list) or in a file. create/replace instead of apply: apply would copy
# the value into the last-applied-configuration annotation.
encoded="$(printf '%s' "${value}" | base64 | tr -d '\n')"
unset value
manifest="apiVersion: v1
kind: Secret
metadata:
  name: ${secret_name}
  namespace: ${staging_ns}
  labels:
    app.kubernetes.io/name: bitecheck
    app.kubernetes.io/part-of: bitecheck
type: Opaque
data:
  OFF_BASIC_AUTH: ${encoded}"
if [[ "${secret_exists}" == "true" ]]; then
  printf '%s\n' "${manifest}" | kubectl replace -f -
else
  printf '%s\n' "${manifest}" | kubectl create -f -
fi
unset encoded manifest

echo "==> Done. Keys in the Secret (values hidden):"
# shellcheck disable=SC2016 # Go template, not a shell expression
kubectl -n "${staging_ns}" get secret "${secret_name}" -o go-template='{{range $k, $v := .data}}{{$k}}{{"\n"}}{{end}}'
