#!/usr/bin/env bash
# Shared helper, sourced by the CI scripts: logs in to Google Cloud as a service
# account through Workload Identity Federation (SPEC-02 §7.2, DR-047). No keys:
# the job's GitLab OIDC ID token is exchanged for short-lived credentials.
#
# Usage:   source ci/gcp_auth.sh
#          trap gcp_logout EXIT
#          gcp_login "${GCP_SA_PUBLISHER}"
# Needs:   GITLAB_OIDC_TOKEN (id_tokens), GCP_WIF_PROVIDER, GCP_PROJECT_ID.
# gcloud and docker keep their configuration in a private temporary directory,
# which gcp_logout deletes. Tokens are written to files only, never printed.

gcp_auth_dir=""

gcp_login() {
  local service_account="${1:?usage: gcp_login SERVICE_ACCOUNT}"
  : "${GITLAB_OIDC_TOKEN:?GITLAB_OIDC_TOKEN is not set (the job needs id_tokens)}"
  : "${GCP_WIF_PROVIDER:?GCP_WIF_PROVIDER is not set (Protected variable: protected refs only)}"
  : "${GCP_PROJECT_ID:?GCP_PROJECT_ID is not set (Protected variable: protected refs only)}"

  gcp_auth_dir="$(mktemp -d)" || return 1
  chmod 700 "${gcp_auth_dir}" || return 1
  export CLOUDSDK_CONFIG="${gcp_auth_dir}/gcloud"
  export DOCKER_CONFIG="${gcp_auth_dir}/docker"
  export CLOUDSDK_CORE_DISABLE_PROMPTS=1

  printf '%s' "${GITLAB_OIDC_TOKEN}" > "${gcp_auth_dir}/oidc_token" || return 1

  echo "==> Workload Identity Federation: logging in as ${service_account}"
  gcloud iam workload-identity-pools create-cred-config "${GCP_WIF_PROVIDER}" \
    --service-account="${service_account}" \
    --credential-source-file="${gcp_auth_dir}/oidc_token" \
    --output-file="${gcp_auth_dir}/credentials.json" || return 1
  # Only stores the configuration; "Authenticated …" here does not mean Google accepted it.
  gcloud auth login --cred-file="${gcp_auth_dir}/credentials.json" || return 1
  # The real token exchange. Every step returns non-zero on its own, so a rejected
  # token stops the login even if the caller does not use `set -e`.
  if ! gcloud auth print-access-token > /dev/null; then
    echo "ERROR: Google rejected the token exchange (only protected refs of the GitLab project are allowed)" >&2
    return 1
  fi
  gcloud config set project "${GCP_PROJECT_ID}" || return 1
  echo "Authenticated as ${service_account}"
}

# docker login to an Artifact Registry host with a short-lived access token.
gcp_docker_login() {
  local registry="${1:?usage: gcp_docker_login REGISTRY_HOST}"
  echo "==> docker login ${registry} (access token, valid for about one hour)"
  gcloud auth print-access-token |
    docker login --username oauth2accesstoken --password-stdin "https://${registry}" || return 1
}

gcp_logout() {
  if [[ -n "${gcp_auth_dir}" && -d "${gcp_auth_dir}" ]]; then
    rm -rf "${gcp_auth_dir}"
    echo "==> Removed the temporary credentials"
  fi
}
