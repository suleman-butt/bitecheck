# Changelog

All notable changes to BiteCheck are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.3.2] - 2026-11-15

### Fixed
- Browsers kept running an old `app.js` and `styles.css` after a deployment (e.g. the Hide button did nothing on desktop, the allergens were not sorted, the design stayed green after 1.2.0). The page and its files are now sent with `Cache-Control: no-cache`, so the browser checks for a new version on every load; unchanged files are answered with `304 Not Modified`.

### Changed
- Tagline "[ Check before you bite ]" next to the title, and a one-line description below it.

## [1.3.1] - 2026-11-15

### Changed
- Short description under the title: how BiteCheck works in two sentences.
- Footer without repeated texts: the disclaimer and the Open Food Facts attribution stay on the result card; the footer keeps one line about the university project and one with version and API docs.

## [1.3.0] - 2026-11-15

Easier use on phones.

### Added
- The "My allergens" section can be folded with a Hide / Show button; folded, it shows a one-line summary of the selection. The state is remembered on the device.
- Footer with the project background: university project and technical demonstrator, developer and programme (MSc DevOps & Cloud Computing, IU International University), data source, API docs and version.
- Short vibration on phones when a barcode is recognised, and a tip for holding the barcode.

### Changed
- Allergens are listed in alphabetical order, on the chips and in the result list.
- Faster barcode scanning: the browser's own barcode detector is used where available (Chrome on Android), the back camera runs in HD with continuous autofocus where supported, the scan area is a wide box that fits 1-D barcodes, and frames are checked 15 times per second instead of 10.
- Documentation-only changes run only `check:version` and `security:secrets`; tests, image build and deployments run only when code, manifests, infrastructure, dependencies, `VERSION` or the pipeline change.

## [1.2.0] - 2026-11-09

Light blue design and automatic releases.

### Changed
- The page uses a light blue background with dark blue buttons, headings and links instead of green; contrast stays at WCAG AA (text 14.5:1, white on blue 8.4:1). The allergen verdict colours are unchanged.
- Tag pipelines are named "Release v<VERSION>" in the pipeline list.

### Added
- Automatic releases: `release:publish` creates the tag `v<VERSION>` and a GitLab Release with the CHANGELOG notes after the production smoke test, whenever a merge changed `VERSION` (`ci/publish_release.sh`).

## [1.1.0] - 2026-11-09

Continuous deployment to Google Kubernetes Engine (SPEC-02 M7–M10, SPEC-03, SPEC-04) and a vegan / vegetarian badge.

### Added
- Vegan / vegetarian badge on the result card, from the Open Food Facts ingredient analysis (`ingredients_analysis_tags`); new response field `diet` with `vegan` and `vegetarian`, each `yes`, `no`, `maybe` or `unknown`. A negative tag wins over a doubtful or positive one.
- GitLab CI pipeline with quality and security gates (CI-04, CI-05): `verify` stage with ruff lint and format check, hadolint, shellcheck, VERSION/CHANGELOG check, pytest with JUnit and Cobertura reports and the 85 % coverage threshold, pip-audit on runtime dependencies and gitleaks secret scan; merge-request, `main` and branch pipelines without duplicates (SPEC-02 M7).
- `VERSION` file (single source of the application version) and `ci/check_version.sh`.
- Container image check in merge requests (`image:verify`, Docker-in-Docker): build with version, commit and build time, 200 MB size limit, smoke test of the running read-only container (`ci/container_smoke_test.sh`) and Trivy vulnerability scan that fails on fixable HIGH/CRITICAL findings, with the full report as artifact (`ci/build_and_test_image.sh`, empty `.trivyignore`).
- Kubernetes manifests for GKE Autopilot (SPEC-03 K1, K-01…K-04, §8): Kustomize base with Deployment (2 replicas, rolling update without capacity loss, readiness and liveness probes, graceful shutdown, non-root, read-only root filesystem, no service-account token), Service with container-native load balancing, BackendConfig, PodDisruptionBudget and ServiceAccount; overlays for staging (Spot Pods, Open Food Facts staging server and credentials Secret) and production with ConfigMap, Ingress, Google-managed certificate and HTTP→HTTPS redirect; namespaces with Pod Security Admission `restricted`.
- Cluster setup after Terraform (SPEC-03 K2): `infra/cluster/bootstrap_namespaces.sh` applies the namespaces and creates the staging Secret from a hidden prompt; `infra/cluster/README.md` with the first deployment by hand.
- Staging and production served over HTTPS (SPEC-03 K3): `https://bitecheck-stage.sulemanb.com` and `https://bitecheck.sulemanb.com` with Google-managed certificates, HTTP→HTTPS redirect, Cloudflare records DNS only.
- Continuous deployment (SPEC-02 M10): `deploy:staging` and `smoke:staging` after every merge to `main`, manual `deploy:production` of the same digest after the staging smoke test, `smoke:production`, manual `rollback:staging` / `rollback:production`; automatic `kubectl rollout undo` when a rollout fails (`ci/deploy.sh`, `ci/smoke_test.sh`, `ci/rollback.sh`, `ci/k8s_env.sh`). The quality gate stage is named `lint-test-security`; its jobs run in parallel.
- `lint:k8s` pipeline job (`ci/validate_k8s.sh`): renders both overlays and validates them with kubeconform in strict mode, including the GKE custom resources, and fails if a Deployment loses `runAsNonRoot`, `readOnlyRootFilesystem` or its readiness probe.
- Terraform infrastructure on Google Cloud (SPEC-04 T-01…T-05, T-08, T-09): `infra/terraform/bootstrap_state.sh` for the private, versioned state bucket; root module `foundation` with the required APIs, the Artifact Registry repository `bitecheck` (immutable tags, cleanup policies), Workload Identity Federation for GitLab CI (bound to the numeric project ID and protected refs), the CI service accounts `bitecheck-ci-publisher` and `bitecheck-ci-deployer` with additive IAM bindings and no keys, and a 50 EUR budget; outputs for the GitLab CI/CD variables; `infra/terraform/README.md`.
- Terraform root module `platform` (SPEC-04 T-06, T-07): GKE Autopilot cluster `bitecheck` in `europe-west3` (release channel Regular), dedicated node service account `bitecheck-gke-nodes` with the minimal node role and read access to the `bitecheck` repository only, and the global static IPs `bitecheck-stage-ip` and `bitecheck-prod-ip`; outputs for `GKE_CLUSTER_NAME`, `GKE_LOCATION` and the DNS records.
- `lint:terraform` pipeline job: `terraform fmt`, `validate`, tflint with the Google ruleset and Trivy misconfiguration scan, without cloud credentials.
- Image publishing on `main` (`image:publish`): the same build, smoke test and scan as in merge requests, then a keyless login through Workload Identity Federation (`ci/gcp_auth.sh`) and a push to Artifact Registry with the short commit SHA as immutable tag; the digest goes to a `build.env` artifact for the deployments. Release tags `v*` (e.g. `v1.1.0`) are added as image tags to the existing image without rebuilding (`release:retag`, `ci/retag_release.sh`).

