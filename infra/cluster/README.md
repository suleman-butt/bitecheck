# Cluster setup after Terraform

Steps after `terraform apply` in [`infra/terraform/platform`](../terraform/README.md). Run by the project owner once per cluster (again after a destroy and recreate). Everything inside the namespaces is deployed by the pipeline afterwards.

## Prerequisites

- `kubectl` and the GKE login plugin:

```bash
gcloud components install gke-gcloud-auth-plugin
```

- Credentials for the cluster (the `get_credentials_command` output of the `platform` module):

```bash
gcloud container clusters get-credentials bitecheck --region europe-west3 --project <project_id>
```

## 1. Namespaces and staging Secret

```bash
infra/cluster/bootstrap_namespaces.sh
```

The script

- refuses to run unless the current `kubectl` context is the GKE cluster `bitecheck`;
- applies [`k8s/cluster/namespaces.yaml`](../../k8s/cluster/namespaces.yaml): `bitecheck-stage` and `bitecheck-prod` with Pod Security Admission `restricted` (enforce, warn, audit);
- asks for `OFF_BASIC_AUTH` with a hidden prompt (for the Open Food Facts staging server this is the publicly documented `off:off`) and creates the Secret `bitecheck-off-auth` in `bitecheck-stage`. The value goes to `kubectl` through stdin, never through a command line, a file or Git.

Running it again re-applies the namespaces and keeps the existing Secret; `REPLACE_SECRET=true` replaces it.

Namespaces are cluster-scoped and stay with the owner: the CI deployer only deploys into existing namespaces.

## 2. First deployment (by hand, once)

Before the pipeline deploys (SPEC-02 M10), an image that already exists in Artifact Registry is deployed to staging by hand, the same way the pipeline will do it: set the digest in a temporary copy of the overlay, then apply it.

```bash
tmp="$(mktemp -d)" && cp -r k8s "$tmp/"
```

```bash
(cd "$tmp/k8s/overlays/staging" && kustomize edit set image bitecheck=europe-west3-docker.pkg.dev/<project_id>/bitecheck/bitecheck@sha256:<digest>)
```

```bash
kubectl apply -k "$tmp/k8s/overlays/staging"
```

```bash
kubectl -n bitecheck-stage rollout status deployment/bitecheck --timeout=10m
```

Check without DNS or HTTPS:

```bash
kubectl -n bitecheck-stage port-forward service/bitecheck 8080:80
```

Then open `http://localhost:8080/version` in another shell or the browser.

The overlay also creates the Ingress, the FrontendConfig and the Google-managed certificate. The certificate stays `Provisioning` until the Cloudflare record points to the static IP (K3).

## Costs

Pods on Autopilot are billed by their resource requests (staging: 2 Spot Pods at 250m CPU / 256 Mi; production: 2 regular pods). Each Ingress creates an external Application Load Balancer with one forwarding rule. Scale to zero or `terraform destroy` in `platform` when the cluster is not needed.
