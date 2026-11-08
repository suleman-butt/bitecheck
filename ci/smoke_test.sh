#!/usr/bin/env bash
# Post-deployment check through the public URL (Ingress + HTTPS), SPEC-02 §10.4.
# Retries for up to SMOKE_RETRY_SECONDS (new pods, load balancer propagation).
# No product lookup: it would use the Open Food Facts rate limit.
#
# Usage:   ci/smoke_test.sh <base_url> <environment> [expected_commit_sha]
#          Without expected_commit_sha (rollback) any commit is accepted.
set -euo pipefail

base_url="${1:?usage: ci/smoke_test.sh BASE_URL ENVIRONMENT [COMMIT_SHA]}"
base_url="${base_url%/}"
expected_env="${2:?usage: ci/smoke_test.sh BASE_URL ENVIRONMENT [COMMIT_SHA]}"
expected_sha="${3:-}"
retry_seconds="${SMOKE_RETRY_SECONDS:-120}"

case "${base_url}" in
  https://*) ;;
  *) echo "ERROR: ${base_url} is not an https URL" >&2; exit 1 ;;
esac

body="$(mktemp)"
trap 'rm -f "${body}"' EXIT

# GET with certificate verification (never -k). Prints the status code.
fetch() {
  curl --silent --show-error --max-time 10 --output "${body}" \
    --write-out '%{http_code} %{content_type}' "${base_url}$1" || echo "000 -"
}

check_version() {
  local status sha env
  read -r status _ <<< "$(fetch /version)"
  [[ "${status}" == "200" ]] || { echo "  /version -> ${status}"; return 1; }
  sha="$(jq -r '.commit_sha' "${body}")"
  env="$(jq -r '.environment' "${body}")"
  echo "  /version -> 200, commit ${sha}, environment ${env}"
  [[ "${env}" == "${expected_env}" ]] || return 1
  [[ -z "${expected_sha}" || "${sha}" == "${expected_sha}" ]] || return 1
}

echo "==> Waiting for ${base_url} to serve ${expected_sha:-any commit} (max ${retry_seconds} s)"
deadline=$((SECONDS + retry_seconds))
until check_version; do
  if ((SECONDS >= deadline)); then
    echo "FAIL /version: expected environment ${expected_env}${expected_sha:+ and commit ${expected_sha}}" >&2
    exit 1
  fi
  sleep 5
done
echo "PASS /version"

read -r status _ <<< "$(fetch /api/v1/allergens)"
count="$(jq '.items | length' "${body}" 2> /dev/null || echo 0)"
if [[ "${status}" != "200" || "${count}" != "14" ]]; then
  echo "FAIL /api/v1/allergens -> ${status}, ${count} items (expected 200, 14)" >&2
  exit 1
fi
echo "PASS /api/v1/allergens -> 200, 14 items"

read -r status ctype <<< "$(fetch /)"
if [[ "${status}" != "200" || "${ctype}" != text/html* ]] || ! grep -q 'id="scan-button"' "${body}"; then
  echo "FAIL / -> ${status} ${ctype}, expected 200 text/html with id=\"scan-button\"" >&2
  exit 1
fi
echo "PASS / -> 200, text/html, contains id=\"scan-button\""
echo "PASS TLS: certificate verified by curl"
echo "Smoke test passed: ${base_url}"