### Changed
- Kubernetes manifests after the first deployment to GKE: startup probe (cold starts take up to about 40 s at 250m CPU), termination grace period 25 s (Autopilot's limit for Spot Pods), real Open Food Facts contact address `bitecheck@sulemanb.com`.

### Security
- The runtime image installs the Debian security updates released after the base image was built (fixes CVE-2026-76844 and CVE-2026-85091 in `zlib1g`).

## [1.0.0] - 2026-10-28

First release, implementing SPEC-01 v2.1 (milestones M1–M6).

### Added
- **Web page** (mobile-first, no build step): allergen chips saved only in the browser, camera barcode scanner (vendored `html5-qrcode` 2.3.8, Apache-2.0, checksum-verified), manual barcode entry, result card with verdict banner (colour, icon and text), product picture, Nutri-Score, per-allergen status, ingredients, Open Food Facts attribution and disclaimer; footer with version and commit.
- **API:** `GET /api/v1/allergens` (the 14 allergens of Regulation (EU) No 1169/2011, Annex II) and `GET /api/v1/products/{barcode}?allergens=…` with allergen verdict (`contains`, `may_contain`, `not_listed`, `unknown`).
- **Barcode validation:** EAN-8, UPC-A, EAN-13 and GTIN-14 with GS1 check digit; invalid barcodes are rejected without calling Open Food Facts.
- **Open Food Facts client:** one shared `httpx.AsyncClient` per process, User-Agent, optional Basic auth for the staging server, 3 s timeout, no retries; normalisation of product JSON.
- **Resilience:** in-memory cache (24 h for found products, 1 h for not-found), stale-if-error fallback, per-pod token-bucket rate limit (default 6 requests per minute); errors `PRODUCT_NOT_FOUND` (with "add product" link) and `UPSTREAM_UNAVAILABLE` (with `Retry-After: 30`).
- **Platform endpoints:** `GET /health/live`, `GET /health/ready` (503 while starting and from SIGTERM on), `GET /version`; OpenAPI at `/openapi.json`, Swagger UI at `/docs`.
- **Observability and privacy:** JSON logs on stdout with request IDs; one access-log line per request using the route template, never the query string; one log line per Open Food Facts lookup; health checks logged at DEBUG only.
- **Security headers** (CSP, `nosniff`, `no-referrer`, `Permissions-Policy`) on every response, with a relaxed CSP on `/docs` only; uniform JSON error format for all errors.
- **Container:** multi-stage `Dockerfile` on `python:3.12-slim`, non-root UID/GID 10001, OCI labels, build args `APP_VERSION` / `GIT_COMMIT_SHA` / `BUILD_TIME`, no pip in the runtime venv, works with a read-only root filesystem; `.dockerignore`. Image about 157 MB uncompressed, about 53 MB compressed.
- **Quality:** 197 automated tests (all HTTP mocked, fake clock, test-wide network guard), 99.5 % line coverage; ruff lint and format configuration.
- **Documentation:** README, decision records (`docs/DECISIONS.md`), implementation log (`docs/IMPLEMENTATION_LOG.md`), this changelog; MIT `LICENSE`; `.gitattributes` forcing LF line endings.

### Known limitations
- Camera scanning on a phone over HTTPS (AC-14.3) is not yet verified; it needs the HTTPS deployment of SPEC-03.
- The cache is per pod; a shared cache is future work (DR-013, DR-017).

[Unreleased]: https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/compare/v1.2.0...main
[1.2.0]: https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/compare/v1.1.0...v1.2.0
[1.1.0]: https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/compare/v1.0.0...v1.1.0
[1.0.0]: https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/tags/v1.0.0
