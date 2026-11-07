#!/usr/bin/env bash
# Runs the image the way Kubernetes will (read-only root filesystem, /tmp as tmpfs)
# and checks the running container (SPEC-02 §8.2). Never calls Open Food Facts.
#
# Usage: ci/container_smoke_test.sh IMAGE
# Env:   EXPECTED_VERSION, EXPECTED_COMMIT_SHA (required); SMOKE_HOST_PORT (default 8080)
set -euo pipefail

image="${1:?usage: $0 IMAGE}"
expected_version="${EXPECTED_VERSION:?EXPECTED_VERSION is not set}"
expected_commit="${EXPECTED_COMMIT_SHA:?EXPECTED_COMMIT_SHA is not set}"
host_port="${SMOKE_HOST_PORT:-8080}"
name="bitecheck-smoke-$$"
ready_timeout_seconds=20

# With Docker-in-Docker the published port lives on the Docker host (the service
# alias "docker"), not on localhost.
docker_host="localhost"
if [[ "${DOCKER_HOST:-}" =~ ^tcp://([^:/]+) ]]; then
  docker_host="${BASH_REMATCH[1]}"
fi
base_url="http://${docker_host}:${host_port}"

work_dir="$(mktemp -d)"
cleanup() {
  local rc=$?
  if [[ ${rc} -ne 0 ]]; then
    echo "--- container logs (${name}) ---"
    docker logs "${name}" 2>&1 || true
    echo "--- end of container logs ---"
  fi
  docker rm -f "${name}" > /dev/null 2>&1 || true
  rm -rf "${work_dir}"
  exit "${rc}"
}
trap cleanup EXIT

echo "==> Starting ${image} as ${name} (read-only, tmpfs /tmp, port ${host_port})"
docker run -d --name "${name}" --read-only --tmpfs /tmp -p "${host_port}:8080" "${image}" > /dev/null

echo "==> Waiting up to ${ready_timeout_seconds} s for ${base_url}/health/ready"
deadline=$((SECONDS + ready_timeout_seconds))
until curl -fsS -o /dev/null "${base_url}/health/ready" 2> /dev/null; do
  if [[ "$(docker inspect -f '{{.State.Running}}' "${name}")" != "true" ]]; then
    echo "ERROR: container stopped before it became ready" >&2
    exit 1
  fi
  if ((SECONDS >= deadline)); then
    echo "ERROR: container not ready after ${ready_timeout_seconds} s" >&2
    exit 1
  fi
  sleep 1
done
echo "Ready after about $((SECONDS - deadline + ready_timeout_seconds)) s"

failures=0
pass() { echo "PASS  $1"; }
fail() {
  echo "FAIL  $1" >&2
  failures=$((failures + 1))
}

# GET a path; body and headers go to files, the status code to stdout.
fetch() {
  : > "${work_dir}/body"
  : > "${work_dir}/headers"
  # On a connection error curl prints 000; that is reported as a failed check.
  curl -sS -o "${work_dir}/body" -D "${work_dir}/headers" -w '%{http_code}' "${base_url}$1" || true
}

for path in /health/live /health/ready; do
  status="$(fetch "${path}")"
  if [[ "${status}" == "200" ]]; then pass "GET ${path} -> 200"; else fail "GET ${path} -> ${status}, expected 200"; fi
done

status="$(fetch /version)"
version="$(jq -r '.version' "${work_dir}/body" 2> /dev/null || true)"
commit="$(jq -r '.commit_sha' "${work_dir}/body" 2> /dev/null || true)"
if [[ "${status}" == "200" && "${version}" == "${expected_version}" && "${commit}" == "${expected_commit}" ]]; then
  pass "GET /version -> 200, version ${version}, commit_sha ${commit}"
else
  fail "GET /version -> ${status}, version '${version}' (expected '${expected_version}'), commit_sha '${commit}' (expected '${expected_commit}')"
fi

status="$(fetch /api/v1/allergens)"
count="$(jq '.items | length' "${work_dir}/body" 2> /dev/null || true)"
if [[ "${status}" == "200" && "${count}" == "14" ]]; then
  pass "GET /api/v1/allergens -> 200, 14 items"
else
  fail "GET /api/v1/allergens -> ${status}, ${count:-no} items, expected 200 and 14"
fi

status="$(fetch /)"
if [[ "${status}" == "200" ]] && grep -q 'id="scan-button"' "${work_dir}/body"; then
  pass 'GET / -> 200, contains id="scan-button"'
else
  fail "GET / -> ${status}, expected 200 with id=\"scan-button\""
fi
if grep -qi '^content-security-policy:' "${work_dir}/headers"; then
  pass "GET / has a Content-Security-Policy header"
else
  fail "GET / has no Content-Security-Policy header"
fi

uid="$(docker exec "${name}" id -u)"
if [[ "${uid}" == "10001" ]]; then pass "process runs as UID 10001"; else fail "process runs as UID ${uid}, expected 10001"; fi

if ((failures > 0)); then
  echo "Container smoke test: ${failures} check(s) failed" >&2
  exit 1
fi
echo "Container smoke test: all checks passed"
