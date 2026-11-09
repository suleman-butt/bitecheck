#!/usr/bin/env bash
# Creates the release tag v<VERSION> on the commit that was just verified in
# production, plus a GitLab Release with the matching CHANGELOG section as notes
# (DR-068). The tag pipeline then adds the version tag to the image (release:retag).
#
# Runs in the main pipeline after smoke:production, only when VERSION changed.
# Auth: the job token (JOB-TOKEN header); GitLab runs it with the rights of the
# pipeline's user, who may create protected v* tags. No extra secret.
# Env: CI_API_V4_URL, CI_PROJECT_ID, CI_COMMIT_SHA, CI_JOB_TOKEN.
set -euo pipefail

cd "$(dirname "$0")/.."

: "${CI_API_V4_URL:?}" "${CI_PROJECT_ID:?}" "${CI_COMMIT_SHA:?}" "${CI_JOB_TOKEN:?}"
version="$(< VERSION)"
tag="v${version}"
api="${CI_API_V4_URL}/projects/${CI_PROJECT_ID}/releases"
response="$(mktemp)"
trap 'rm -f "${response}"' EXIT

echo "==> 1. Release ${tag} for commit ${CI_COMMIT_SHA}"
status="$(curl -sS -o "${response}" -w '%{http_code}' \
  --header "JOB-TOKEN: ${CI_JOB_TOKEN}" "${api}/${tag}")"
if [[ "${status}" == "200" ]]; then
  released_sha="$(jq -r '.commit.id' "${response}")"
  if [[ "${released_sha}" == "${CI_COMMIT_SHA}" ]]; then
    echo "Release ${tag} already exists for this commit; nothing to do"
    exit 0
  fi
  echo "ERROR: release ${tag} already exists for commit ${released_sha}; bump VERSION for a new release" >&2
  exit 1
fi

echo "==> 2. Release notes from CHANGELOG.md section [${version}]"
notes="$(awk -v h="## [${version}]" 'index($0, h) == 1 { found = 1; next } found && /^## \[/ { exit } found' CHANGELOG.md)"
if [[ -z "${notes//[[:space:]]/}" ]]; then
  echo "ERROR: CHANGELOG.md has no notes for ${version}" >&2
  exit 1
fi

echo "==> 3. Creating tag ${tag} and the GitLab Release"
payload="$(jq -n --arg tag "${tag}" --arg ref "${CI_COMMIT_SHA}" --arg name "BiteCheck ${version}" \
  --arg notes "${notes}" '{tag_name: $tag, ref: $ref, name: $name, description: $notes}')"
status="$(curl -sS -o "${response}" -w '%{http_code}' --request POST \
  --header "JOB-TOKEN: ${CI_JOB_TOKEN}" --header "Content-Type: application/json" \
  --data "${payload}" "${api}")"
if [[ "${status}" != "201" ]]; then
  echo "ERROR: GitLab answered ${status}: $(jq -r '.message // .error // .' "${response}")" >&2
  exit 1
fi
echo "Created ${tag} on $(jq -r '.commit.short_id' "${response}"): $(jq -r '._links.self' "${response}")"
