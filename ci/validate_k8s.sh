#!/usr/bin/env bash
# Renders both Kustomize overlays and validates them (SPEC-03 §11):
#   1. kustomize build of each overlay must succeed,
#   2. kubeconform -strict against the Kubernetes version of the cluster's
#      release channel, with pinned schemas for the GKE CRDs,
#   3. every Deployment keeps runAsNonRoot, readOnlyRootFilesystem and a
#      readiness probe.
# Needs kustomize, kubeconform and yq (mikefarah) on PATH. No cluster access.
#
# Env: KUBERNETES_VERSION (default 1.36.4), K8S_SCHEMA_REF, CRD_SCHEMA_REF
#      (commits of the schema repositories, see DR-031).
set -euo pipefail

cd "$(dirname "$0")/.."

kubernetes_version="${KUBERNETES_VERSION:-1.36.4}"
k8s_schema_ref="${K8S_SCHEMA_REF:-102361970337d65537d40141dc29b991b8e95786}"
crd_schema_ref="${CRD_SCHEMA_REF:-c86448cbf1a840ca62d119259864863897c8748a}"
k8s_schemas="https://raw.githubusercontent.com/yannh/kubernetes-json-schema/${k8s_schema_ref}/{{.NormalizedKubernetesVersion}}-standalone{{.StrictSuffix}}/{{.ResourceKind}}{{.KindSuffix}}.json"
crd_schemas="https://raw.githubusercontent.com/datreeio/CRDs-catalog/${crd_schema_ref}/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json"
overlays=(staging production)

work_dir="$(mktemp -d)"
trap 'rm -rf "${work_dir}"' EXIT

kustomize version
kubeconform -v
yq --version

kubeconform_check() {
  kubeconform -strict -summary -output text \
    -kubernetes-version "${kubernetes_version}" \
    -schema-location "${k8s_schemas}" \
    -schema-location "${crd_schemas}" \
    "$1"
}

# Prints one line per violation; empty output means the Deployment is fine.
policy_violations() {
  # shellcheck disable=SC2016 # $d and $pod are yq variables, not shell variables.
  yq '
    select(.kind == "Deployment") | .metadata.name as $d | .spec.template.spec as $pod |
    $pod.containers[] | (
      (select(.securityContext.runAsNonRoot != true and $pod.securityContext.runAsNonRoot != true)
        | "Deployment " + $d + ", container " + .name + ": runAsNonRoot is not true"),
      (select(.securityContext.readOnlyRootFilesystem != true)
        | "Deployment " + $d + ", container " + .name + ": readOnlyRootFilesystem is not true"),
      (select(.readinessProbe == null)
        | "Deployment " + $d + ", container " + .name + ": no readinessProbe")
    )' "$1"
}

failed=0

echo "==> Cluster-scoped objects (k8s/cluster)"
kubeconform_check k8s/cluster/namespaces.yaml || failed=1

for env in "${overlays[@]}"; do
  rendered="${work_dir}/${env}.yaml"
  echo "==> ${env}: kustomize build k8s/overlays/${env}"
  kustomize build "k8s/overlays/${env}" > "${rendered}"
  yq -N '.kind + "/" + .metadata.name' "${rendered}"

  echo "==> ${env}: kubeconform (Kubernetes ${kubernetes_version})"
  kubeconform_check "${rendered}" || failed=1

  echo "==> ${env}: Deployment security and probe checks"
  deployments="$(yq -N 'select(.kind == "Deployment") | .metadata.name' "${rendered}")"
  if [[ -z "${deployments}" ]]; then
    echo "FAIL: no Deployment rendered" >&2
    failed=1
    continue
  fi
  violations="$(policy_violations "${rendered}")"
  if [[ -n "${violations}" ]]; then
    while IFS= read -r line; do echo "FAIL: ${line}" >&2; done <<< "${violations}"
    failed=1
  else
    echo "PASS: runAsNonRoot, readOnlyRootFilesystem and readinessProbe set"
  fi
done

if ((failed)); then
  echo "ERROR: Kubernetes manifest validation failed" >&2
  exit 1
fi
echo "OK: all manifests valid"
