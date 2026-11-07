#!/usr/bin/env bash
# Adds the release tag (the git tag, e.g. v1.1.0) to the image that a main pipeline
# already built for this commit (SPEC-02 §9.3, DR-056). No rebuild: the release is
# the same digest that was tested.
#
# Env: CI_COMMIT_TAG, CI_COMMIT_SHORT_SHA, IMAGE_REPO, GCP_SA_PUBLISHER and the
#      variables of ci/gcp_auth.sh.
set -euo pipefail

cd "$(dirname "$0")/.."

tag="${CI_COMMIT_TAG:?CI_COMMIT_TAG is not set (tag pipelines only)}"
: "${CI_COMMIT_SHORT_SHA:?CI_COMMIT_SHORT_SHA is not set}"
: "${IMAGE_REPO:?IMAGE_REPO is not set}"
: "${GCP_SA_PUBLISHER:?GCP_SA_PUBLISHER is not set}"
version="$(< VERSION)"

echo "==> 1. Checking tag ${tag} against VERSION ${version}"
if [[ "${tag}" != "v${version}" ]]; then
  echo "ERROR: tag ${tag} does not match VERSION (expected v${version})" >&2
  exit 1
fi

# shellcheck source=ci/gcp_auth.sh
source ci/gcp_auth.sh
trap gcp_logout EXIT
gcp_login "${GCP_SA_PUBLISHER}"

source_ref="${IMAGE_REPO}:${CI_COMMIT_SHORT_SHA}"
release_ref="${IMAGE_REPO}:${tag}"

echo "==> 2. Looking up ${source_ref}"
if ! digest="$(gcloud artifacts docker images describe "${source_ref}" \
  --format='value(image_summary.digest)' 2> /dev/null)" || [[ -z "${digest}" ]]; then
  echo "ERROR: ${source_ref} does not exist; it must be built by a main pipeline first" >&2
  exit 1
fi
echo "Digest: ${digest}"

echo "==> 3. Tagging ${IMAGE_REPO}@${digest} as ${tag}"
existing="$(gcloud artifacts docker images describe "${release_ref}" \
  --format='value(image_summary.digest)' 2> /dev/null || true)"
if [[ "${existing}" == "${digest}" ]]; then
  echo "${release_ref} already points to this digest; nothing to do"
elif [[ -n "${existing}" ]]; then
  echo "ERROR: ${release_ref} already points to ${existing}; tags are immutable" >&2
  exit 1
else
  gcloud artifacts docker tags add "${IMAGE_REPO}@${digest}" "${release_ref}"
fi

echo "==> Tags of ${digest}:"
gcloud artifacts docker tags list "${IMAGE_REPO}" --format='value(tag.basename(),version.basename())' |
  awk -v d="${digest}" '$2 == d { print "  " $1 }'
