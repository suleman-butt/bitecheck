#!/usr/bin/env bash
# Checks that VERSION holds one valid SemVer version and that CHANGELOG.md
# has a release heading "## [<VERSION>]" for it (SPEC-02 §4.3).
set -euo pipefail

cd "$(dirname "$0")/.."

version_file="VERSION"
changelog_file="CHANGELOG.md"

echo "Checking ${version_file} and ${changelog_file}"

if [[ ! -f "${version_file}" ]]; then
  echo "ERROR: ${version_file} not found" >&2
  exit 1
fi

# Counted in bytes: command substitution would hide a trailing CR on some shells.
line_count="$(wc -l < "${version_file}")"
cr_count="$(tr -cd '\r' < "${version_file}" | wc -c)"
if [[ "${line_count}" -gt 1 || "${cr_count}" -ne 0 ]]; then
  echo "ERROR: ${version_file} must be a single line without CR characters" >&2
  exit 1
fi

version="$(< "${version_file}")"
echo "VERSION = '${version}'"

# SemVer 2.0.0 grammar (https://semver.org) written as a POSIX ERE.
num='(0|[1-9][0-9]*)'
ident='(0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)'
pre="-${ident}(\\.${ident})*"
build='\+[0-9A-Za-z-]+(\.[0-9A-Za-z-]+)*'
semver_re="^${num}\\.${num}\\.${num}(${pre})?(${build})?\$"

if [[ ! "${version}" =~ ${semver_re} ]]; then
  echo "ERROR: '${version}' is not a valid SemVer version" >&2
  exit 1
fi
echo "OK: valid SemVer"

heading="## [${version}]"
if ! awk -v h="${heading}" 'index($0, h) == 1 { found = 1 } END { exit !found }' "${changelog_file}"; then
  echo "ERROR: ${changelog_file} has no heading starting with '${heading}'" >&2
  exit 1
fi
echo "OK: ${changelog_file} has a '${heading}' section"
