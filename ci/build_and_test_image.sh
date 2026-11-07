#!/usr/bin/env bash
# Builds the BiteCheck image, checks its size, runs the container smoke test and
# scans it with Trivy (SPEC-02 §8.1). Any failure stops the script.
#
# Env: PUSH (default false; pushing to the registry is not implemented yet),
#      IMAGE (default bitecheck:ci), REPORT_DIR (default reports).
set -euo pipefail

cd "$(dirname "$0")/.."

image="${IMAGE:-bitecheck:ci}"
push="${PUSH:-false}"
report_dir="${REPORT_DIR:-reports}"
max_image_bytes=$((200 * 1000 * 1000)) # NFR-C8: 200 MB, uncompressed layers (DR-024)

if [[ "${push}" != "false" ]]; then
  echo "ERROR: PUSH=${push} is not supported yet" >&2
  exit 1
fi

app_version="$(< VERSION)"
commit_sha="${CI_COMMIT_SHA:-$(git rev-parse HEAD)}"
build_time="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
source_url="${CI_PROJECT_URL:-https://gitlab.com/sulemanb/devops-cloud/bitecheck}"

work_dir="$(mktemp -d)"
trap 'rm -rf "${work_dir}"' EXIT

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

echo "==> Done: ${image} built, tested and scanned (not pushed)"
