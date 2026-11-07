#!/usr/bin/env bash
# Builds the BiteCheck image, checks its size, runs the container smoke test and
# scans it with Trivy (SPEC-02 §8.1). With PUSH=true it then pushes the image to
# Artifact Registry and writes its digest to build.env. Any failure stops the script.
#
# Env: PUSH (default false), IMAGE (default bitecheck:ci), REPORT_DIR (default reports).
#      PUSH=true also needs IMAGE_REPO, CI_COMMIT_SHORT_SHA, GCP_SA_PUBLISHER and the
#      variables of ci/gcp_auth.sh.
set -euo pipefail

cd "$(dirname "$0")/.."

image="${IMAGE:-bitecheck:ci}"
push="${PUSH:-false}"
report_dir="${REPORT_DIR:-reports}"
build_env="build.env"
max_image_bytes=$((200 * 1000 * 1000)) # NFR-C8: 200 MB, uncompressed layers (DR-024)

if [[ "${push}" != "false" && "${push}" != "true" ]]; then
  echo "ERROR: PUSH must be true or false, not '${push}'" >&2
  exit 1
fi

app_version="$(< VERSION)"
commit_sha="${CI_COMMIT_SHA:-$(git rev-parse HEAD)}"
build_time="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
source_url="${CI_PROJECT_URL:-https://gitlab.com/sulemanb/devops-cloud/bitecheck}"

work_dir="$(mktemp -d)"
cleanup() {
  rm -rf "${work_dir}"
  if declare -F gcp_logout > /dev/null; then gcp_logout; fi
}
trap cleanup EXIT

# The digest goes to a dotenv artifact, used by the deploy jobs (DR-055).
write_build_env() {
  local digest="$1"
  printf 'IMAGE_DIGEST=%s\nIMAGE_REF=%s@%s\n' "${digest}" "${IMAGE_REPO}" "${digest}" > "${build_env}"
  echo "${build_env}:"
  cat "${build_env}"
}

if [[ "${push}" == "true" ]]; then
  : "${IMAGE_REPO:?IMAGE_REPO is not set}"
  : "${CI_COMMIT_SHORT_SHA:?CI_COMMIT_SHORT_SHA is not set}"
  : "${GCP_SA_PUBLISHER:?GCP_SA_PUBLISHER is not set}"
  remote_ref="${IMAGE_REPO}:${CI_COMMIT_SHORT_SHA}"

  # shellcheck source=ci/gcp_auth.sh
  source ci/gcp_auth.sh
  gcp_login "${GCP_SA_PUBLISHER}"

  # Tags are immutable. A retried job for the same commit reuses the image that an
  # earlier run built, tested, scanned and pushed: build once (DR-056).
  if existing_digest="$(gcloud artifacts docker images describe "${remote_ref}" \
    --format='value(image_summary.digest)' 2> /dev/null)" && [[ -n "${existing_digest}" ]]; then
    echo "==> ${remote_ref} already exists (${existing_digest}); nothing is rebuilt"
    write_build_env "${existing_digest}"
    exit 0
  fi
fi

echo "==> 1. Building ${image} (version ${app_version}, commit ${commit_sha}, built ${build_time})"
docker build --pull \
  --build-arg APP_VERSION="${app_version}" \
  --build-arg GIT_COMMIT_SHA="${commit_sha}" \
  --build-arg BUILD_TIME="${build_time}" \
  --build-arg SOURCE_URL="${source_url}" \
  --tag "${image}" \
  .
docker image inspect --format '{{json .Config.Labels}}' "${image}"

echo "==> 2. Checking the image size (limit ${max_image_bytes} bytes)"
size_bytes="$(docker history --human=false --format '{{.Size}}' "${image}" | awk '{ total += $1 } END { printf "%d", total }')"
echo "Image size: ${size_bytes} bytes ($((size_bytes / 1000000)) MB, sum of uncompressed layers)"
if ((size_bytes > max_image_bytes)); then
  echo "ERROR: image is larger than 200 MB" >&2
  exit 1
fi

echo "==> 3. Container smoke test"
EXPECTED_VERSION="${app_version}" EXPECTED_COMMIT_SHA="${commit_sha}" \
  ci/container_smoke_test.sh "${image}"

echo "==> 4. Trivy vulnerability scan"
trivy --version
mkdir -p "${report_dir}"
docker save --output "${work_dir}/image.tar" "${image}"
# Full report, all severities, as an artifact (never fails the job).
trivy image --input "${work_dir}/image.tar" --scanners vuln \
  --format json --output "${report_dir}/trivy-report.json"
echo "Full report: ${report_dir}/trivy-report.json"
# Gate: HIGH/CRITICAL with a fix available, minus reviewed exceptions in .trivyignore.
trivy image --input "${work_dir}/image.tar" --scanners vuln --skip-db-update \
  --severity HIGH,CRITICAL --ignore-unfixed --ignorefile .trivyignore \
  --format table --exit-code 1
echo "Trivy: no fixable HIGH or CRITICAL vulnerabilities"

if [[ "${push}" != "true" ]]; then
  echo "==> Done: ${image} built, tested and scanned (not pushed)"
  exit 0
fi

echo "==> 5. Pushing ${remote_ref}"
gcp_docker_login "${IMAGE_REPO%%/*}"
docker tag "${image}" "${remote_ref}"
docker push "${remote_ref}"
# The registry's digest of the pushed manifest is the identity of the release.
digest="$(gcloud artifacts docker images describe "${remote_ref}" --format='value(image_summary.digest)')"
if [[ "${digest}" != sha256:* ]]; then
  echo "ERROR: could not read the digest of ${remote_ref}" >&2
  exit 1
fi
write_build_env "${digest}"
echo "==> Done: ${remote_ref} pushed as ${IMAGE_REPO}@${digest}"
