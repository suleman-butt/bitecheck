# BiteCheck — Check before you bite

[![pipeline status](https://gitlab.com/sulemanb/devops-cloud/bitecheck/badges/main/pipeline.svg)](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines?ref=main)
[![coverage report](https://gitlab.com/sulemanb/devops-cloud/bitecheck/badges/main/coverage.svg)](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines?ref=main)
[![latest release](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/badges/release.svg)](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/releases)

BiteCheck helps shoppers with food allergies check a product before buying it. You select your allergens once, then scan a product barcode with your phone camera (or type it in), and BiteCheck shows the product with a clear verdict — **Contains**, **May contain**, **None of your allergens listed** or **Not enough data** — based on the 14 allergens of Regulation (EU) No 1169/2011, Annex II. A badge also shows whether the product is vegan or vegetarian according to Open Food Facts' ingredient analysis. The allergen list is sorted alphabetically and can be folded after the selection, so the scanner fits on a phone screen without scrolling. Product data comes live from [Open Food Facts](https://world.openfoodfacts.org); nothing about you is stored on the server.

> **Status: offline since December 2026.** The university project is finished and passed, so its Google Cloud resources were removed to avoid costs. `bitecheck.sulemanb.com` and `bitecheck-stage.sulemanb.com` no longer respond. The complete platform is described as code and can be created again with Terraform: see [Bring it back online](#bring-it-back-online). Without Google Cloud, the app still [runs locally](#run-locally-wsl2) or [with Docker](#build-and-run-with-docker).

## About this project

BiteCheck is a university project, developed by Suleman Butt in the M.Sc. DevOps & Cloud Computing at IU International University. It is a technical demonstrator for educational purposes: a small but complete web application that shows how a containerised service is built, tested, secured and continuously deployed to Kubernetes on Google Cloud, with the whole platform described as code.

| Area | What the project shows |
|---|---|
| Application | Python / FastAPI service with a plain HTML + JavaScript page, live data from Open Food Facts, caching and graceful degradation |
| Container | Small, non-root, read-only Docker image, scanned for vulnerabilities |
| CI/CD | GitLab pipeline with quality and security gates, one image per commit, automatic staging, manual production, automatic releases and rollback |
| Kubernetes | GKE Autopilot with two namespaces, rolling updates without downtime, probes, HTTPS with managed certificates |
| Infrastructure as code | Terraform for registry, identity, cluster and IP addresses; keyless access from CI |

---

## Architecture

![Architecture: browser, BiteCheck container and Open Food Facts](docs/diagrams/architecture.png)

- **Stateless:** no database. Each pod has its own in-memory cache, so any number of replicas can run.
- **Graceful degradation:** if Open Food Facts is slow, down or rate-limiting, BiteCheck serves the last known product data (marked `stale`) or answers `503` with `Retry-After: 30`. Readiness never depends on Open Food Facts.
- **One image, one process:** the same container serves the web page (`/`, `/static/*`) and the API.

| Endpoint | Purpose |
|---|---|
| `GET /` | Web page |
| `GET /api/v1/allergens` | The 14 EU allergens |
| `GET /api/v1/products/{barcode}?allergens=milk,nuts` | Product lookup and allergen verdict |
| `GET /health/live`, `GET /health/ready` | Kubernetes liveness / readiness probes |
| `GET /version` | Version, commit, build time, environment |
| `GET /docs`, `GET /openapi.json` | Swagger UI / OpenAPI |

---

## Run locally (WSL2)

Requires Python 3.12.

```bash
python3.12 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements-dev.txt
```

```bash
uvicorn app.main:app --reload --port 8080
```

Open <http://localhost:8080>. The camera works on `localhost` without HTTPS.

On Windows without WSL2, activate the venv with `.venv\Scripts\activate` instead. Everything else is the same.

To use the Open Food Facts **staging** server instead of production:

```bash
OFF_BASE_URL=https://world.openfoodfacts.net OFF_BASIC_AUTH=off:off uvicorn app.main:app --reload --port 8080
```

## Tests and lint

```bash
ruff check .
```

```bash
ruff format --check .
```

```bash
pytest --junitxml=reports/junit.xml --cov=app --cov-report=term --cov-report=xml:reports/coverage.xml --cov-fail-under=85
```

The tests never call the real Open Food Facts API: all HTTP calls are mocked with `respx`, and a test-wide guard fails any call that is not mocked. Time-dependent logic (cache, rate limiter) uses an injected fake clock.

Current state: 214 tests, 99 % line coverage; `barcode.py`, `allergens.py`, `assessment.py`, `normalise.py` and `off_client.py` at 100 %.

## Build and run with Docker

```bash
docker build --build-arg APP_VERSION=1.0.0 --build-arg GIT_COMMIT_SHA=abc1234 --build-arg BUILD_TIME=2026-10-28T12:00:00Z -t bitecheck:local .
```

```bash
docker run --rm -p 8080:8080 bitecheck:local
```

Then check:

```bash
curl http://localhost:8080/health/ready
```

```bash
curl http://localhost:8080/version
```

and open <http://localhost:8080>. More checks:

```bash
docker run --rm bitecheck:local id -u
```

prints `10001` (non-root), and the container also runs with a read-only root filesystem:

```bash
docker run --rm --read-only --tmpfs /tmp -p 8080:8080 bitecheck:local
```

Image facts: multi-stage build on `python:3.12-slim` with current Debian security updates, about 140–157 MB uncompressed depending on the Docker storage back-end (about 53 MB compressed), runs as UID/GID 10001, Uvicorn is PID 1 and shuts down gracefully on `SIGTERM`, no Docker `HEALTHCHECK` (Kubernetes probes are used).

> On Windows, run Docker commands in PowerShell or WSL2, not Git Bash: Git Bash rewrites `/tmp` into a Windows path.

## Configuration

All settings are environment variables.

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `8080` | Listen port |
| `APP_ENV` | `local` | `local` / `staging` / `production` |
| `LOG_LEVEL` | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR` |
| `APP_VERSION` | `0.0.0-dev` | Injected at build |
| `GIT_COMMIT_SHA` | `unknown` | Injected at build |
| `BUILD_TIME` | `unknown` | ISO 8601, injected at build |
| `OFF_BASE_URL` | `https://world.openfoodfacts.org` | Staging: `https://world.openfoodfacts.net` |
| `OFF_BASIC_AUTH` | *(empty)* | `off:off` for the OFF staging server; treat as a secret in Kubernetes |
| `OFF_CONTACT_EMAIL` | `contact@example.com` | Goes into the User-Agent; set the real value at deploy time |
| `OFF_TIMEOUT_SECONDS` | `3.0` | Upstream timeout |
| `OFF_MAX_REQUESTS_PER_MINUTE` | `6` | Per-pod outbound limit (2 replicas stay below Open Food Facts' 15/min) |
| `CACHE_MAX_ENTRIES` | `1000` | Cache size |
| `CACHE_TTL_SECONDS` | `86400` | Found products |
| `CACHE_NOT_FOUND_TTL_SECONDS` | `3600` | Not-found results |

Logs are JSON on stdout, one object per line, with a request ID (`X-Request-ID`) on every line.

## Privacy

Allergy information is health data (GDPR Art. 9), so BiteCheck is built to keep it away from the server:

- Your allergen selection is stored **only in your browser** (`localStorage`, key `bitecheck.allergens`).
- It is sent with each lookup and used only to compute the verdict. The server **never stores and never logs** it: logs contain the route template (e.g. `/api/v1/products/{barcode}`), never query strings. An automated test asserts this.
- Whether the allergen section is folded is also stored only in the browser (`bitecheck.allergensCollapsed`).
- No accounts, no cookies, no analytics, no trackers. The page loads nothing from other sites except product pictures from `images.openfoodfacts.org`.

## Disclaimer

BiteCheck gives information, not medical advice. Product data comes from Open Food Facts, a community database. It can be incomplete or out of date. **Always check the packaging.** BiteCheck never calls a product "safe".

## Data attribution

- Product data: © Open Food Facts contributors, [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- Product images: © Open Food Facts contributors, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
- Barcode scanning: [html5-qrcode](https://github.com/mebjas/html5-qrcode) 2.3.8, Apache-2.0, vendored in `app/static/vendor/`.

## CI/CD

> While the project is offline, the merge-request checks still work, but the jobs that need Google Cloud (`image:publish` and everything after it) fail on `main`. The sections below describe the running system.

Every change goes through a GitLab merge request. The pipeline (`.gitlab-ci.yml`) checks it, builds the image once, deploys it to staging automatically and to production after a click.

![CI/CD pipeline from merge request to release](docs/diagrams/cicd-pipeline.png)

| Stage | Job | When | Runs |
|---|---|---|---|
| `lint-test-security` | `check:version` | MR, main, branch | `ci/check_version.sh`: `VERSION` is SemVer and has a `CHANGELOG.md` section |
| `lint-test-security` | `lint:python` | MR, main, branch | `ruff check .` and `ruff format --check .` |
| `lint-test-security` | `lint:dockerfile` | MR, main, branch | `hadolint Dockerfile` |
| `lint-test-security` | `lint:shell` | MR, main, branch | `shellcheck` on all scripts in `ci/` and `infra/` |
| `lint-test-security` | `lint:k8s` | MR, main, branch | `ci/validate_k8s.sh`: render both Kustomize overlays, kubeconform (strict, incl. GKE resources), security and readiness-probe checks |
| `lint-test-security` | `lint:terraform` | MR, main, branch | `terraform fmt`/`validate`, tflint, Trivy misconfiguration scan (no cloud access) |
| `lint-test-security` | `security:dependencies` | MR, main, branch | `pip-audit -r requirements.txt` |
| `lint-test-security` | `security:secrets` | MR, main, branch | `gitleaks` over the full history of the commit |
| `lint-test-security` | `test:pytest` | MR, main, branch | tests with JUnit and coverage reports on the merge request; fails below 85 % |
| `build` | `image:verify` | MR | `ci/build_and_test_image.sh`: build, size check (≤ 200 MB), container smoke test, Trivy scan — nothing is pushed |
| `build` | `image:publish` | main | the same checks, then keyless login and push to Artifact Registry as `<short SHA>`; digest saved in `build.env` |
| `staging` | `deploy:staging` | main, automatic | `ci/deploy.sh staging`: deploy the digest to `bitecheck-stage`, wait for the rollout, undo it automatically if it fails |
| `staging` | `smoke:staging` | main, automatic | `ci/smoke_test.sh` against `https://bitecheck-stage.sulemanb.com`: commit and environment, allergens, page, valid TLS |
| `staging` | `rollback:staging` | main, manual | `ci/rollback.sh staging` (`kubectl rollout undo`), then smoke test |
| `production` | `deploy:production` | main, **manual** | the same digest to `bitecheck-prod`; can only start after `smoke:staging` passed |
| `production` | `smoke:production` | main, automatic | smoke test against `https://bitecheck.sulemanb.com` |
| `production` | `rollback:production` | main, manual | `ci/rollback.sh production`, then smoke test |
| `production` | `release:publish` | main, after `smoke:production`, only if `VERSION` changed | `ci/publish_release.sh`: creates the tag `v<VERSION>` and a GitLab Release with the CHANGELOG section as notes |
| `release` | `release:retag` | tags `v*` | `ci/retag_release.sh`: adds the git tag (e.g. `v1.1.0`) as image tag to the image built for that commit — no rebuild |

All jobs of `lint-test-security` run in parallel. **Documentation-only changes** (README, `docs/`, CHANGELOG, …) run only `check:version` and `security:secrets` (under a minute): no tests, no image, no deployment. Any change to code, tests, scripts, manifests, Terraform, the Dockerfile, dependencies, `VERSION` or the pipeline runs the full pipeline. `image:verify` and `image:publish` start only after all of them except `lint:terraform` have passed. Pipelines run for merge requests, for `main`, and for branches without a merge request (no duplicate pipeline while a merge request is open). Each commit on `main` is built once; deployments use its digest, never a tag. Only protected branches and tags get the Google Cloud variables and a token that Google accepts; merge-request pipelines have no cloud access. `VERSION` is the single source of the application version.

**How a change reaches production:** merge request (pipeline green, threads resolved) → merge → `main` pipeline builds and publishes the image → `deploy:staging` and `smoke:staging` run automatically → the maintainer checks staging and clicks **`deploy:production`** (the pipeline shows *blocked* until then) → `smoke:production`. If the change bumped `VERSION`, `release:publish` then creates the tag `v<VERSION>` and the GitLab Release automatically, and the tag pipeline adds the version tag to the image. Clicking `deploy:production` is the release decision; there is no separate tagging step.

**Rolling back:**
1. *Automatic:* a rollout that does not become ready within 180 s is undone by `deploy.sh`; the old pods keep serving and the job fails.
2. *Manual, Kubernetes level:* start `rollback:staging` / `rollback:production` in a `main` pipeline (`kubectl rollout undo` to the previous revision).
3. *Manual, GitLab level:* *Operate → Environments →* environment *→* an older deployment *→ Re-deploy*. It re-runs that deploy job with its own image digest.

**Google Cloud access:** jobs authenticate without keys. Each job that needs Google Cloud receives a short-lived GitLab ID token, which Workload Identity Federation exchanges for a token of one of two service accounts: `bitecheck-ci-publisher` (push images) or `bitecheck-ci-deployer` (deploy to GKE). Google accepts only tokens from protected refs of this project, so merge-request pipelines have no cloud access. No service-account key exists. Details: [infra/terraform/README.md](infra/terraform/README.md).

**CI/CD variables** (*Settings → CI/CD → Variables*, all **Protected**, none secret): `GCP_PROJECT_ID`, `GCP_PROJECT_NUMBER`, `GCP_REGION`, `GCP_WIF_PROVIDER`, `GCP_SA_PUBLISHER`, `GCP_SA_DEPLOYER` (from `terraform output` in `foundation`), `GKE_CLUSTER_NAME`, `GKE_LOCATION` (from `platform`), `STAGING_URL`, `PRODUCTION_URL`. The image path is derived from them; the only runtime secret is a Kubernetes Secret created by the owner.

A failed smoke test does not roll back automatically (it can be a load balancer or DNS problem); the manual rollback is then available.

**Demonstrated** (details in [docs/PIPELINE_EVIDENCE.md](docs/PIPELINE_EVIDENCE.md)):

| Demo | What happened |
|---|---|
| Broken change (MR !19) | A wrong allergen rule failed 4 tests; GitLab blocked the merge, no image was built |
| Feature + release 1.1.0 (MR !20) | Vegan / vegetarian badge: merge → staging automatically → production by click; 651 requests during the staging rollout, all answered with 200 |
| Failed release (MR !22) | Passed CI, but the staging pods could not start; the pipeline undid the rollout automatically, the old pods kept serving, production was skipped |
| Release 1.2.0 (MR !24) | Light blue design; after production the pipeline created tag `v1.2.0`, the GitLab Release and the version tag of the image by itself |
| Front-end releases 1.3.0–1.3.2 (MR !27–!29) | Foldable sorted allergen list, faster scanning, intro and project footer, browser-cache fix. Each merge went to staging automatically; only 1.3.2 was promoted to production and released |

**Container smoke test** (`ci/container_smoke_test.sh`): runs the image with a read-only root filesystem and checks `/health/live`, `/health/ready`, `/version` (version and commit match the build), `/api/v1/allergens` (14 items), the page and its `Content-Security-Policy` header, and that the process runs as UID 10001. It never calls Open Food Facts. It also works locally:

```bash
EXPECTED_VERSION=1.0.0 EXPECTED_COMMIT_SHA=abc1234 ci/container_smoke_test.sh bitecheck:local
```

(for an image built with those two build args).

**Vulnerability policy:** Trivy fails the job on `HIGH` or `CRITICAL` vulnerabilities that have a fix available; the full report (all severities) is kept as a job artifact. Exceptions go into `.trivyignore` only with the CVE, a reason, a review date and a decision record. The runtime image installs current Debian security updates, so fixes are not delayed until the base image is rebuilt.

GitLab project settings:

| Setting | Value |
|---|---|
| Protected branch `main` | Allowed to merge: Maintainers · Allowed to push: no one |
| Protected tags `v*` | Allowed to create: Maintainers |
| Merge checks | Pipelines must succeed · All threads must be resolved |
| Merge method | Merge commit with semi-linear history; squash encouraged; delete source branch by default |
| GitLab container registry | Disabled |

Pipeline runs and evidence: [docs/PIPELINE_EVIDENCE.md](docs/PIPELINE_EVIDENCE.md).

## Kubernetes deployment

When it is online, BiteCheck runs on GKE Autopilot in `europe-west3`, in two namespaces, each served over HTTPS with a Google-managed certificate. Every merge to `main` is deployed to staging by the pipeline; production follows after a click (see CI/CD). The first images were deployed by hand before the deployment jobs existed.

![Kubernetes deployment on GKE Autopilot](docs/diagrams/kubernetes.png)

Setup order: Terraform `foundation` and `platform` ([infra/terraform/README.md](infra/terraform/README.md)) → namespaces and staging Secret ([infra/cluster/README.md](infra/cluster/README.md)) → Cloudflare A records (DNS only) → deployment.

| Environment | Namespace | URL | Replicas |
|---|---|---|---|
| Staging | `bitecheck-stage` | `https://bitecheck-stage.sulemanb.com` | 2 (Spot Pods) |
| Production | `bitecheck-prod` | `https://bitecheck.sulemanb.com` | 2 |

```
k8s/
├── cluster/namespaces.yaml   # namespaces with Pod Security Admission "restricted" (applied once by the owner)
├── base/                     # Deployment, Service, ServiceAccount, BackendConfig, PodDisruptionBudget
└── overlays/
    ├── staging/              # ConfigMap, Spot Pods, OFF staging credentials (Secret), Ingress, certificate
    └── production/           # ConfigMap, Ingress, certificate
```

- **Releases** are rolling updates: one extra pod is started and must be ready before an old one stops (`maxSurge: 1`, `maxUnavailable: 0`). On shutdown, a 5 s `preStop` pause lets the load balancer stop sending traffic, then Uvicorn finishes in-flight requests.
- **Probes:** a startup probe gives the app up to 90 s to start (cold starts at 250m CPU take 10–40 s); then readiness (`/health/ready`) and liveness (`/health/live`) take over.
- **Security:** pods run as UID 10001 with a read-only root filesystem, no privilege escalation, all capabilities dropped and no Kubernetes API token.
- **Images** are referenced by digest. The pipeline sets the digest in a temporary copy of the overlay:

```bash
kustomize edit set image bitecheck=europe-west3-docker.pkg.dev/<project>/bitecheck/bitecheck@sha256:<digest>
```

Useful commands (namespace `bitecheck-stage` or `bitecheck-prod`):

| Purpose | Command |
|---|---|
| Rollout progress | `kubectl -n bitecheck-prod rollout status deployment/bitecheck` |
| Rollout history | `kubectl -n bitecheck-prod rollout history deployment/bitecheck` |
| Roll back | `kubectl -n bitecheck-prod rollout undo deployment/bitecheck` |
| Logs | `kubectl -n bitecheck-prod logs deployment/bitecheck` |
| Certificate status | `kubectl -n bitecheck-prod describe managedcertificate bitecheck` |

**Costs and teardown:** 4 pods at 250m CPU / 256 Mi (staging on Spot), two load balancers and two static IPs; the Autopilot management fee is covered by GKE's free-tier credit. Teardown steps: [infra/terraform/README.md](infra/terraform/README.md#teardown).

Render and validate the manifests locally (needs `kustomize`, `kubeconform` and `yq` on `PATH`):

```bash
kustomize build k8s/overlays/staging
```

```bash
ci/validate_k8s.sh
```

## Infrastructure (Terraform)

Every layer of BiteCheck is declarative and in Git:

| Layer | Tool | Source of truth |
|---|---|---|
| Cloud infrastructure (registry, identity, cluster, IPs) | Terraform | `infra/terraform/` |
| Workloads in the cluster | Kustomize + `kubectl` | `k8s/` |
| Delivery process | GitLab CI | `.gitlab-ci.yml`, `ci/` |
| Application | Python / FastAPI / Docker | `app/`, `Dockerfile` |

![Google Cloud infrastructure created with Terraform](docs/diagrams/infrastructure.png)

| Root module | Creates | Lifecycle |
|---|---|---|
| `foundation` | APIs, Artifact Registry repository, Workload Identity Federation for GitLab CI, CI service accounts with least-privilege IAM, 50 EUR budget | Long-lived, almost free |
| `platform` | GKE Autopilot cluster `bitecheck` (release channel Regular), dedicated node service account (log/metric writer, image reader on `bitecheck` only), two global static IPs | Disposable; the billable part |

- **Keyless:** Terraform uses the owner's Application Default Credentials; CI jobs exchange short-lived GitLab OIDC tokens for Google credentials. No service-account keys exist.
- **Remote state** in the private, versioned bucket `gs://<project>-tfstate`, created once by `infra/terraform/bootstrap_state.sh`.
- Terraform runs locally from a saved, reviewed plan; the pipeline only validates the code (`lint:terraform`).

Workflow (details, CI/CD variables and teardown in [infra/terraform/README.md](infra/terraform/README.md)):

```bash
GCP_PROJECT_ID=<project> infra/terraform/bootstrap_state.sh
```

```bash
cd infra/terraform/foundation && terraform init -backend-config="bucket=<project>-tfstate"
```

```bash
terraform plan -out=tfplan
```

```bash
terraform apply tfplan
```

The same `init` / `plan` / `apply` in `infra/terraform/platform` creates the cluster (about 10 minutes). Teardown: [infra/terraform/README.md](infra/terraform/README.md#teardown).

### Bring it back online

Needs a Google Cloud project with billing enabled, Owner access, Terraform 1.16.7, `gcloud` and `kubectl`. The old project ID cannot be used again, so take a new one; it is a variable, no code changes are needed.

1. **State bucket and `foundation`:** run `bootstrap_state.sh`, then `init` / `plan` / `apply` in `infra/terraform/foundation` (registry, CI identity, budget).
2. **`platform`:** `init` / `plan` / `apply` in `infra/terraform/platform` (cluster and two static IPs, about 10 minutes).
3. **GitLab variables:** update the CI/CD variables with the new `terraform output` values of both modules.
4. **DNS:** create the A records `bitecheck` and `bitecheck-stage` (DNS only) with the new static IPs.
5. **Cluster setup:** fetch the `kubectl` credentials and run `infra/cluster/bootstrap_namespaces.sh` ([infra/cluster/README.md](infra/cluster/README.md)).
6. **Deploy:** GitLab → *Build → Pipelines → Run pipeline* on `main`. It builds the image and deploys it to staging; then click `deploy:production`.

Google issues the HTTPS certificates only after DNS points to the new IPs, which can take up to an hour. Until then `smoke:staging` and `smoke:production` fail; retry them once the certificates are `Active`. `release:publish` also fails if `VERSION` was already released; this is harmless, or bump `VERSION` first for a new release. Step-by-step commands: [infra/terraform/README.md](infra/terraform/README.md).

---

## Manual checks

| Check | Result |
|---|---|
| Scan a real barcode on a phone over HTTPS | **Passed** (`https://bitecheck.sulemanb.com`; faster scanning since 1.3.0) |
| Over plain HTTP the scan button is disabled with a hint; typing the barcode works | **Passed** (page opened via the LAN IP) |
| Scan a real barcode with a desktop webcam on `http://localhost:8080` | **Passed** |
| Fold the allergen section on desktop and phone; state kept after reload | **Passed** (1.3.2) |

## Project documentation

- [CHANGELOG.md](CHANGELOG.md) — release history
- [docs/DECISIONS.md](docs/DECISIONS.md) — decision records
- [docs/IMPLEMENTATION_LOG.md](docs/IMPLEMENTATION_LOG.md) — what was done per project phase, verification, problems
- [docs/PIPELINE_EVIDENCE.md](docs/PIPELINE_EVIDENCE.md) — pipeline runs, evidence, delivery metrics
- [docs/diagrams/](docs/diagrams/) — the diagrams of this README as Excalidraw sources (`.excalidraw`, open and edit at <https://excalidraw.com>) with PNG and SVG exports

## Licence

BiteCheck's code is released under the [MIT licence](LICENSE). Third-party components and data keep their own licences (see *Data attribution*).
