# BiteCheck infrastructure (Terraform)

All Google Cloud resources of BiteCheck are described here. Terraform is run **by hand** by the project owner, never by the pipeline; the pipeline only validates the code (`lint:terraform`).

| Root module | Lifecycle | Creates |
|---|---|---|
| `foundation/` | Long-lived, almost free; never destroyed during the project | APIs, Artifact Registry repository `bitecheck`, Workload Identity Federation for GitLab CI, CI service accounts `bitecheck-ci-publisher` and `bitecheck-ci-deployer` with their IAM bindings, optional budget |
| `platform/` | Disposable, billable; destroyed after the demo | GKE Autopilot cluster, node service account, static IPs (added later) |

State is stored in the private, versioned bucket `gs://<project_id>-tfstate` (prefixes `foundation` and `platform`), created once by `bootstrap_state.sh`.

## Prerequisites

- Terraform **1.16.7** exactly (`terraform version`); the modules refuse other versions.
- Google Cloud SDK (`gcloud`), logged in with an account that is Owner of the project.
- A shell with bash (WSL2 or Git Bash) for `bootstrap_state.sh`.

## First-time setup

```bash
gcloud auth login
```

```bash
gcloud auth application-default login
```

```bash
GCP_PROJECT_ID=<project_id> infra/terraform/bootstrap_state.sh
```

```bash
cd infra/terraform/foundation
```

```bash
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` (project ID, numeric GitLab project ID, optional billing account), then:

```bash
terraform init -backend-config="bucket=<project_id>-tfstate"
```

```bash
terraform plan -out=tfplan
```

Review the summary (`N to add, 0 to change, 0 to destroy`), then:

```bash
terraform apply tfplan
```

```bash
terraform output
```

## GitLab CI/CD variables

Copy the outputs into GitLab → *Settings → CI/CD → Variables*. Mark every variable **Protected** (only protected branches and tags get it); none of them is a secret, so they do not need to be masked.

| GitLab variable | `terraform output` |
|---|---|
| `GCP_PROJECT_ID` | `gcp_project_id` |
| `GCP_PROJECT_NUMBER` | `gcp_project_number` |
| `GCP_REGION` | `gcp_region` |
| `GCP_WIF_PROVIDER` | `gcp_wif_provider` |
| `GCP_SA_PUBLISHER` | `gcp_sa_publisher` |
| `GCP_SA_DEPLOYER` | `gcp_sa_deployer` |

`GKE_CLUSTER_NAME`, `GKE_LOCATION`, `STAGING_URL` and `PRODUCTION_URL` come with the `platform` module and the Kubernetes setup.

## Day-to-day

- Change the `.tf` files in a merge request; `lint:terraform` checks formatting, validity, tflint rules and Trivy misconfigurations.
- After the merge, run `terraform plan` and `terraform apply` locally from `main`.
- A `plan` without code changes must report `No changes.`; anything else is drift from a manual change, and `apply` restores the declared state.

## Teardown

After the assessment:

1. `terraform destroy` in `platform` (the billable part).
2. Remove the two DNS records at Cloudflare.
3. Optionally `terraform destroy` in `foundation` (almost free; the registry holds the images).
4. To remove everything, including the state bucket: Google Cloud console → *IAM & Admin → Settings → Shut down* for the project.

## Security rules

- No service-account keys (`google_service_account_key` is never used) and no secrets in variables, outputs or state.
- IAM only through additive `*_iam_member` resources, so existing access is never removed.
- CI authenticates with short-lived tokens through Workload Identity Federation; only protected refs of GitLab project `88222865` are accepted.
