# BiteCheck infrastructure (Terraform)

All Google Cloud resources of BiteCheck are described here. Terraform is run **by hand** by the project owner, never by the pipeline; the pipeline only validates the code (`lint:terraform`).

| Root module | Lifecycle | Creates |
|---|---|---|
| `foundation/` | Long-lived, almost free; never destroyed during the project | APIs, Artifact Registry repository `bitecheck`, Workload Identity Federation for GitLab CI, CI service accounts `bitecheck-ci-publisher` and `bitecheck-ci-deployer` with their IAM bindings, optional budget |
| `platform/` | Disposable, billable; destroyed after the demo | GKE Autopilot cluster `bitecheck` (`europe-west3`, release channel Regular), node service account `bitecheck-gke-nodes` with its IAM bindings, global static IPs `bitecheck-stage-ip` and `bitecheck-prod-ip` |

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

`GKE_CLUSTER_NAME` and `GKE_LOCATION` come from the `platform` outputs (below). `STAGING_URL` (`https://bitecheck-stage.sulemanb.com`) and `PRODUCTION_URL` (`https://bitecheck.sulemanb.com`) are set by hand, also Protected.

## Platform (cluster)

Needs `foundation` (APIs, registry). Takes about 10 minutes, mostly the cluster.

```bash
cd infra/terraform/platform
```

```bash
cp terraform.tfvars.example terraform.tfvars
```

Set `project_id`, then:

```bash
terraform init -backend-config="bucket=<project_id>-tfstate"
```

```bash
terraform plan -out=tfplan
```

```bash
terraform apply tfplan
```

```bash
terraform output
```

| Output | Use |
|---|---|
| `gke_cluster_name` | GitLab variable `GKE_CLUSTER_NAME` (Protected) |
| `gke_location` | GitLab variable `GKE_LOCATION` (Protected) |
| `staging_ip` | Cloudflare A record `bitecheck-stage` → this IP, **DNS only** |
| `production_ip` | Cloudflare A record `bitecheck` → this IP, **DNS only** |
| `get_credentials_command` | `kubectl` access for the owner |

Then continue with the Kubernetes setup (namespaces, staging Secret, first deployment; see the main README).

Costs while it runs: the Autopilot management fee is covered by GKE's free-tier credit for one cluster per billing account; pods are billed by their resource requests; reserved static IPs are billed, a little more while unused. `terraform destroy` in `platform` removes all of it.

## Day-to-day

- Change the `.tf` files in a merge request; `lint:terraform` checks formatting, validity, tflint rules and Trivy misconfigurations.
- After the merge, run `terraform plan` and `terraform apply` locally from `main`.
- A `plan` without code changes must report `No changes.`; anything else is drift from a manual change, and `apply` restores the declared state.

## Teardown

After the assessment:

1. Remove the two DNS records at Cloudflare, so they never point to an IP address that belongs to someone else.
2. Delete both Ingresses **before** the cluster. GKE created the load balancers, not Terraform: without this step they are left behind, keep costing money and block the deletion of the static IPs.

   ```bash
   kubectl delete ingress bitecheck -n bitecheck-stage
   ```

   ```bash
   kubectl delete ingress bitecheck -n bitecheck-prod
   ```

   Continue when this list is empty:

   ```bash
   gcloud compute forwarding-rules list --project <project_id>
   ```

3. `terraform destroy` in `platform` (the billable part: cluster, node service account, both static IPs; `deletion_protection` is `false` on purpose, DR-060).
4. `terraform destroy` in `foundation` (registry with all images, CI identity, budget). The budget belongs to the billing account, so shutting down the project alone would not remove it.
5. Shut down the project, which also removes the state bucket: Google Cloud console → *IAM & Admin → Settings → Shut down*. It can be restored for 30 days; the project ID can never be used again.

To create everything again, follow *Bring it back online* in the [main README](../../README.md#bring-it-back-online).

## Security rules

- No service-account keys (`google_service_account_key` is never used) and no secrets in variables, outputs or state.
- IAM only through additive `*_iam_member` resources, so existing access is never removed.
- CI authenticates with short-lived tokens through Workload Identity Federation; only protected refs of GitLab project `88222865` are accepted.
