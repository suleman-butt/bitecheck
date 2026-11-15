# Decision records

Each record: context → decision → consequences. Numbered in the order they were made.
Status is `Accepted` unless marked otherwise.

---

## DR-001 — Format of the project documentation (§16 missing from the spec)

- **Date:** 2026-10-28 · **Milestone:** M1 · **Status:** Accepted
- **Context:** SPEC-01 refers to §16 (§16.1 CHANGELOG, §16.2 decision-record format, §16.3 implementation log), but the spec ends at §15 plus appendices. The formats are therefore undefined.
- **Decision:** Use the simplest common formats: `CHANGELOG.md` follows *Keep a Changelog 1.1.0*; decision records use this file's layout (ID, date, milestone, status, context, decision, consequences); `docs/IMPLEMENTATION_LOG.md` has one section per milestone with *what was done*, *verification*, *problems and workarounds*, and *open points*.
- **Consequences:** If the missing §16 turns up with a different format, these files need reformatting; the content stays valid.

## DR-002 — Readiness does not depend on Open Food Facts

- **Date:** 2026-10-28 · **Milestone:** M1 · **Status:** Accepted (mandated by AC-02.2)
- **Context:** Kubernetes removes pods that are "not ready" from the load balancer. If readiness checked the external API, an Open Food Facts outage would take every pod out of rotation, so the web page and the "service unavailable" message would disappear too.
- **Decision:** `/health/ready` only reflects this pod's own state (started / shutting down). Upstream failures are handled per request with `503 UPSTREAM_UNAVAILABLE` and stale-if-error (FR-05).
- **Consequences:** The app degrades gracefully. A test asserts that readiness makes no HTTP call.

## DR-003 — Relaxed CSP on `/docs` only; ReDoc disabled

- **Date:** 2026-10-28 · **Milestone:** M1 · **Status:** Accepted
- **Context:** FastAPI's Swagger UI page loads JS/CSS from `cdn.jsdelivr.net`, its favicon from `fastapi.tiangolo.com`, and uses an inline `<script>`. The strict CSP of FR-08 blocks all of this.
- **Decision:** `/docs` and `/docs/oauth2-redirect` get a relaxed CSP that allows `'unsafe-inline'` and `https://cdn.jsdelivr.net` for scripts and styles. Every other path, including `/openapi.json`, keeps the strict CSP. ReDoc (`/redoc`) is disabled because the spec does not ask for it and it would need its own CSP exception.
- **Consequences:** The docs page depends on a CDN at view time (not the app itself). Vendoring Swagger UI would remove this exception — possible future work.

## DR-004 — Uvicorn's access log is disabled; uvicorn logs go through the JSON handler

- **Date:** 2026-10-28 · **Milestone:** M1 · **Status:** Accepted
- **Context:** The start command in §10.1 is fixed and has no `--no-access-log` or `--log-config`. Uvicorn's default access log prints the full request line including the query string, which would leak allergen selections (health data, AC-07.3), and its other logs are plain text, not JSON (§10.1).
- **Decision:** `configure_logging()` (called by the app factory, after uvicorn has set up its loggers) disables `uvicorn.access`, routes `uvicorn` / `uvicorn.error` through the root JSON handler, and raises `httpx`/`httpcore` to WARNING (httpx logs full URLs at INFO). Our middleware writes the only access log, using the route template and never the query string.
- **Consequences:** All stdout lines are JSON (verified with the real start command). A test asserts `uvicorn.access` is disabled.

## DR-005 — Incoming `X-Request-ID` values are validated

- **Date:** 2026-10-28 · **Milestone:** M1 · **Status:** Accepted
- **Context:** AC-07.1 says an incoming `X-Request-ID` is returned unchanged. The value is also written to logs and response headers, so arbitrary input allows log forging and oversized headers.
- **Decision:** Accept the incoming value only if it matches `^[A-Za-z0-9._-]{1,128}$` (covers UUIDs and common trace IDs); otherwise generate a new UUID4.
- **Consequences:** Well-formed IDs are echoed as the spec requires; malformed ones are replaced (tested).

## DR-006 — Framework errors (unknown route, wrong method) use the FR-06 format

- **Date:** 2026-10-28 · **Milestone:** M1 · **Status:** Accepted
- **Context:** FR-06 says *all* errors use the uniform format, but the code table has no entry for an unknown route (404) or a wrong method (405), which FastAPI would otherwise answer with `{"detail": ...}`.
- **Decision:** Add three codes: `NOT_FOUND` (404 for unknown routes — distinct from the domain code `PRODUCT_NOT_FOUND`), `METHOD_NOT_ALLOWED` (405, keeps the `Allow` header) and `HTTP_ERROR` (any other framework HTTP error).
- **Consequences:** Every error body has the same shape; clients can tell "route does not exist" from "product does not exist".

## DR-007 — Unhandled exceptions are caught in the request middleware

- **Date:** 2026-10-28 · **Milestone:** M1 · **Status:** Accepted
- **Context:** In Starlette, a handler for `Exception` runs in the outermost `ServerErrorMiddleware`, i.e. *outside* user middleware. A 500 produced there would have no `X-Request-ID`, no security headers and no access-log line.
- **Decision:** The pure-ASGI `RequestContextMiddleware` catches unhandled exceptions, logs them with the stack trace (`exc_info` field), and sends the `500 INTERNAL_ERROR` body itself with a generic message.
- **Consequences:** 500 responses get the same headers and logging as every other response; no stack trace or exception message reaches the client (tested).

## DR-008 — Readiness flips to 503 on SIGTERM by chaining uvicorn's signal handler

- **Date:** 2026-10-28 · **Milestone:** M1 · **Status:** Accepted
- **Context:** AC-02.3 requires `503 shutting_down` after SIGTERM. Uvicorn handles SIGTERM itself and only runs the lifespan shutdown *after* in-flight requests have finished, which is too late for the readiness probe.
- **Decision:** During lifespan startup the app wraps the existing Python SIGTERM handler (uvicorn's): the wrapper sets `shutting_down = True`, then calls uvicorn's handler, which starts the normal graceful shutdown. The lifespan shutdown also sets the flag and restores the original handler. If no Python-level handler exists (e.g. under the test client), nothing is installed.
- **Consequences:** Readiness reports `shutting_down` from the moment SIGTERM arrives. Note: uvicorn also stops accepting new connections on SIGTERM, so Kubernetes usually removes the endpoint first; a `preStop` delay is a SPEC-03 concern. Verified in a Linux container in M5: `docker stop` logged "SIGTERM received, readiness now reports shutting_down", then a graceful shutdown in 0.23 s with exit code 0.

## DR-009 — Staging product images are not shown

- **Date:** 2026-10-28 · **Milestone:** M2 · **Status:** Accepted
- **Context:** The field-name check against the staging server (AC-12.2) showed that staging returns image URLs on `https://images.openfoodfacts.net/`, while §8.3 only accepts `https://images.openfoodfacts.org/` and the CSP of FR-08 only allows that host.
- **Decision:** Keep the spec rule unchanged: on staging, `image_url` is `null` and the page shows the product without a picture. Fixture image URLs were changed from `.net` to `.org` so they represent production.
- **Consequences:** Staging demos have no product images. Allowing `.net` would mean making the image host configurable in both the normaliser and the CSP — not worth it for v1.

## DR-010 — `data_quality` uses the raw `allergens_tags` list

- **Date:** 2026-10-28 · **Milestone:** M2 · **Status:** Accepted
- **Context:** §8.3 says a product is `complete` if `ingredients_text` or `allergens_tags` is non-empty. It is not specified whether this means the raw tags or only the tags we can map (e.g. `["en:kiwi"]` maps to nothing).
- **Decision:** Follow the wording literally: any non-empty raw `allergens_tags` list counts. If OFF lists an allergen at all, someone has reviewed the allergen information.
- **Consequences:** A product with only unknown tags and no ingredients is `complete`, so its verdict can be `not_listed` instead of `unknown`. Covered by a test.

## DR-011 — `barcode` comes from OFF's `code`, which can differ from the request

- **Date:** 2026-10-28 · **Milestone:** M2 · **Status:** Accepted
- **Context:** The staging check showed that OFF normalises codes: a request for `00012345600012` (GTIN-14) returned `code: "0012345600012"`.
- **Decision:** Keep the §8.3 rule (`code`, falling back to the requested barcode). The response shows the barcode as OFF knows it.
- **Consequences:** For GTIN-14s with a leading zero, the returned `barcode` can be one digit shorter than the request. The cache (M3) is keyed by the *requested* barcode, so this does not affect caching.

## DR-012 — Allergen query parsing lives in `allergens.py`; `selected` keeps request order

- **Date:** 2026-10-28 · **Milestone:** M2 · **Status:** Accepted
- **Context:** FR-05 defines how `?allergens=` is parsed (AC-05.3/05.4). That is pure logic, while the endpoint comes in M3. The example response shows `selected` in request order but `results` in §7.1 order.
- **Decision:** `parse_allergen_ids()` lives in `app/allergens.py` and is unit-tested in M2: lower-case, trimmed, empty parts skipped, duplicates removed keeping the first occurrence; all unknown IDs are reported together in `details.invalid`. `assessment.selected` keeps the request order; `results` follow §7.1.
- **Consequences:** The M3 endpoint only has to call the function. How an empty `?allergens=` is treated (no assessment vs. empty selection) is decided in M3 (DR-015).

## DR-013 — `TLRUCache` instead of `TTLCache` for the product cache

- **Date:** 2026-10-28 · **Milestone:** M3 · **Status:** Accepted
- **Context:** §3 names `cachetools.TTLCache`, but §8.2 needs two TTLs in one cache: 24 h for found products, 1 h for not-found results. `TTLCache` has a single TTL for all entries.
- **Decision:** Use `cachetools.TLRUCache` from the same library, whose `ttu` function gives each entry its own expiry time, with the injectable clock as its timer. The cache is keyed by the *requested* barcode and stores the normalised `Product` (or "not found").
- **Consequences:** One cache with one size limit (`CACHE_MAX_ENTRIES`) instead of two. The alternative, two `TTLCache`s, would have meant two size limits and two lookups.

## DR-014 — Stale-if-error store and what counts as an upstream failure

- **Date:** 2026-10-28 · **Milestone:** M3 · **Status:** Accepted
- **Context:** §8.2 asks for "a second store with expired found entries" used when an upstream call fails, but does not say exactly when entries enter it, or which upstream answers count as failures.
- **Decision:**
  - Every successfully fetched product is also written to an `LRUCache` (max `CACHE_MAX_ENTRIES`) of last-known-good products. It is read **only** after a fresh-cache miss followed by a failure, so in effect it serves expired entries.
  - Failure = timeout, network error, any HTTP status other than 200/404 (incl. 429, 5xx, 401/403), a body that is not valid JSON or has an unexpected shape, **or no rate-limit token**.
  - Not-found results are never served stale; failures are never cached.
- **Consequences:** If the local rate limit is exhausted, users still get a known product (marked `stale: true`) instead of a 503. A wrong `OFF_BASIC_AUTH` (401) shows up as `UPSTREAM_UNAVAILABLE` plus a log line with `upstream_status: 401`.

## DR-015 — An empty `?allergens=` gives no assessment

- **Date:** 2026-10-28 · **Milestone:** M3 · **Status:** Accepted
- **Context:** FR-05 says `assessment` is `null` "when no `allergens` parameter is given", but does not cover `?allergens=` or `?allergens= ,`. With an empty selection, §7.2 would return `not_listed` or `unknown` for zero allergens, which would be misleading.
- **Decision:** If the parsed selection is empty, `assessment` is `null`, exactly as if the parameter were missing.
- **Consequences:** The web page can always send the parameter. Tested.

## DR-016 — One log line per lookup, including cache hits

- **Date:** 2026-10-28 · **Milestone:** M3 · **Status:** Accepted
- **Context:** AC-07.4 asks for calls to Open Food Facts to be logged with `cache_hit`, which only makes sense if lookups served from the cache are logged too.
- **Decision:** `off_client` writes one INFO line per lookup with `upstream`, `barcode`, `cache_hit`, `upstream_status`, `upstream_duration_ms` (both `null` when no HTTP call was made) and an extra `outcome` field (`found`, `not_found`, `error`, `cached`, `stale`, `rate_limited`). The request ID is added automatically from the context variable.
- **Consequences:** Cache hit rate, upstream latency and rate-limit rejections can be read from the logs (e.g. in Cloud Logging) without metrics infrastructure.

## DR-017 — Known limitations: no request coalescing; production URLs in links

- **Date:** 2026-10-28 · **Milestone:** M3 · **Status:** Accepted
- **Context / Decision:**
  - Two simultaneous requests for the same uncached barcode both call Open Food Facts (no single-flight). Coalescing adds locking complexity for little gain at this traffic level; the rate limiter still caps total calls.
  - `source.product_url` and `details.add_product_url` always point to `world.openfoodfacts.org`, even when `OFF_BASE_URL` is the staging server. The spec defines them with the production host, and users should land on the real site.
- **Consequences:** Documented here so they are not mistaken for bugs.

## DR-018 — The TLS context is built once per process

- **Date:** 2026-10-28 · **Milestone:** M3 · **Status:** Accepted
- **Context:** Creating an `httpx.AsyncClient` loads the CA bundle, which takes about 0.3 s on the dev machine. The app creates one client per process, but the test suite creates one per test, so the suite went from about 4 s to 32 s.
- **Decision:** `build_http_client()` passes a TLS context built once with `httpx.create_ssl_context()` and cached with `functools.cache`.
- **Consequences:** Same certificate verification as before; the suite runs in about 5 s again.

## DR-019 — Use the `Html5Qrcode` core class, not `Html5QrcodeScanner`

- **Date:** 2026-10-28 · **Milestone:** M4 · **Status:** Accepted
- **Context:** html5-qrcode offers a ready-made UI (`Html5QrcodeScanner`) and a core class (`Html5Qrcode`). The ready-made UI builds its own buttons, file upload and texts, which we cannot style to the spec. The strict CSP (`script-src 'self'`, `style-src 'self'`, no `'unsafe-eval'`) must keep working.
- **Decision:** Use `Html5Qrcode` directly with our own "Scan barcode" and "Cancel scan" buttons, formats EAN-13, EAN-8 and UPC-A, and `facingMode: "environment"`. The vendored file was inspected before use: its only `new Function` sits in a fallback that runs only when `globalThis` is missing (never in current browsers), and its `innerHTML` writes are only `""` or `"<br>"`; styles are set through the DOM (`element.style`), which the CSP allows.
- **Consequences:** No CSP violation was seen in the browser test. Real camera scanning was confirmed with a desktop webcam on `localhost` in M5 (AC-C.5, by the owner); scanning on a phone over HTTPS (AC-14.3) is still to be checked after SPEC-03.

## DR-020 — A camera that fails to start gets a more accurate message

- **Date:** 2026-10-28 · **Milestone:** M4 · **Status:** Accepted
- **Context:** FR-14 uses one message — "Camera scanning needs HTTPS. You can type the barcode instead." — for both a non-secure context and a denied camera permission. On HTTPS with permission denied (or no camera), that text is wrong.
- **Decision:** The spec text is shown when `window.isSecureContext` is false (or the camera API is missing). If starting the camera fails in a secure context, the scan button is disabled and the page says "The camera could not be started. You can type the barcode instead."
- **Consequences:** The behaviour (disable scanning, keep manual entry) is unchanged; only the wording is more accurate.

## DR-021 — Small UI choices within FR-13

- **Date:** 2026-10-28 · **Milestone:** M4 · **Status:** Accepted
- **Context / Decision:**
  - Verdict texts use the allergen *labels* from `/api/v1/allergens` (e.g. "Contains: Tree nuts"), not the API IDs, and only list the allergens with the matching status.
  - When the user changes their allergen selection while a product is shown, the page checks the same barcode again so the verdict is never out of date. This is served from the server cache, so it does not use a rate-limit token.
  - The page validates "digits only" in the browser before calling the API; length and check digit are left to the server (single source of truth).
  - Light theme only; all text/background pairs were chosen for at least 4.5:1 contrast.
- **Consequences:** No new endpoints or server behaviour.

## DR-022 — `sh -c "exec uvicorn …"` as the container command

- **Date:** 2026-10-28 · **Milestone:** M5 · **Status:** Accepted
- **Context:** §10.1 requires `--port ${PORT}`, and NFR-C5 requires an exec-form command so that Uvicorn is PID 1 and receives SIGTERM. Docker's exec form (`CMD ["uvicorn", …]`) does not expand environment variables, so `${PORT}` would be passed literally.
- **Decision:** `CMD ["sh", "-c", "exec uvicorn … --port ${PORT} …"]`. The shell only expands `${PORT}` and then `exec` replaces itself with Uvicorn. `CMD` rather than `ENTRYPOINT`, so that `docker run bitecheck:local id -u` (AC-C.3) works.
- **Consequences:** Verified in the container: the log shows `Started server process [1]`, and `docker stop` produced "SIGTERM received…" followed by a graceful shutdown.

## DR-023 — No Docker `HEALTHCHECK`

- **Date:** 2026-10-28 · **Milestone:** M5 · **Status:** Accepted (mandated by NFR-C10)
- **Context:** Docker's `HEALTHCHECK` is ignored by Kubernetes, which uses its own liveness and readiness probes (`/health/live`, `/health/ready`, SPEC-03). The slim image also has no `curl`, so a `HEALTHCHECK` would need an extra tool or a Python one-liner.
- **Decision:** No `HEALTHCHECK` instruction; a static test asserts this.
- **Consequences:** `docker ps` shows no health status for local runs; Kubernetes probes are configured in SPEC-03.

## DR-024 — How the image size is measured; no pip in the runtime venv

- **Date:** 2026-10-28 · **Milestone:** M5 · **Status:** Accepted
- **Context:** NFR-C8 requires an image under 200 MB. Docker Desktop with the containerd image store showed **224 MB** for the first build. That figure counts both the unpacked layers and their compressed copies in the content store.
- **Decision:** NFR-C8 is measured as the **sum of the uncompressed layer sizes** (`docker history --human=false`), which is what the container uses on disk. The compressed size (`docker save | gzip`) is also recorded, as that is what the registry stores and nodes download. To make the image smaller and remove an unneeded tool, the venv is created `--without-pip` and filled by the base image's pip (`pip --python /opt/venv/bin/python install …`).
- **Consequences:** First build 169.9 MB → final **156.5 MB** uncompressed (about 53 MB compressed). Of that, the base image is about 134 MB and the venv about 21 MB.

## DR-025 — Project licence: MIT

- **Date:** 2026-10-28 · **Milestone:** M5, resolved in M6 · **Status:** Accepted
- **Context:** NFR-C4 requires `org.opencontainers.image.licenses`, but the repository had no licence and the spec does not name one. In M5 the label defaulted to `NOASSERTION` (SPDX for "not stated"). The repository is public.
- **Decision:** The owner chose the **MIT licence** for BiteCheck's own code. A `LICENSE` file was added, and the Dockerfile's `LICENSE` build arg now defaults to `MIT`. Third-party parts keep their licences: html5-qrcode is Apache-2.0 (licence file vendored next to it); Open Food Facts data is ODbL 1.0 and its images CC BY-SA 3.0 — data is fetched at runtime and not part of the repository, apart from the small test fixtures, which are attributed in their README.
- **Consequences:** Others may reuse the code with attribution. The image label reads `MIT`.

## DR-026 — Base image pinned by tag, not by digest (for now)

- **Date:** 2026-10-28 · **Milestone:** M5 · **Status:** Accepted
- **Context:** `python:3.12-slim` is a moving tag. At build time it was Python 3.12.16 on Debian 13.7 (trixie). Pinning by digest makes builds reproducible but needs a process to pick up security updates.
- **Decision:** Keep the tag the spec names. Digest pinning plus automated update merge requests (e.g. Renovate) and image scanning belong in the CI pipeline (SPEC-02).
- **Consequences:** Two builds on different days can have different base layers; the image's OCI `created` and `revision` labels identify each build.

## DR-027 — Per-pod cache; a shared cache is future work

- **Date:** 2026-10-28 · **Milestone:** M6 (recorded late; the design dates from M3) · **Status:** Accepted (required by §8.2)
- **Context:** §8.2 requires this note. Each BiteCheck pod keeps its own in-memory cache and its own rate-limit bucket. With N replicas, the same barcode can be fetched from Open Food Facts up to N times, and each pod starts with an empty cache after a restart or rolling update.
- **Decision:** Keep the cache per pod for v1. This keeps the server stateless and needs no extra infrastructure; the per-pod rate limit (6/min) is sized so that two replicas stay below Open Food Facts' 15 requests per minute per IP (§8.4).
- **Consequences:** Cache hit rate drops as replicas are added, and the rate-limit sizing must be revisited if more than two replicas share one outgoing IP. A shared cache (e.g. Redis / Google Cloud Memorystore) and a shared rate limiter are future work (Appendix B of the spec). This note was missed in M3 and added during the M6 documentation review.

## DR-028 — CI/CD tool: GitLab CI

- **Date:** 2026-10-28 · **Milestone:** M7 · **Status:** Accepted
- **Context:** SPEC-02 needs a CI/CD tool for the pipeline prototype and asks for a comparison of the options actually considered. The repository is already hosted on GitLab.com (`sulemanb/devops-cloud/bitecheck`, Free tier, public). Criteria: integration with version control, container support, hosted runners, security features, cost on free tiers, learning curve, fit for the course.
- **Options compared:**
  | Criterion | GitLab CI (GitLab.com) | Jenkins | GitHub Actions | Google Cloud Build |
  |---|---|---|---|---|
  | Version control integration | Built in: MR pipelines, merge checks, environments, test and coverage widgets on the MR | Plugins and webhooks to an external Git host | Built in, but the code would have to move to GitHub | Triggers from GitLab exist, but no MR widgets or merge checks in GitLab |
  | Container support | Docker executor, every job runs in a chosen image; Docker-in-Docker on hosted runners | Possible via Docker/Kubernetes agents that we would have to set up | Container jobs and service containers | Every step is a container; builds run in GCP |
  | Hosted runners | Yes (shared Linux runners) | No; we would run and patch the controller and agents ourselves | Yes | Yes (in GCP) |
  | Security features | OIDC `id_tokens` for keyless cloud login, protected branches/tags/variables | Depends on plugins; credentials store on our own server | OIDC tokens, environments with protection rules | Native GCP IAM, no extra federation needed |
  | Cost on free tiers | 400 compute minutes/month on Free | Software free; a VM to host it costs money and time | Free minutes for public repos | Free daily build minutes, then paid; billing account needed |
  | Learning curve | One YAML file in the repository | Highest (controller, plugins, Groovy pipelines) | One YAML file per workflow | YAML, but GCP-only concepts |
  | Fit for the course | Covers version control, CI and CD in one product, as the task asks | Classic reference for the comparison, but most effort goes into operating Jenkins | Strong alternative, needs a second platform | Ties the whole pipeline to one cloud |
- **Decision:** GitLab CI on GitLab.com with the hosted shared runners. The project already lives there, so the merge request, its checks and the pipeline are one system, and OIDC tokens allow keyless access to Google Cloud later (SPEC-02 §7).
- **Consequences:** The pipeline is bound to GitLab's YAML syntax and to the Free-tier limits (DR-029). Jenkins and GitHub Actions remain the main points of comparison in the report.

## DR-029 — GitLab Free tier constraints and compute-minute budget

- **Date:** 2026-10-28 · **Milestone:** M7 · **Status:** Accepted
- **Context:** The project is on the GitLab.com **Free** tier (confirmed by the owner). Free has no protected environments with approval rules and no DORA metrics dashboard. On 2026-10-28 the GitLab pricing page listed **400 compute minutes per month** for Free; the documentation lists a cost factor of **1** for the default small Linux runner, so one minute of job time uses one compute minute.
- **Decision:**
  - The production gate will be a `when: manual` job that only exists in pipelines of the protected `main` branch (M10); DORA-style metrics are calculated by hand in `docs/PIPELINE_EVIDENCE.md`.
  - Budget measures: all `verify` jobs are `interruptible`, jobs that install Python packages share a pip cache keyed on `requirements*.txt`, branch pushes with an open MR do not get a second pipeline, and branches without an MR only run the `verify` stage. Auto-cancel of redundant pipelines is GitLab's default.
  - Targets of SPEC-02 §3.2: MR pipeline ≤ 8 minutes, `main` pipeline up to the staging smoke test ≤ 12 minutes.
- **Consequences:** M7 used about 1,047 s (≈ 17.5 minutes) of job time for nine pipelines, i.e. about 2 minutes per pipeline. If the project gets a higher tier (e.g. GitLab for Education), a protected `production` environment with a required approval should be added as a new decision record.

## DR-030 — Pipeline triggers, gitleaks scan scope and merge settings

- **Date:** 2026-10-28 · **Milestone:** M7 · **Status:** Accepted
- **Context:** SPEC-02 §5.1 defines which events start a pipeline, §4.2 lists the project settings and asks to record the merge method. The first negative tests showed that gitleaks' default mode scans more than the commit under test.
- **Decision:**
  - `workflow:rules`: MR pipelines; no branch pipeline while the branch has an open MR (`$CI_OPEN_MERGE_REQUESTS`); `main` pipelines; other branches get a branch pipeline. Tag pipelines are **not** enabled yet, because the only tag job (`release:retag`) arrives in M9 and the `verify` jobs do not run on tags; a tag pipeline without jobs would only produce an error.
  - `security:secrets` clones the full history (`GIT_DEPTH: 0`) and runs `gitleaks git --log-opts="HEAD"`, i.e. it scans every commit reachable from the commit under test. Without `--log-opts`, gitleaks uses `git log --all`, and in the first run the clean throwaway branches failed because the runner had fetched the branch with the planted fake token (pipelines 3001179511 and 3001179519). A secret on one branch must not block unrelated branches; once merged it is reachable from `main` and is found there.
  - `lint:python` installs ruff with the version taken from `requirements-dev.txt`, so local and CI lint use the same pin.
  - Merge method: **merge commit with semi-linear history** (MRs must be up to date with `main`, and every merge is visible as a merge commit linked to its MR). Squash: *encourage*. Delete source branch: on by default. Merge checks: pipelines must succeed, all threads resolved. `main`: allowed to merge = Maintainers, allowed to push = no one. Tags `v*`: create = Maintainers. GitLab Container Registry: disabled. Applied by the owner on 2026-10-28.
- **Consequences:** Every change reaches `main` only through a green MR pipeline; this also applies to documentation changes. Releases tagged before M9 do not start a pipeline.

## DR-031 — CI tool versions

- **Date:** 2026-10-28 · **Milestone:** M7 (updated in later milestones) · **Status:** Accepted
- **Context:** SPEC-02 §0.6 requires exact versions for every CI image and tool, the latest stable at implementation time, listed in one record.
- **Decision:** Versions checked on 2026-10-28 (Docker Hub tags, PyPI):
  | Used by | Image / tool | Version |
  |---|---|---|
  | `lint:python`, `check:version`, `test:pytest`, `security:dependencies` | `python` | `3.12.16-slim` (the spec's `python:3.12-slim`, pinned to the patch release) |
  | `lint:python` | ruff | `0.17.3` (from `requirements-dev.txt`) |
  | `test:pytest` | pytest / pytest-cov | `9.2.0` / `7.1.0` (from `requirements-dev.txt`) |
  | `lint:dockerfile` | `hadolint/hadolint` | `v2.15.1-debian` (Debian variant, because the job needs a shell) |
  | `lint:shell` | `koalaman/shellcheck-alpine` | `v0.11.0` |
  | `security:dependencies` | pip-audit | `2.10.1` |
  | `security:secrets` | `zricethezav/gitleaks` | `v8.30.1` |
  | `image:verify` | `docker` (job image `-cli`, service `-dind`) | `29.9.2` (added 2026-11-07) |
  | `image:verify` | Trivy (release binary, SHA-256 checked) | `0.76.1` (added 2026-11-07) |
  | `image:verify` | Alpine packages bash / curl / jq | `~5.3` / `~8.23` / `~1.8` (added 2026-11-07) |
  | `lint:k8s` | `alpine` (+ package bash `~5.3`) | `3.24.3` (added 2026-11-07, K1) |
  | `lint:k8s`, later `deploy:*` | kustomize (release binary, SHA-256 checked) | `v5.8.3` (added 2026-11-07, K1) |
  | `lint:k8s` | kubeconform (release binary, SHA-256 checked) | `v0.8.0` (added 2026-11-07, K1) |
  | `lint:k8s` | yq, mikefarah (release binary, SHA-256 checked) | `v4.54.1` (added 2026-11-07, K1) |
  | `lint:k8s` | Kubernetes schema version | `1.36.4` (default of the GKE Regular channel, 2026-10-26) |
  | `lint:k8s` | Schemas: `yannh/kubernetes-json-schema` / `datreeio/CRDs-catalog` | commits `10236197` / `c86448cb` (2026-11-05) |
  | `lint:terraform`, local runs | Terraform CLI (`hashicorp/terraform` image, `required_version`) | `1.16.7` (added 2026-11-07, T1) |
  | `lint:terraform`, local runs | Provider `hashicorp/google` (exact pin, `.terraform.lock.hcl` committed) | `8.8.1` (added 2026-11-07, T1) |
  | `lint:terraform` | tflint (release binary, SHA-256 checked) / ruleset `tflint-ruleset-google` | `0.65.0` / `0.41.0` (added 2026-11-07, T1) |
  | `lint:terraform` | Trivy (`trivy config`), same binary as `image:verify` | `0.76.1` (added 2026-11-07, T1) |
  | `image:publish`, `release:retag` | `google/cloud-sdk` (`-alpine`, Alpine 3.23) | `590.0.1` (added 2026-11-07, M9) |
  | `image:publish` | Alpine packages docker-cli / jq | `~29.5` / `~1.8` (added 2026-11-07, M9) |
  | `deploy:*`, `rollback:*` | `google/cloud-sdk` (`-alpine`) + component `gke-gcloud-auth-plugin` of that release | `590.0.1` (added 2026-11-08, M10) |
  | `deploy:*`, `rollback:*` | kubectl (release binary from `dl.k8s.io`, SHA-256 checked) | `1.36.5` (added 2026-11-08, M10) |
  | `smoke:*` | `alpine` + packages bash / curl / jq | `3.24.3` / `~5.3` / `~8.23` / `~1.8` (added 2026-11-08, M10) |
- **Consequences:** Images are pinned by tag, not digest, like the application base image (DR-026). Updates are a deliberate change in an MR; this table is updated whenever a version changes or a job is added (M8–M10).
- **Update 2026-11-07 (M8):** Docker 29.9.3 and Trivy 0.76.2 were the newest releases, but each had been public for only one or two days. The previous releases (Docker 29.9.2 from 2026-10-22, Trivy 0.76.1 from 2026-10-21) were chosen, so that a release is adopted only after it has been public for about two weeks — a precaution against compromised or broken releases of build and security tools. The Trivy binary is verified against the SHA-256 from the release's checksums file. The Alpine packages cannot be pinned to exact versions, because Alpine removes superseded package builds from its repositories and the job would break on every security rebuild; they are pinned to major.minor (`~`) within the Alpine release of the pinned Docker image (3.24).

- **Update 2026-11-07 (K1, SPEC-03):** Same two-week rule: Alpine 3.24.4 and yq 4.54.2 were one and two days old, so 3.24.3 (2026-10-23) and 4.54.1 (2026-09-29) were chosen. kustomize 5.8.3 (2026-10-08) and kubeconform 0.8.0 (2026-06-04) were the newest releases. The GKE release channel is Regular (SPEC-03 §3); the cluster does not exist yet, so the schema version is the channel's default for new clusters from the GKE release notes. Re-check it against the real cluster version in K2. The schema repositories are pinned to commits, so a change upstream cannot change the result of the job.
- **Update 2026-11-07 (T1, SPEC-04):** Same two-week rule. Terraform 1.17.1 (10 days old) and 1.17.0 (a new minor line) were skipped for 1.16.7 (2026-10-22, latest patch of the mature 1.16 line); provider `google` 8.9.0 and 8.10.0 were younger than two weeks, so 8.8.1 (2026-10-23). tflint 0.65.0 (2026-10-22). The Google ruleset 0.41.0 (2026-10-25) was 13 days old and taken as close enough, because 0.40.0 predates the tflint release. The lock file contains hashes for `linux_amd64` (CI), `windows_amd64` and `darwin_arm64`.
- **Update 2026-11-07 (M9):** `google/cloud-sdk` 592.0.0 (2026-11-03) and 591.0.0 (2026-10-27) were younger than two weeks, so 590.0.1 (2026-10-23). Its Alpine 3.23 provides docker-cli 29.5.2; the CLI talks to the 29.9.2 Docker-in-Docker daemon without problems.
- **Update 2026-11-08 (M10):** kubectl 1.36.6 was 11 days old, so 1.36.5 (2026-09-23); the cluster runs GKE 1.36.4, and kubectl supports one minor version of difference only, so Alpine's `kubectl` package (1.34) was not used. The `lint:k8s` schema version 1.36.4 matches the real cluster (K2 re-check done). The GKE plugin comes from `gcloud components install` of the pinned gcloud release; installing gcloud's `kubectl` component as well took 70 s instead of 27 s per job.

## DR-032 — Image build method: Docker-in-Docker

- **Date:** 2026-11-07 · **Milestone:** M8 · **Status:** Accepted
- **Context:** The `build` stage must build the image, start it as a container for the smoke test and scan it, on GitLab.com's shared runners. SPEC-02 asks for a comparison with Kaniko and Buildah, including Kaniko's maintenance status.
- **Options compared:**
  | Criterion | Docker-in-Docker | Kaniko | Buildah |
  |---|---|---|---|
  | Privileged runner needed | Yes (available on GitLab.com shared runners) | No | Rootless possible, but needs user namespaces / `fuse-overlayfs` on the runner |
  | Can *run* the built image (container smoke test) | Yes, same daemon | No, it only builds | Only with Podman added |
  | Same tool as local development | Yes (`docker build` / `docker run`, Docker Desktop) | No | No |
  | Maintenance (checked 2026-11-07) | Active (Docker Engine 29.9) | Google's repository `GoogleContainerTools/kaniko` is **archived** (read-only since 2025-06-03); only third-party forks continue | Active (containers project) |
- **Decision:** Docker-in-Docker with TLS (`docker:29.9.2-cli` job image, `docker:29.9.2-dind` service). It is the only option that builds *and* runs the image in one job without extra tools, and it matches the local workflow.
- **Consequences:** The job needs a privileged runner, which is acceptable on ephemeral GitLab.com runners but would need review on self-hosted runners. The published port of the test container is reached at the service host `docker`, not `localhost` (handled in `ci/container_smoke_test.sh`). There is no layer cache between jobs; the build takes about 20 s, so `--cache-from` is not used.

## DR-033 — Vulnerability policy for the image scan

- **Date:** 2026-11-07 · **Milestone:** M8 · **Status:** Accepted
- **Context:** SPEC-02 §8.3 asks for a Trivy scan of the local image that fails on `HIGH`/`CRITICAL` vulnerabilities with a fix available, a full report as artifact, and an exception process.
- **Decision:**
  - The image is exported with `docker save` and scanned with `trivy image --input` (vulnerability scanner only; secrets are covered by gitleaks). Two scans of the same file: first a full JSON report with all severities (`reports/trivy-report.json`, kept 30 days, uploaded also when the job fails), then the gate with `--severity HIGH,CRITICAL --ignore-unfixed --ignorefile .trivyignore --exit-code 1`, printed as a table in the log. The second scan reuses the database (`--skip-db-update`).
  - Unfixed findings do not fail the build: the project cannot fix them except by changing the base image, and failing on them would block every release. They stay visible in the JSON report.
  - The vulnerability database is cached between jobs (`TRIVY_CACHE_DIR`, cache key per Trivy version).
  - `.trivyignore` starts empty. An entry is allowed only for a finding that does not affect BiteCheck, with a comment giving the CVE, the reason, a review date and a decision record.
  - If the base image has a fixable finding, the fix is to apply the update in the image (DR-034), not to ignore it.
- **Consequences:** The gate failed on its first real run because the base image lagged behind a Debian security update (DR-034) — the intended behaviour. The JSON report of the first green run (pipeline 3040122460) listed no fixable HIGH/CRITICAL finding and 47 HIGH findings without a fix in Debian packages; they are reviewed again whenever the base image changes.

## DR-034 — Debian security updates are installed in the runtime image

- **Date:** 2026-11-07 · **Milestone:** M8 · **Status:** Accepted
- **Context:** The first `image:verify` run (pipeline 3040119664) failed the Trivy gate on two fixable HIGH vulnerabilities in `zlib1g` (CVE-2026-76844, CVE-2026-85091): Debian had published the fix (`1:1.3.dfsg+really1.3.1-1+deb13u1`), but the newest `python:3.12-slim` image (rebuilt 2026-11-05) did not contain it yet. Official images are rebuilt on their own schedule, so such gaps will recur.
- **Options:** wait for a new base image (blocks all work for an unknown time); add the CVEs to `.trivyignore` (contradicts DR-033, a fix exists); pin the single package version (breaks as soon as Debian publishes the next revision); **upgrade all installed packages** in the runtime stage.
- **Decision:** The runtime stage runs `apt-get update && apt-get upgrade --yes --no-install-recommends && rm -rf /var/lib/apt/lists/*` once, before the user is created. The builder stage is unchanged (it is not part of the final image). No new packages are installed.
- **Consequences:** Every image build picks up the current Debian security updates; the run in pipeline 3040122460 upgraded one package (`zlib1g`) and the image grew by about 1.3 MB. Builds on different days can differ in their Debian package revisions — the same trade-off as the moving base-image tag (DR-026), and recorded by the image's `created` label. hadolint accepts the instruction.

## DR-035 — Container smoke test details

- **Date:** 2026-11-07 · **Milestone:** M8 · **Status:** Accepted
- **Context:** SPEC-02 §8.2 lists the checks for the running container but leaves the tooling open. The Docker CLI image is Alpine-based and has neither bash, curl nor jq.
- **Decision:**
  - `ci/container_smoke_test.sh` runs the container with `--read-only --tmpfs /tmp -p 8080:8080`, derives the host from `DOCKER_HOST` (`docker` in CI, `localhost` otherwise) and waits up to 20 s for `/health/ready`, stopping early if the container exits.
  - It runs *all* checks and reports each one as `PASS`/`FAIL`, then fails if any check failed, so a broken image shows every problem in one run; the container logs are printed on failure and the container is always removed.
  - The UID is checked with `docker exec … id -u` on the running container (the user the app actually runs as), not with a second container.
  - bash, curl and jq are installed from Alpine in the job (`before_script`), pinned to major.minor (DR-031).
  - The image size is the sum of the uncompressed layer sizes from `docker history` (DR-024); the limit is 200,000,000 bytes.
- **Consequences:** The script also works locally against Docker Desktop (set `SMOKE_HOST_PORT` if 8080 is taken). In CI the size is 139.8 MB, compared with 156.5 MB measured in M5 on Docker Desktop with the containerd image store; the difference comes from how the two storage back-ends report layer sizes and from a newer base image, not from a change in what the image contains.

## DR-036 — Kustomize instead of Helm for two environments

- **Date:** 2026-11-07 · **Milestone:** K1 · **Status:** Accepted
- **Context:** BiteCheck runs in two environments (staging, production) that differ only in namespace, a few configuration values, Spot Pods, one Secret and the ingress host (SPEC-03 §6.2). The manifests need one source with small per-environment differences.
- **Options compared:**
  | Criterion | Kustomize (base + overlays) | Helm chart |
  |---|---|---|
  | What is in Git | Plain, valid Kubernetes YAML; overlays are patches | Go templates plus `values-<env>.yaml` |
  | Extra tooling | Built into `kubectl` (`kubectl apply -k`); one standalone binary for `kustomize edit set image` | Helm CLI; releases stored as Secrets in the cluster |
  | Reviewing a change | The diff is the change to the manifests | The diff is in templates or values; rendering is needed to see the effect |
  | Packaging and reuse by others | Not designed for it | Its main strength (charts, repositories, versioned releases) |
  | Setting the image digest in CI | `kustomize edit set image bitecheck=<repo>@sha256:…` | `--set image.digest=…` |
- **Decision:** Kustomize, one base (`k8s/base/`) and two overlays (`k8s/overlays/staging`, `k8s/overlays/production`). The image in the base is the placeholder `bitecheck`; the pipeline replaces it with the digest in a temporary copy of the overlay. Every difference between the overlays is listed in SPEC-03 §6.2; any further difference needs a decision record.
- **Consequences:** The manifests stay plain YAML and can be validated directly (DR-042). Reusing the setup in another project would mean copying it, not installing a chart. The `configMapGenerator` adds a content hash to the ConfigMap name, so a configuration change rolls the pods without a manual restart.

## DR-037 — GKE Ingress instead of Gateway API

- **Date:** 2026-11-07 · **Milestone:** K1 · **Status:** Accepted
- **Context:** Each environment needs an HTTPS endpoint with a fixed IP and a Google-managed certificate (SPEC-03 §8). GKE offers the Ingress API (GKE Ingress controller) and the newer Gateway API (GKE Gateway controller).
- **Options:** GKE Ingress with `ManagedCertificate`, `FrontendConfig` (HTTP→HTTPS redirect) and `BackendConfig` (health check); Gateway API with `Gateway`, `HTTPRoute`, `HealthCheckPolicy` and Certificate Manager.
- **Decision:** GKE Ingress, as specified, because one host per environment needs no traffic splitting or cross-namespace routing, and `ManagedCertificate` is a namespaced Kubernetes object without a separate Certificate Manager setup. The class is set with the annotation `kubernetes.io/ingress.class: "gce"`: the Kubernetes field `spec.ingressClassName` replaces it in general, but GKE's documentation still uses the annotation for its controller. The `FrontendConfig` redirects with `MOVED_PERMANENTLY_DEFAULT` (301).
- **Consequences:** Gateway API remains the option for canary releases (traffic splitting) and for a regional load balancer (SPEC-03 §8.4), both future work. API versions used: `networking.k8s.io/v1` Ingress, `networking.gke.io/v1` ManagedCertificate, `networking.gke.io/v1beta1` FrontendConfig, `cloud.google.com/v1` BackendConfig. Whether the cluster accepts them is checked in K3. *K3: GKE 1.36 accepted all of them unchanged; only `kubectl` warns that the class annotation is deprecated (DR-062).*

## DR-038 — Rolling update parameters and graceful shutdown

- **Date:** 2026-11-07 · **Milestone:** K1 · **Status:** Accepted
- **Context:** A release must not drop requests (SPEC-03 §1.2), and a failed release must be reported to the pipeline before its own timeout (`rollout status --timeout=180s`, SPEC-02 §10.3).
- **Decision:**
  - `RollingUpdate` with `maxSurge: 1`, `maxUnavailable: 0`: a new pod is added and must be ready before an old one is removed, so capacity never drops below two pods.
  - `minReadySeconds: 5`: a pod must stay ready for 5 s before it counts as available.
  - `progressDeadlineSeconds: 150`: the Deployment reports `ProgressDeadlineExceeded` 30 s before `deploy.sh` gives up, so the job log shows the Kubernetes reason.
  - `revisionHistoryLimit: 5`, enough for `rollout undo` and the report.
  - Shutdown order: Kubernetes removes the pod from the endpoints and runs the `preStop` hook `sleep 5` (time for the load balancer to deregister the pod from the NEG). Then Uvicorn gets `SIGTERM`, readiness switches to 503 (DR-008) and in-flight requests finish within 10 s (`--timeout-graceful-shutdown 10`). `terminationGracePeriodSeconds: 30` leaves margin above these 15 s. *K2: lowered to 25 s, the maximum Autopilot allows for Spot Pods (DR-062).* `sleep` exists in the image (coreutils of `python:3.12-slim`).
  - `topologySpreadConstraints` on `topology.kubernetes.io/zone` with `whenUnsatisfiable: ScheduleAnyway` (optional in SPEC-03 §5): the two replicas tend to land in different zones of the regional cluster, but scheduling is never blocked.
- **Consequences:** A release needs room for a third pod for a short time (Autopilot provisions it). On Spot Pods (staging, DR-041) a pre-emption gives at most 15 s, which is exactly preStop plus Uvicorn's shutdown time and is not guaranteed. This is acceptable for staging. Zero-downtime is proven with a `curl` loop in M10 (AC-K-09.2).

## DR-039 — Probe design

- **Date:** 2026-11-07 · **Milestone:** K1 · **Status:** Accepted
- **Context:** Kubernetes (readiness, liveness) and the Google load balancer (its own health check) both decide whether a pod gets traffic.
- **Decision:**
  - Readiness: `GET /health/ready` every 5 s, timeout 2 s, 3 failures. It never depends on Open Food Facts (DR-002), so an upstream outage does not take all pods out of service.
  - Liveness: `GET /health/live`, first check after 10 s, every 10 s, 3 failures. It only restarts a hung process.
  - No startup probe: the app is ready in under 5 s (SPEC-01 §10.4), well inside the liveness delay. *Revised in K2 (DR-062): on GKE at 250m CPU the start takes 10–40 s; a startup probe was added and the liveness delay removed.*
  - `BackendConfig` makes the load balancer check `/health/ready` on port 8080 every 5 s instead of its default `/`, and sets connection draining to 10 s. Kubernetes and the load balancer then agree on which pods are healthy.
  - Probes use the named port `http`. The `BackendConfig` needs the number (8080), because it is not a pod spec.
- **Consequences:** During shutdown, readiness 503 and the preStop pause (DR-038) remove a pod from both Kubernetes endpoints and the load balancer before it stops. Health requests are logged at DEBUG only (AC-07.5), so frequent probes do not flood the logs.

## DR-040 — Fixed replicas, no autoscaling

- **Date:** 2026-11-07 · **Milestone:** K1 · **Status:** Accepted
- **Context:** SPEC-03 §5.4 excludes HorizontalPodAutoscaler and VerticalPodAutoscaler.
- **Decision:** Two replicas in both environments, set in the base. No HPA or VPA.
- **Consequences:** The per-pod outbound limit of 6 requests per minute (SPEC-01 §8.4) was sized so that two pods stay below Open Food Facts' limit of 15 per minute and IP. More replicas could exceed it, and the load is tiny. Autoscaling needs a shared cache and a shared rate limiter first (future work). The `PodDisruptionBudget` (`minAvailable: 1`) keeps at least one pod running during node upgrades.

## DR-041 — Spot Pods for staging

- **Date:** 2026-11-07 · **Milestone:** K1 · **Status:** Accepted
- **Context:** Staging runs all the time but only serves tests and demos. Spot Pods on Autopilot cost much less than regular pods but can be pre-empted at any time.
- **Decision:** The staging overlay patches the Deployment with `nodeSelector: cloud.google.com/gke-spot: "true"`. No toleration in the manifest: GKE's documentation (checked 2026-11-07) says Autopilot adds the matching toleration to workloads that select Spot Pods. Production runs on regular pods.
- **Consequences:** A pre-emption is itself a small resilience demo: the Deployment recreates the pod and the PDB keeps the other one serving (pre-emption is not a voluntary disruption, so the PDB does not prevent it). Risk: a pre-emption during a demo makes a rollout slower, or briefly leaves one replica. Staging and production differ in scheduling, so a scheduling problem in production would not show up in staging first.

## DR-042 — Validation of the Kubernetes manifests in the pipeline

- **Date:** 2026-11-07 · **Milestone:** K1 · **Status:** Accepted
- **Context:** SPEC-03 §11 adds a `lint:k8s` job to the `verify` stage: render both overlays, validate them strictly, and fail if a Deployment loses its security settings or readiness probe. GKE's custom resources (`ManagedCertificate`, `BackendConfig`, `FrontendConfig`) have no schema in the standard Kubernetes set.
- **Decision:**
  - `ci/validate_k8s.sh` renders both overlays with the standalone `kustomize build` (the same binary the deploy job will use), lists the rendered objects and checks them with `kubeconform -strict -summary` against Kubernetes 1.36.4 (DR-031). It also validates `k8s/cluster/namespaces.yaml`.
  - **GKE CRDs are validated, not skipped:** a second schema location points to the community `datreeio/CRDs-catalog`, pinned to a commit. The standard schemas (`yannh/kubernetes-json-schema`) are pinned to a commit too, instead of kubeconform's default `master` branch.
  - A yq check fails on every Deployment container without `readOnlyRootFilesystem: true`, without `runAsNonRoot: true` (container or pod level) or without a readiness probe, and if no Deployment is rendered at all.
  - All problems are reported before the job fails. The job runs on `alpine:3.24.3` with SHA-256-verified release binaries and has no cloud credentials.
  - `image:verify` now also needs `lint:k8s`, so no `build` job starts when any `verify` job fails (AC-CI-03.2). SPEC-03 requires the same for `image:publish` and `deploy:*` (M9, M10).
- **Consequences:** The schemas are downloaded from GitHub at run time; if GitHub is unavailable the job fails instead of passing silently. Tested locally (Windows, same tool versions) with six negative cases: missing readiness probe, `readOnlyRootFilesystem: false`, missing `runAsNonRoot`, an unknown field in the Deployment (strict mode), an unknown field in the `BackendConfig` (CRD schema) and a broken `kustomization.yaml`. Each one failed the script.

## DR-043 — Smaller K1 choices

- **Date:** 2026-11-07 · **Milestone:** K1 · **Status:** Accepted
- **Context:** SPEC-03 leaves some details open.
- **Decision:**
  - **Labels:** all objects carry `app.kubernetes.io/name: bitecheck` and `app.kubernetes.io/part-of: bitecheck` (Kustomize `labels` without selectors). The Deployment and its pods also carry `app.kubernetes.io/component: web`. Selectors use `name` and `component` only, so adding a label later never changes the immutable Deployment selector.
  - **ServiceAccount:** `automountServiceAccountToken: false` on the ServiceAccount and on the pod spec.
  - **`OFF_CONTACT_EMAIL`:** the overlays contain the placeholder `contact@example.com` until the owner decides on the real contact address. That must happen before K2 (SPEC-03 Appendix A). Nothing is deployed in K1.
  - **Pod Security Admission:** `enforce-version: latest` as in SPEC-03 §13. kubeconform does not check label values, so whether to pin it to the cluster's minor version is decided in K2 against the real cluster.
  - **Image placeholder:** the base `images:` entry only names `bitecheck`. It renders unchanged until the pipeline sets `newName` and `digest` (AC-K-09.1).
  - **`.dockerignore`:** `k8s/` is excluded from the build context, like `ci/`.
- **Consequences:** The contact address and the PSA version pin are open points for K2.

## DR-044 — IaC tool: Terraform

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context:** All Google Cloud resources of the project must be reproducible from code (SPEC-04). The options considered:
  | Criterion | Terraform | OpenTofu | Pulumi | `gcloud` scripts |
  |---|---|---|---|---|
  | Style | Declarative (HCL), plan before apply | Same as Terraform (fork of 1.5) | Imperative code (Python/TS) producing a declarative graph | Imperative commands |
  | Drift detection and idempotency | Built in (`plan`) | Built in | Built in (`preview`) | Must be scripted by hand |
  | Licence | Business Source License 1.1 (source-available; free for this use) | MPL 2.0 (open source, Linux Foundation) | Apache 2.0 (engine); state service is SaaS by default | — |
  | Google provider and ecosystem | Official `hashicorp/google` provider, largest community | Uses the same providers | Generated from the Terraform provider | Always current |
  | Course fit and job market | Most common IaC tool in job adverts and teaching material | Compatible skills, smaller community | Less common | Not IaC |
- **Decision:** Terraform. Its declarative model shows the IaC concepts the report discusses (plan, state, drift) most directly, and it has the largest ecosystem. The BSL restricts only offering Terraform as a competing product, which does not apply here. Because OpenTofu reads the same code, switching later would be cheap.
- **Consequences:** The CLI version and the provider are pinned exactly (DR-031). No `gcloud` scripts for infrastructure were written before this decision, so nothing had to be superseded or imported.

## DR-045 — Two root modules: `foundation` and `platform`

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context:** The resources have two lifecycles: the registry and the CI identity are cheap and must survive the whole project; the GKE cluster costs money and must be destroyable and recreatable after the demo.
- **Options:** one root module (destroying the cluster means `-target` tricks and risks the registry with its images); workspaces (same code, different state — meant for copies of the same infrastructure, not for different parts of it); **two root modules with separate state**.
- **Decision:** Two flat root modules, `infra/terraform/foundation/` and `infra/terraform/platform/` (T2), each with its own state prefix in the same bucket. No custom or registry modules: about 20 resources in plain files are easier to read and to explain.
- **Consequences:** `terraform destroy` in `platform` can never touch the registry or Workload Identity Federation. Values flow from `foundation` to `platform` as variables (decided in T2).

## DR-046 — Remote state in GCS, bucket created by a script

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context:** Terraform state must survive the laptop, keep history and never be public. Terraform cannot create the bucket that holds its own state (chicken-and-egg).
- **Decision:** Backend `gcs`, bucket `<project_id>-tfstate` in `europe-west3`, prefixes `foundation` and `platform`. `infra/terraform/bootstrap_state.sh` creates the bucket once with uniform bucket-level access, public access prevention enforced, object versioning and a lifecycle rule that keeps the 10 newest non-current versions; if the bucket exists, it only prints its settings. The bucket name is passed with `-backend-config`, so no project ID is hard-coded.
- **Consequences:** The state bucket is the one resource outside Terraform (DR-054). The GCS backend locks the state during runs (`default.tflock`). Versioning keeps earlier states for recovery; after the first applies the bucket already held several versions.

## DR-047 — Cloud authentication: Workload Identity Federation, bound to the numeric GitLab project ID

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context:** The pipeline will push images and deploy to GKE (M9, M10). SPEC-02 asks to compare Workload Identity Federation (WIF) with a service-account JSON key in a CI variable.
- **Options:**
  | | JSON key in a CI variable | Workload Identity Federation |
  |---|---|---|
  | Credential lifetime | Valid until someone deletes it (often years) | Short-lived token per job (about one hour) |
  | Leak impact | Anyone with the key has the SA's rights, from anywhere | A GitLab ID token is only accepted for this project's protected refs and expires within minutes |
  | Rotation | Manual | Not needed |
  | Setup effort | Low | Pool, provider, condition, IAM binding (done once in Terraform) |
- **Decision:** WIF with pool `gitlab-pool` and OIDC provider `gitlab-com` (issuer and audience `https://gitlab.com`). The attribute condition accepts only `assertion.project_id == "88222865" && assertion.ref_protected == "true"`, built from the variable `gitlab_project_id`. The **numeric** project ID is used because it never changes when the project or the `devops-cloud` subgroup is renamed or moved, and a freed path cannot be registered by someone else to obtain tokens; the path is still mapped (`attribute.project_path`) so it appears in Cloud Audit Logs. Each CI service account grants `roles/iam.workloadIdentityUser` to `principalSet://…/gitlab-pool/attribute.project_id/88222865`.
- **Consequences:** No keys exist (both CI service accounts: 0 user-managed keys, AC-T-08.6). Merge-request pipelines from feature branches cannot get Google credentials, because their refs are not protected (verified in M9, AC-CI-07.3). A deleted pool or provider is kept for 30 days and blocks its ID; recreating it within that time needs `undelete` or a new ID.

## DR-048 — Image registry: Google Artifact Registry with immutable tags and cleanup policies

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context:** SPEC-02 asks to compare Artifact Registry with the GitLab Container Registry.
- **Options:**
  | | GitLab Container Registry | Google Artifact Registry |
  |---|---|---|
  | Pull from GKE | Needs an image pull secret in every namespace | Node service account with `artifactregistry.reader`, no secret |
  | Data location | GitLab.com (US/global) | `europe-west3`, same region as the cluster (GDPR, DR-029 context) |
  | Access control | GitLab project roles and job tokens | Google IAM per repository; push only via WIF |
  | Immutable tags | Depends on GitLab tier and version | `immutable_tags` repository setting |
  | Cost | Included in the GitLab tier | Storage about 0.10 USD/GB/month; images here are about 50 MB |
- **Decision:** Artifact Registry repository `bitecheck` (Docker, `europe-west3`) with `immutable_tags = true`. Cleanup policies: keep the 15 most recent versions; delete untagged versions older than 7 days. The first plan and apply ran with `cleanup_policy_dry_run = true`; after reviewing them it was set to `false` (one in-place change, 2026-11-07), while the repository was still empty. The GitLab Container Registry is disabled for the project (DR-030).
- **Consequences:** A tag can never be moved to another image, so `deploy` by digest and the SemVer retag are trustworthy. Deployed images are never cleaned up: with one image per merge to `main` and at most two environments, 15 kept versions are far more than are running at any time; KEEP rules take precedence over DELETE rules.

## DR-049 — Provider settings: APIs stay enabled, quota on the project, deferred project lookup

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context / Decision:**
  - `google_project_service` with `disable_on_destroy = false`: disabling an API on destroy could break resources of the other module or manual work, and an enabled API costs nothing.
  - The provider sets `user_project_override = true` and `billing_project = var.project_id`, so API quota is charged to `bitecheck-iu` even though the owner's Application Default Credentials name another project as quota project. Without it the Billing Budgets API refuses user credentials, and the owner's ADC (shared with another project) did not have to be changed.
  - `data.google_project` has `depends_on` on the APIs. The first plan on the fresh project failed with `403 Cloud Resource Manager API has not been used in project bitecheck-iu`, because the data source was read at plan time, before this module had enabled the API. With the dependency, the read is deferred to apply time on a fresh project; afterwards it runs at plan time as usual.
- **Consequences:** `foundation` works against an empty project without manual API steps; the only prerequisite is the state bucket.

## DR-050 — IAM: additive `*_iam_member` resources only

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context:** Terraform offers three kinds of IAM resources. `*_iam_policy` replaces the whole policy and `*_iam_binding` owns all members of a role; on the project, either could remove the owner's own access or bindings that Google creates for service agents.
- **Decision:** Only `google_project_iam_member`, `google_artifact_registry_repository_iam_member` and `google_service_account_iam_member`. Roles are granted on the smallest scope that works: the registry roles on the `bitecheck` repository, `container.developer` on the project (GKE has no narrower IAM scope; namespace-level RBAC is future work, SPEC-02 Appendix B).
- **Consequences:** Terraform manages exactly the bindings it creates and never removes others. Bindings added by hand are not detected as drift (accepted).

## DR-051 — Budget in Terraform: 50 EUR, measured before credits

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context:** SPEC-04 §5.6 makes the budget optional in Terraform. The owner holds Billing Account Administrator on the billing account, which uses EUR, and the project runs on a free-trial account.
- **Decision:** The budget is created by Terraform (`billing_account_id` set): "BiteCheck monthly budget", scoped to project `bitecheck-iu`, **50 EUR** per month (owner's choice; `budget_amount_eur` in `terraform.tfvars`, module default 30), alerts at 50 / 90 / 100 % to the billing account's default recipients. `credit_types_treatment = "EXCLUDE_ALL_CREDITS"`: with the default (credits included), free-trial credits keep the net cost at zero and the alerts would never fire.
- **Consequences:** The alerts reflect real usage. A budget only alerts; it does not stop spending — the cluster is destroyed after the assessment (`terraform destroy` in `platform`, then shutting down the project).

## DR-052 — Terraform runs locally, not in the pipeline

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context:** Running `apply` from GitLab would need a third, highly privileged service account (it must manage IAM), a plan → approve → apply flow and protection against concurrent runs.
- **Decision:** `plan` and `apply` run on the owner's machine with the owner's Application Default Credentials and the remote state; every `apply` uses a saved plan that was shown and approved first. The pipeline only validates the code (`lint:terraform`, DR-053). In T1 the commands were executed by the coding assistant on the owner's machine at the owner's request, each `apply` after the owner's explicit go-ahead.
- **Consequences:** Infrastructure changes are rare and visible in merge requests and in the implementation log; the CI identities cannot change IAM. Plan-in-MR / apply-on-`main` with a dedicated Terraform service account via WIF is future work.

## DR-053 — `lint:terraform`: no credentials, Trivy policy, not a gate for image jobs

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context:** SPEC-04 §8 adds Terraform validation to the `verify` stage.
- **Decision:**
  - One job on `hashicorp/terraform:1.16.7` with tflint and Trivy as release binaries (SHA-256 checked). For every root module: `terraform fmt -check -recursive`, `terraform init -backend=false -lockfile=readonly` (no backend, no credentials, lock file enforced), `terraform validate`, `tflint` with the Google ruleset; then `trivy config` over `infra/terraform`.
  - Trivy fails on `HIGH`/`CRITICAL` misconfigurations. A finding accepted on purpose is suppressed **inline** next to the resource, with a comment naming the decision record — never globally. T1 needed no suppression (0 findings).
  - Provider plugins, tflint plugins and the Trivy checks are cached, keyed on the lock file and `.tflint.hcl`; the cache also avoids hitting GitHub's API limit for unauthenticated `tflint --init` downloads. Since T2 the key is the two lock files (`foundation` and `platform`; GitLab accepts at most two key files); a changed ruleset version in `.tflint.hcl` is simply downloaded again by `tflint --init`.
  - `image:verify` (and later `image:publish`) do **not** need `lint:terraform`: an infrastructure lint failure should not block an application build or release. All other `verify` jobs still gate the build (AC-CI-03.2).
  - A bucket without public access prevention alone is only rated MEDIUM by Trivy, so the negative test (AC-T-09.2) used a publicly readable bucket (`allUsers` reader, GCP-0001, HIGH).
- **Consequences:** Terraform mistakes are caught in the merge request without any cloud access (AC-CI-02.2 still holds).

## DR-054 — What stays outside Terraform

- **Date:** 2026-11-07 · **Milestone:** T1 · **Status:** Accepted
- **Context / Decision:**
  - **State bucket:** created by `bootstrap_state.sh` (DR-046).
  - **Kubernetes objects** (namespaces, Deployments, Ingress, Secrets): stay in `k8s/` and are applied with `kubectl`/kustomize (SPEC-03). Mixing the `kubernetes` provider into the cluster's own Terraform run creates ordering problems and would put Secret values into the Terraform state.
  - **Kubernetes Secrets** (e.g. the Open Food Facts staging credentials): created by hand (SPEC-03), so no secret ever enters Git or the state.
  - **Cloudflare DNS records:** set by hand from the `platform` outputs; only two records, and a Cloudflare API token would be one more secret to protect. The Cloudflare provider is future work.
  - **GitLab CI/CD variables:** pasted by hand from `terraform output` (six non-secret values, Protected).
  - The **budget** is in Terraform (DR-051).
- **Consequences:** Teardown after the assessment: `terraform destroy` in `platform`, then in `foundation`, remove the two DNS records, and shut down the project (which also removes the state bucket).

## DR-055 — Publishing details: keyless login in the job, digest in `build.env`

- **Date:** 2026-11-07 · **Milestone:** M9 · **Status:** Accepted
- **Context:** SPEC-02 §7.2 and §8.1 describe the login and push, and ask to record how Docker authenticates to Artifact Registry.
- **Decision:**
  - **Job image:** `image:publish` and `release:retag` use `google/cloud-sdk:590.0.1-alpine` (gcloud, bash, curl); `image:publish` adds the Alpine `docker-cli` package and runs the same Docker-in-Docker service and `ci/build_and_test_image.sh` as `image:verify`, so MR and `main` builds are checked identically.
  - **Login** (`ci/gcp_auth.sh`, sourced by the scripts): the GitLab `id_tokens` value (audience `https://gitlab.com`) is written to a file in a private temporary directory; `gcloud iam workload-identity-pools create-cred-config` builds the external-account configuration for the service account; `gcloud auth login --cred-file` stores it; `gcloud auth print-access-token` performs the actual token exchange and stops the login if Google refuses. `CLOUDSDK_CONFIG` and `DOCKER_CONFIG` point into that directory, which is deleted on exit. Tokens are never printed.
  - **Docker login:** `gcloud auth print-access-token | docker login --username oauth2accesstoken --password-stdin`, not `gcloud auth configure-docker`. One explicit, short-lived login per job; no credential helper has to be on `PATH` for the Docker CLI, and the stored login disappears with the temporary directory.
  - **Digest:** after the push, the digest is read from the registry (`gcloud artifacts docker images describe … image_summary.digest`), not parsed from the push output, and written as `IMAGE_DIGEST` and `IMAGE_REF=<repo>@sha256:…` to `build.env`, a `dotenv` report kept 90 days (deploy jobs and GitLab's "Re-deploy", SPEC-02 §10.5).
  - **Fail on its own:** every step of `gcp_login` returns non-zero by itself. The first probe from an unprotected branch (pipeline 3040318592) showed why: Google rejected the token, but the helper continued because the caller had no `set -e`, and the job ended green. Fixed before the merge (pipeline 3040320963 then failed as intended).
- **Consequences:** The publish log shows each step and no secret (AC-CI-07.4). The only `token=` text in job logs is the runner's own artifact-upload line, truncated by GitLab to 9 characters (`eyJraWQiO`, the encoded JWT header `{"kid":`).

## DR-056 — Build once, deploy by digest

- **Date:** 2026-11-07 · **Milestone:** M9 · **Status:** Accepted
- **Context:** SPEC-02 §1.2 requires that staging and production run the same image. Options: rebuild per environment (different images, untested combinations), deploy by tag (a tag can point elsewhere later), or **build once and reference the digest**.
- **Decision:**
  - Each commit on `main` is built exactly once by `image:publish` and pushed with its short commit SHA as tag; tags are immutable (DR-048). Deployments (M10) will use `IMAGE_REF` with the digest from `build.env`, never a tag.
  - A **retried** `image:publish` for the same commit finds the existing tag, writes `build.env` from that image's digest and does not build again. A rebuild would produce a different digest (new build time), and the immutable tag would reject it.
  - **Releases:** `release:retag` (tag pipelines for `v*`, protected) checks that the git tag equals `v$(cat VERSION)`, looks up `<repo>:<short SHA>` and adds the **git tag itself** (e.g. `v1.1.0`) as image tag to that digest with `gcloud artifacts docker tags add`. SPEC-02 §8.4 names the bare version (`1.1.0`); the owner chose the `v` prefix so that image tag and git tag are identical, as in the owner's other projects. No rebuild; if the version tag already points to the same digest the job succeeds, to another digest it fails.
  - Tag pipelines run only `release:retag`; the `verify` jobs are excluded there (SPEC-02 §5.2), because the commit was verified on `main` already.
  - **AC-CI-09.1 is shown with the next release.** `v1.0.0` points to a commit from before the pipeline existed (no image, no `VERSION` file), and moving a published release tag would be wrong. The owner decided not to tag the current image (application version 1.0.0, but built from a later commit with CI and Dockerfile changes) by hand. The first real retag is `v1.1.0` in demo D1 (M11).
- **Consequences:** The image that passed the checks is the image that runs. Immutability was proven once against the registry (`cannot delete tag 30d10a69. The repository has enabled tag immutability`, AC-CI-08.5).

## DR-057 — Shorter namespace, host and IP names for the environments

- **Date:** 2026-11-07 · **Milestone:** before T2 · **Status:** Accepted
- **Context:** SPEC-02 §10.2 and SPEC-03 name the namespaces `bitecheck-staging` / `bitecheck-production`, the staging host `bitecheck-staging.sulemanb.com` and the static IPs `bitecheck-staging-ip` / `bitecheck-production-ip`. The owner prefers the shorter forms. Nothing of this existed in the cloud or DNS yet (no cluster, no IPs, no records), so the change costs nothing.
- **Decision:**
  | Item | Spec name | Used name |
  |---|---|---|
  | Staging namespace | `bitecheck-staging` | `bitecheck-stage` |
  | Production namespace | `bitecheck-production` | `bitecheck-prod` |
  | Staging URL | `https://bitecheck-staging.sulemanb.com` | `https://bitecheck-stage.sulemanb.com` |
  | Production URL | `https://bitecheck.sulemanb.com` | unchanged |
  | Static IPs | `bitecheck-staging-ip` / `bitecheck-production-ip` | `bitecheck-stage-ip` / `bitecheck-prod-ip` |

  Unchanged on purpose: `APP_ENV` stays `staging` / `production` (the application only accepts these values, and `/version` reports them), as do the GitLab environment names, the namespace label `environment`, the overlay folders `k8s/overlays/staging|production` and the job names (`deploy:staging`, …).
- **Consequences:** The pipeline contract of SPEC-02 §10.2 is followed with these names; the deploy jobs (M10) use `bitecheck-stage` / `bitecheck-prod`, the `platform` module (T2) creates the two IPs under the new names, and the Cloudflare record for staging is `bitecheck-stage`. The K1 implementation log entry keeps the original names, because it records what was built at that time.

## DR-058 — Values from `foundation` reach `platform` as variables

- **Date:** 2026-11-08 · **Milestone:** T2 · **Status:** Accepted
- **Context:** `platform` needs two facts from `foundation`: the project and the name of the Artifact Registry repository the nodes may pull from.
- **Options:** `terraform_remote_state` (reads the other module's state; needs read access to the whole `foundation` state and couples the modules through output names); a `data` source that looks the repository up; **plain variables**.
- **Decision:** Plain variables with defaults (`project_id`, `region`, `cluster_name`, `artifact_registry_repository`, `deletion_protection`); only `project_id` has to be set in `terraform.tfvars`.
- **Consequences:** `platform` can be read, planned and destroyed on its own, and each input is visible in the file. If the repository name changed in `foundation`, the variable would have to be changed too (it never changes in this project).

## DR-059 — Dedicated node service account for GKE

- **Date:** 2026-11-08 · **Milestone:** T2 · **Status:** Accepted
- **Context:** By default, GKE nodes run as the Compute Engine default service account, which holds the project-wide Editor role. Any pod that reaches the node's metadata server could use those rights.
- **Decision:**
  - Service account `bitecheck-gke-nodes` with the project role `roles/container.defaultNodeServiceAccount` (Google's minimal predefined role for nodes: logs, metrics, resource metadata; checked with `gcloud iam roles describe` on 2026-11-08, stage GA) and `roles/artifactregistry.reader` on the `bitecheck` repository only. Additive `*_iam_member` resources (DR-050).
  - For Autopilot the account is set with `cluster_autoscaling.auto_provisioning_defaults.service_account` (provider `google` 8.8.1); Autopilot has no node pools to configure. The OAuth scope is `cloud-platform`, as Google recommends: IAM roles, not scopes, limit the rights.
  - The cluster `depends_on` both bindings, so the first nodes can already write logs and pull images.
- **Consequences:** A compromised pod gets at most the right to write logs and metrics and to read the BiteCheck images. The default Compute Engine service account keeps existing (Google creates it with the Compute API) but is not used by the cluster. Workloads run without Google credentials (`automountServiceAccountToken: false`, no Workload Identity binding needed).

## DR-060 — `deletion_protection = false` for the cluster

- **Date:** 2026-11-08 · **Milestone:** T2 · **Status:** Accepted
- **Context:** Since provider 5.0, `google_container_cluster` defaults to `deletion_protection = true`, so `terraform destroy` fails until the flag is changed and applied.
- **Decision:** Variable `deletion_protection`, default `false`, because the platform is destroyed after the assessment and destroyed and recreated once for AC-T-08.4.
- **Consequences / risk:** A careless `terraform destroy` in `platform` deletes the cluster without a further question. The risk is acceptable: `destroy` still shows the plan and asks for confirmation, the cluster holds no data (stateless app, images in Artifact Registry, manifests in Git), and recovery is one `apply` plus one deployment. Production-grade setups keep the protection `true` and disable it in a separate, reviewed change before a planned removal.

## DR-061 — Public control-plane endpoint; Trivy finding suppressed inline

- **Date:** 2026-11-08 · **Milestone:** T2 · **Status:** Accepted
- **Context:** SPEC-03 §7.3. The deploy jobs (M10) run on GitLab.com hosted runners, which have no fixed IP ranges, so authorised networks cannot list them. Trivy reports `GCP-0061 (HIGH): Cluster does not have master authorized networks enabled`.
- **Options:** public endpoint protected by IAM (chosen); authorised networks (would need all GitLab runner ranges, i.e. large parts of Google Cloud); the DNS-based control-plane endpoint (IAM-checked, no IP lists; newer, adds setup); private cluster with a self-hosted runner inside the VPC (extra VM, cost and maintenance).
- **Decision:** The default public endpoint. Every request still needs a valid Google identity with GKE rights (`roles/container.developer` for the deployer, DR-050) and passes Kubernetes RBAC. The finding is suppressed with `#trivy:ignore:GCP-0061` directly above the cluster resource in `platform/gke.tf`, with a comment naming this record (DR-053); nothing is suppressed globally. Trivy's LOW/MEDIUM notes for the cluster (private nodes, IP aliasing, GCE labels) are below the policy; Autopilot clusters are VPC-native anyway.
- **Consequences:** The API server is reachable from the internet but answers only to authenticated callers. DNS-based endpoint or private cluster with a self-hosted runner are future work.

## DR-062 — Findings of the first deployment: startup probe, grace period, contact address

- **Date:** 2026-11-08 · **Milestone:** K2 · **Status:** Accepted
- **Context:** The first deployment to `bitecheck-stage` (image `b29aa345`) showed differences between local runs and GKE Autopilot, and K1 left two points open (DR-043).
- **Decision:**
  - **Startup probe.** Both pods were restarted once by the liveness probe (`connection refused`): with 250m CPU the app took about 37 s from container start to "Uvicorn running" on a brand-new node and about 11 s on a warm one, longer than the 10 s liveness delay plus failures. The process itself was healthy (exit code 0 after `SIGTERM`). Added `startupProbe` on `/health/live` (every 2 s, up to 45 failures = 90 s); liveness and readiness start after it has passed, so `initialDelaySeconds` was removed from liveness. With the probe, the next rollout had 0 restarts. 90 s stays below `progressDeadlineSeconds: 150` (DR-038). More CPU would also shorten the start but doubles the pod cost; not needed.
  - **Grace period 25 s.** Autopilot caps `terminationGracePeriodSeconds` at 25 s for Spot Pods and silently lowered staging's 30 s (`Warning: … Defaulting down from configured 30 seconds to 25 seconds`). The base now says 25 s for both environments, so the manifests match what runs and the environments do not differ. 25 s is still above preStop (5 s) + graceful shutdown (10 s).
  - **Contact address.** `OFF_CONTACT_EMAIL=bitecheck@sulemanb.com`, a forwarding address on the project domain (Cloudflare Email Routing to the owner's mailbox), instead of a personal address in the public repository. It can be switched off after the project.
  - **Pod Security version.** `enforce-version: latest` stays: the cluster (GKE 1.36) accepted the namespaces without warnings and enforced `restricted:latest` (AC-K-13.1). Pinning to a minor version would need an update with every cluster upgrade.
  - **Ingress class annotation.** `kubectl` warns that `kubernetes.io/ingress.class` is deprecated in favour of `spec.ingressClassName`. GKE's external Ingress is still selected with the annotation `gce` (Google's documentation for GKE Ingress); kept.
- **Consequences:** Readiness or liveness failures after a start now mean a real problem, not a slow start. A cold start on a new Spot node takes up to about 40 s per pod; the rolling update (maxUnavailable 0) keeps the old pods serving meanwhile.

## DR-063 — DNS only at Cloudflare, TLS with a Google-managed certificate

- **Date:** 2026-11-08 · **Milestone:** K3 · **Status:** Accepted
- **Context:** `sulemanb.com` is hosted at Cloudflare, which can either only answer DNS (grey cloud) or also proxy the traffic through its network (orange cloud). SPEC-03 §8.3.
- **Options:**
  | | Cloudflare proxy + Origin certificate on the Ingress | DNS only + Google-managed certificate |
  |---|---|---|
  | TLS termination | Twice: at Cloudflare, again at Google | Once, at Google's load balancer |
  | Certificate handling | Origin certificate stored as a Kubernetes Secret, rotated by hand | Issued and renewed by Google (`ManagedCertificate`), nothing to store |
  | Who sees plaintext | Cloudflare and Google | Google only |
  | Works with `ManagedCertificate` | No: Google validates the domain against its own load balancer IP | Yes |
  | Extras | CDN, DDoS protection, WAF | Google's edge protection only |
- **Decision:** Two A records, **DNS only**: `bitecheck-stage` → `136.81.20.14`, `bitecheck` → `136.81.10.157` (owner, 2026-11-08). Requests carry allergen choices (`?allergens=…`), which are health-related; one fewer party decrypting them is the deciding reason. No CAA record exists for `sulemanb.com` (checked with DNS-over-HTTPS), so Google Trust Services may issue. Hostnames are single-level (`bitecheck-stage`, not `stage.bitecheck`), so Cloudflare's free universal certificate would still cover them if the proxy were switched on later. This supersedes the Cloudflare note in SPEC-01 §10.5.
- **Consequences:** Certificates renew automatically. The DNS records are created by hand (DR-054) and must be removed at teardown.

## DR-064 — Global external load balancer and data residency

- **Date:** 2026-11-08 · **Milestone:** K3 · **Status:** Accepted
- **Context:** The GKE Ingress (DR-037) creates a **global** external Application Load Balancer (one global forwarding rule per environment on the static IPs). SPEC-03 §8.4 asks to state this honestly.
- **Decision:** Accepted as is. TLS ends at the Google edge location nearest to the user (for users in Europe normally in Europe); from there the request travels on Google's network to the pods in `europe-west3` (Frankfurt). The application stores nothing, keeps product data only in an in-memory cache and logs no allergen choices or other health data (SPEC-01 AC-07.3).
- **Alternatives (future work):** a **regional** external Application Load Balancer through the Gateway API (`gke-l7-regional-external-managed`) with a regional Certificate Manager certificate, if TLS must provably terminate in the EU region.
- **Consequences:** Low latency for users far from Frankfurt; the decrypted request exists briefly at a Google edge location outside the region for such users. For this project's users (Germany) this is not a practical difference.

## DR-065 — One quality-gate stage `lint-test-security`, jobs in parallel

- **Date:** 2026-11-08 · **Milestone:** M10 · **Status:** Accepted (revised the same day)
- **Context:** SPEC-02 §5.2 puts all quality-gate jobs into one `verify` stage. The owner first asked for a stage per kind of check (`validate`, `lint`, `security`, `test`; pipelines 3042161705–3042193118). With eight stages the graph no longer fitted on one screen, so the owner asked to go back to one stage for all checks, with a name that says what it contains.
- **Decision:** Stages `lint-test-security`, `build`, `staging`, `production` (`release` in tag pipelines). `lint-test-security` holds `check:version`, the five `lint:*` jobs, `test:pytest` and both `security:*` jobs. Every gate job has `needs: []`, so all start at once. `image:verify` / `image:publish` still `need` every gate job except `lint:terraform` (DR-053), so no image is built after a failed check (AC-CI-03.2 unchanged). Rollback jobs sit in the stage of their environment (`rollback:staging` in `staging`), not both in `production` as in the spec's table. The job template keeps the spec's name `.verify`.
- **Consequences:** The whole path from checks to production fits on one screen (AC-CI-03.1 screenshot). The job names (`lint:*`, `test:*`, `security:*`) still show the kind of check inside the stage. Duration and compute minutes are the same in all three layouts.

## DR-066 — Deployment jobs

- **Date:** 2026-11-08 · **Milestone:** M10 · **Status:** Accepted
- **Context:** SPEC-02 §9–§10: automatic staging deployment, manual production deployment of the same digest, smoke tests through HTTPS, automatic and manual rollback.
- **Decision:**
  - **Job image** (§10.1): `google/cloud-sdk:590.0.1-alpine`, the image of `image:publish`, plus `gke-gcloud-auth-plugin` from that gcloud release, kubectl 1.36.5 and kustomize 5.8.3 as checksum-verified release binaries (DR-031). About 30 s of setup per job; a custom image would need its own build and registry, not worth it for four jobs.
  - **`ci/deploy.sh <env>`:** keyless login as `bitecheck-ci-deployer`, kubeconfig in a private temporary directory, `kustomize edit set image bitecheck=<IMAGE_REF>` in a temporary copy of the overlay (`IMAGE_REF` must contain a digest), `kubectl apply --dry-run=server`, `kubectl apply -k`, change-cause annotation `pipeline <id> commit <sha> by <user>` (Kubernetes copies it to the new ReplicaSet), `rollout status --timeout=180s`. On failure: `describe`, pods, last events and pod logs, then `rollout undo`, wait for it, exit 1. At the end: rollout history and the images of **both** namespaces (AC-CI-10.2).
  - **Environment mapping** in `ci/k8s_env.sh`: `staging` → `bitecheck-stage`, `production` → `bitecheck-prod` (DR-057). GitLab environment names stay `staging` / `production`.
  - **`ci/smoke_test.sh <url> <env> [sha]`:** retries `/version` for up to 2 minutes until `commit_sha` and `environment` match, then `/api/v1/allergens` (14 items) and `/` (HTML with `id="scan-button"`); curl always verifies the certificate. Without a SHA (after a rollback) any commit is accepted.
  - **Job graph:** `deploy:staging` needs `image:publish` (with its `build.env`); `smoke:staging` needs `deploy:staging`; `deploy:production` is `when: manual` with `allow_failure: false` (pipeline shows *blocked*) and needs `image:publish` and `smoke:staging`, so it cannot start before the staging smoke test passed; `smoke:production` follows it. `resource_group` per environment prevents parallel deployments; deploy, smoke and rollback jobs are not interruptible.
  - **Manual rollback** (`rollback:<env>`, path 2): `needs: []` and `allow_failure: true`, so it can be started even when the deployment failed and does not block the pipeline; environment `action: access`, so a rollback is not listed as a new deployment of this commit. It runs `rollout undo`, `rollout status` and the smoke test without a SHA. Path 3 is GitLab's **Re-deploy** of an older `deploy:*` job, which reuses its own `build.env` (kept 90 days).
  - **No automatic rollback after a failed smoke test:** a smoke failure can come from the load balancer, DNS or certificates, which an undo would not fix and might make worse; the pods were ready, otherwise the rollout would have failed. The manual rollback job stays available.
- **Consequences:** The deployer only needs `roles/container.developer` (DR-050); it cannot create namespaces, so they stay with the owner (`infra/cluster/bootstrap_namespaces.sh`). Its rights were not tested before the first `main` pipeline: the owner's account may not impersonate the service account, and granting that only for a test was not wanted.

## DR-067 — Vegan / vegetarian badge from `ingredients_analysis_tags`

- **Date:** 2026-11-09 · **Milestone:** M11 (demo D1) · **Status:** Accepted
- **Context:** SPEC-02 demo D1 asks for a "Vegan / Vegetarian" badge from Open Food Facts `ingredients_analysis_tags`, without further rules. Open Food Facts computes these tags from the ingredient list: `en:vegan` / `en:non-vegan` / `en:maybe-vegan` / `en:vegan-status-unknown` and the same for `vegetarian` (checked on 2026-11-09: Nutella → both `…-status-unknown`; a Twix ice cream → `en:non-vegan`, `en:vegetarian-status-unknown`).
- **Decision:**
  - New response field `diet: {vegan, vegetarian}`, each `yes`, `no`, `maybe` or `unknown`; `ingredients_analysis_tags` is added to the requested fields. The values are taken as they are; no own analysis of the ingredient text.
  - If contradictory tags appear, the most cautious wins: `no` before `maybe` before `yes`. Tags are compared case-insensitively; anything else (missing field, `…-status-unknown`, non-string values) is `unknown`.
  - The page shows small badges under the Nutri-Score: "🌱 Vegan" (vegetarian is then implied and not repeated), otherwise one badge each for vegan and vegetarian ("Vegetarian", "Not vegan", "Maybe vegetarian", …); unknown statuses are not shown, and if both are unknown a neutral "Vegan/vegetarian: unknown" badge appears. Colours reuse the verdict palette (green yes, yellow maybe, grey no/unknown), so contrast ratios stay as checked in SPEC-01. A tooltip names the source.
  - The badge is information only and does not change the allergen verdict (SPEC-01 §7: BiteCheck never calls a product "safe").
  - `VERSION` 1.1.0 (new, backwards-compatible field: minor release); the CHANGELOG section `[1.1.0]` also contains all pipeline and infrastructure work since 1.0.0.
- **Consequences:** Many products have both statuses `unknown` in Open Food Facts, so the neutral badge will be common. Clients that ignore unknown fields are unaffected by the new field.

## DR-068 — Release tag created by the pipeline after production

- **Date:** 2026-11-09 · **Milestone:** M11 · **Status:** Accepted
- **Context:** SPEC-02 §9.3 has the owner create the tag `v<VERSION>` by hand after a version is in production. In demo D1 the owner found this an error-prone extra step: the version has to be looked up and typed, and a forgotten tag leaves a release without a version-tagged image.
- **Options:** keep the manual tag; tag on every merge that changes `VERSION` (before production — a release that may never reach production); **tag after the production smoke test, only when `VERSION` changed**.
- **Decision:**
  - Job `release:publish` (stage `production`) needs `smoke:production` and runs only in `main` pipelines whose push changed `VERSION` (`rules: changes`). `ci/publish_release.sh` reads `VERSION`, extracts the `CHANGELOG.md` section `[<VERSION>]` and calls the Releases API, which creates tag `v<VERSION>` on the pipeline's commit and a GitLab Release "BiteCheck <VERSION>" with those notes.
  - Authentication with the job token (`JOB-TOKEN`): the job acts with the rights of the pipeline's user (a Maintainer), who may create protected `v*` tags. No project access token, no new secret.
  - If a release with that tag exists for the same commit, the job succeeds without changes (re-run); for a different commit it fails, because a published version is never moved.
  - The new tag starts a tag pipeline as before; `release:retag` checks it against `VERSION` and adds it to the existing image (DR-056).
  - Clicking `deploy:production` is the release decision; no separate step is left.
  - Tag pipelines are named "Release v<VERSION>" (`workflow:name`), so releases stand out in the pipeline list; other pipelines keep GitLab's default (commit title). `main` pipelines cannot show the version, because GitLab evaluates names before any file of the commit is read.
- **Consequences:** Every version that reaches production gets its tag, release notes and image tag automatically; versions that never pass the production smoke test get no tag. `v1.1.0` was created by hand, because 1.1.0 was already in production when the job was added (its `main` pipeline had no `release:publish`).

## DR-069 — Demo D3: a missing Secret key as the failure that only the cluster sees

- **Date:** 2026-11-09 · **Milestone:** M11 · **Status:** Accepted
- **Context:** SPEC-02 §11 asks for a release that passes every CI check but whose pods never become ready in the cluster, to show the Kubernetes-level safety net; the container smoke test (§8.2) already stops images that are never ready ("shift-left").
- **Options:** the staging overlay references a Secret key that does not exist; a readiness failure that depends on `APP_ENV=staging` (needs application code that exists only for the demo).
- **Decision:** The staging patch adds `env OFF_STAGING_TOKEN` from `secretKeyRef` `bitecheck-off-auth` / `OFF_STAGING_TOKEN`, a key that does not exist (MR !22). kubeconform cannot know the contents of a Secret, the image is unchanged, so all CI checks pass; in the cluster the pod stays in `CreateContainerConfigError`. Only the staging overlay is touched, so production could not be affected even by mistake. Reverted with GitLab's *Revert* button immediately afterwards (MR !23).
- **Consequences:** The demo shows the progress deadline, the automatic `rollout undo` in `deploy.sh`, the failed job and the skipped production stage, with the old pods serving throughout (AC-CI-10.3, AC-K-09.3).

## DR-070 — "Zero downtime" measured: one stalled request when the load balancer adds an endpoint

- **Date:** 2026-11-09 · **Milestone:** M11 · **Status:** Accepted (finding)
- **Context:** AC-K-09.2 asks for a `curl` loop (one request every 0.5 s against `/version`) during a rolling update without non-200 responses.
- **Measurements** (client: the owner's PC in Germany; timeout 3 s):
  | Run | Requests | Result |
  |---|---|---|
  | D1, staging rollout 1.1.0 | 651 | 651 × 200 |
  | D1, production rollout 1.1.0 | 332 | 331 × 200, 1 without answer (16:53:22) |
  | D3, staging failed release | 1,288 | 1,287 × 200, 1 without answer (17:21:40, curl exit code 28 = timeout) |
  | Baseline, production, no deployment (10 min) | 644 | 644 × 200, none slower than 1 s |
- **Analysis:** Both stalled requests coincide, within a few seconds of clock difference, with the moment a **new** pod was created and its endpoint attached to the load balancer's network endpoint group (events `Attach 1 network endpoint(s)`); in neither case had an old pod been stopped, and in D3 the old pods were never touched. Without a deployment no request failed. The cause is therefore most likely the reprogramming of the Google load balancer when an endpoint is added, not missing capacity (`maxUnavailable: 0`, readiness gate, preStop pause).
- **Decision:** The rolling update is accepted as zero-downtime in the sense of "no outage and no capacity gap" (staging: 651/651). The single stalled request per rollout is reported as a limitation of this setup, not hidden. Clients with a retry (browsers, HTTP libraries) would not notice it.
- **Future work:** more and longer measurements; GKE Gateway API with a regional load balancer (DR-064); a client-side retry for the page's API calls.

## DR-071 — Acceptance criteria left out at the end of the project

- **Date:** 2026-11-09 · **Milestone:** M11 · **Status:** Accepted
- **Context:** At the end of M11 the owner decided, for time and GitLab compute minutes (about 88 of 400 left), not to perform three manual checks.
- **Decision:**
  - **AC-CI-10.5 (GitLab *Re-deploy*)** — not demonstrated. Rollback paths 1 (automatic undo, D3) and the documentation of paths 2 and 3 remain; path 2 (`rollback:<env>` jobs) exists in every `main` pipeline but was not run either.
  - **AC-T-08.3 (Terraform drift)** — not demonstrated. `terraform plan` was idempotent in both modules (AC-T-08.2).
  - **AC-T-08.4 (destroy and recreate of `platform`)** — not performed before submission; it would have needed new static IPs, new DNS records and new certificates. The destroy path is exercised at teardown after the assessment. SPEC-03 AC-K-07.3, which it replaced, is therefore not covered either.
  - **Version visible everywhere** — the owner would like the version in the name of every pipeline and as the visible image tag in Artifact Registry. `main` pipelines cannot read `VERSION` before they start, and the console shows one tag per image in its list; the version is visible in tag pipelines ("Release v1.2.0"), in GitLab Releases and on the image's detail page. A version tag at publish time (e.g. `1.2.0-<sha>`) or a pipeline name from a CI variable kept in sync with `VERSION` are future work.
- **Consequences:** The evidence lists these criteria as "Not done" with this record as the reason; the report discusses them as limitations.

## DR-072 — Managed Kubernetes: GKE Autopilot

- **Date:** 2026-11-09 (recorded at the M11 review; decided before K1) · **Milestone:** K1 / T2 · **Status:** Accepted
- **Context:** SPEC-03 §3 sets the platform; the record of the comparison was missing. The report also needs the reasoning behind Kubernetes itself.
- **Orchestrator:**
  | | Kubernetes | Docker Swarm | Apache Mesos (+ Marathon) |
  |---|---|---|---|
  | Managed offer on Google Cloud | GKE (Standard, Autopilot) | None | None |
  | Rolling updates, probes, self-healing | Built in, fine-grained (`maxSurge`, readiness gates, progress deadline) | Basic rolling updates and health checks | Via frameworks |
  | Ecosystem, job market, course fit | Largest; the de-facto standard | Small, little development | Niche, little active development |
- **Kubernetes flavour:**
  | | GKE Autopilot | GKE Standard | Self-managed (k3s / kubeadm on a VM) |
  |---|---|---|---|
  | Who runs nodes, upgrades, node security | Google | Owner (node pools) | Owner (everything incl. control plane) |
  | Cost model | Per pod resource request; management fee of one cluster covered by GKE's free tier | Whole nodes 24/7 plus the same fee | Only the VM, but all operations work |
  | Security defaults | Hardened: no privileged pods, shielded nodes, Workload Identity ready | Configurable | Own responsibility |
  | Fit for a solo project with two small environments | Best: no idle nodes to pay or patch | Pays for unused node capacity | Most effort, least representative of practice |
- **Decision:** Kubernetes on **GKE Autopilot**, regional `europe-west3`, release channel Regular (DR-059 to DR-061 for its settings).
- **Consequences:** Autopilot limits were met in practice and handled: the 25 s grace period for Spot Pods and slower starts at 250m CPU (DR-062), resource requests are mandatory. The manifests are standard Kubernetes except the GKE objects `BackendConfig`, `FrontendConfig` and `ManagedCertificate`, so a move to another provider would mainly replace the ingress layer.

## DR-073 — Continuous deployment to staging, continuous delivery to production

- **Date:** 2026-11-09 (recorded at the M11 review; implemented in M10) · **Milestone:** M10 · **Status:** Accepted
- **Context:** SPEC-02 §9: every change that passes the gates goes to staging automatically; production needs a person.
- **Options:** fully automatic production (continuous deployment end to end); **automatic staging + manual production gate**; manual deployments everywhere.
- **Decision:** Continuous **deployment** to staging (every merge to `main`) and continuous **delivery** to production (`deploy:production` is a manual job that can only start after `smoke:staging` and deploys the same digest, DR-056, DR-066). Reasons: the automated checks after a deployment are a smoke test, not end-to-end or user-journey tests; there is no canary or metric-based automatic rollback; one maintainer decides when a release is visible (demos, assessment). GitLab Free has no protected environments with required approvals, so the manual job plus the protected `main` branch is the gate.
- **What fully automatic production would need:** broader automated tests against staging (end-to-end, contract tests with Open Food Facts), progressive delivery (canary through the Gateway API) with automatic rollback on error rate or latency, monitoring and alerting, and feature flags for unfinished work.
- **Consequences:** Lead time to production includes a human click (Table 3). Since DR-068 that click is also the release decision: the tag and GitLab Release follow automatically.

## DR-074 — Deployment mechanism: kubectl + Kustomize, pushed by the pipeline

- **Date:** 2026-11-09 (recorded at the M11 review; implemented in M10) · **Milestone:** M10 · **Status:** Accepted
- **Context:** SPEC-02 asks to compare the push model with Helm and with a GitOps pull model.
- **Options:**
  | | `kubectl apply -k` from CI (push) | Helm from CI (push) | GitOps pull (Argo CD / Flux) |
  |---|---|---|---|
  | Extra components | None | Helm chart and release state | A controller in the cluster (billed per pod on Autopilot) |
  | Cluster credentials in CI | Yes, short-lived via WIF (DR-047) | Yes | No; the cluster pulls from Git |
  | Drift correction | Only at the next deployment | Only at the next deployment | Continuous reconciliation |
  | Result visible in the pipeline | Directly (rollout status, smoke test, automatic undo) | Directly (`--atomic`) | Indirectly; needs status feedback to CI |
  | Effort for two overlays | Low (DR-036) | Chart templating not needed | Repository layout, image update automation |
- **Decision:** Push model: `ci/deploy.sh` sets the digest with `kustomize edit set image` in a temporary copy and runs `kubectl apply -k`, then `rollout status` with automatic undo (DR-066).
- **Consequences:** Simple and fully visible in GitLab; the price is that CI holds (short-lived) cluster access and that manual changes in the cluster are only overwritten by the next deployment. Argo CD is the documented future work (SPEC-02 Appendix B).

## DR-075 — Secrets handling: one Kubernetes Secret, created by the owner

- **Date:** 2026-11-09 (recorded at the M11 review; implemented in K2) · **Milestone:** K2 · **Status:** Accepted
- **Context:** The only runtime secret is `OFF_BASIC_AUTH` for the Open Food Facts staging server (publicly documented `off:off`). SPEC-03 §6.4 asks to handle it as a real secret anyway.
- **Options:** Kubernetes Secret created by hand; Google Secret Manager with the External Secrets Operator or GKE's Secret Manager add-on; encrypted secrets in Git (Sealed Secrets, SOPS); a GitLab CI variable passed by the deploy job.
- **Decision:** A Kubernetes Secret `bitecheck-off-auth` in `bitecheck-stage`, created by the owner with `infra/cluster/bootstrap_namespaces.sh`: hidden prompt, value through stdin, `create`/`replace` instead of `apply` (no copy in an annotation). The overlay only references it (`secretRef`). Nothing in Git, in Terraform state (DR-054) or in CI variables; the CI deployer never handles the value.
- **Consequences:** After a cluster is recreated, the script must be run again (part of the documented setup order). The value is not versioned or rotated automatically. Kubernetes stores Secrets base64-encoded; GKE encrypts etcd at rest by default, application-layer encryption with a customer key is not used. Secret Manager with the GKE add-on is the next step when real secrets appear.

## DR-076 — One cluster with two namespaces instead of two clusters

- **Date:** 2026-11-09 (recorded at the M11 review; decided in K1) · **Milestone:** K1 · **Status:** Accepted
- **Context:** Staging and production need separation; SPEC-03 uses one cluster with the namespaces `bitecheck-stage` and `bitecheck-prod` (DR-057).
- **Options:** one cluster, two namespaces; two clusters in one project; two clusters in two projects.
- **Decision:** One cluster, two namespaces. Separation inside the cluster: own namespace, ConfigMap, Secret (staging only), Ingress, static IP and certificate per environment; Pod Security Admission `restricted` in both; staging on Spot Pods.
- **Consequences:** Cost: GKE's free tier covers the management fee of one cluster per billing account; a second cluster would add the fee of about 0.10 USD per hour (roughly 70 EUR per month), more than the whole budget (DR-051). Limits of the isolation: one control plane and one upgrade schedule for both environments, one node service account, and the CI deployer's `roles/container.developer` applies to the whole cluster, so a pipeline could deploy to either namespace. Production-grade setups separate the environments into their own clusters, usually in their own projects, and restrict the deployer with namespace RBAC (future work).

## DR-077 — Documentation-only changes skip tests, build and deployment

- **Date:** 2026-11-09 · **Milestone:** after M11 · **Status:** Accepted
- **Context:** Every merge to `main` built a new image and deployed it to staging, also for a README change: about 11 compute minutes per documentation MR (MR pipeline + `main` pipeline), with about 60 of 400 minutes left in the month. The owner will mainly edit the README from now on. Pushing directly to `main` is not an option: the branch is protected (AC-CI-01.1).
- **Options:** keep the full pipeline; skip all pipelines for documentation (`workflow` rule) — then GitLab's "Pipelines must succeed" check has no pipeline to wait for; **run a minimal pipeline for documentation-only changes**.
- **Decision:** A list of code paths (`.code_paths` in `.gitlab-ci.yml`): `app/`, `tests/`, `ci/`, `k8s/`, Terraform and shell files in `infra/`, `Dockerfile`, `.dockerignore`, `.trivyignore`, `.gitlab-ci.yml`, both requirements files, `pyproject.toml`, `VERSION`. All quality-gate, image, deploy, smoke and rollback jobs run only if a push or merge request changes one of them (`rules: changes`). `check:version` (it reads `CHANGELOG.md`) and `security:secrets` (a token pasted into a README must still be found) always run. Everything not in the list is treated as documentation.
- **Consequences:** A documentation MR costs well under one compute minute and deploys nothing; staging and production keep running the last released image. A new top-level code file must be added to the list, or changes to it alone would skip the tests. GitLab compares with the target branch in merge requests and with the previous push on `main`; a pipeline started by hand ("Run pipeline") always counts as a code change.

## DR-078 — Page layout for phones: foldable, sorted allergen list, intro and project footer

- **Date:** 2026-11-15 · **Milestone:** post-M11 (releases 1.3.0–1.3.2) · **Status:** Accepted
- **Context:** Testing on a phone showed that the 14 allergen chips fill most of the screen, so the scanner and the result are below the fold after every visit. The chips followed the order of Regulation (EU) No 1169/2011, Annex II, which is hard to scan visually. The page did not say what it does or that it is a university project, and after 1.3.0 the footer repeated the disclaimer and the data source that the result card already shows.
- **Options:** fold the allergen section with a native `<details>` element; **a Hide / Show button with `aria-expanded`**; fold automatically after the first selection. For the order: Annex II order (legal reference); **alphabetical order**.
- **Decision:**
  - A Hide / Show button next to "My allergens" (`aria-expanded`, `aria-controls`). Folded, the card shows one line, e.g. "Selected: Eggs, Peanuts". The state is stored in `localStorage` (`bitecheck.allergensCollapsed`) like the selection, so it never reaches the server (privacy unchanged). A button instead of `<details>`, so the summary can be shown in the folded state and the button text is explicit; no automatic folding, so the user keeps control.
  - Chips and the "Your allergens" list on the result card sorted alphabetically in the browser (`localeCompare`); the API keeps the Annex II order.
  - Header: "BiteCheck [ Check before you bite ]" in one line, with one sentence below that explains the use. Footer: one line "University project by …, IU International University" and one line with version and API docs. The disclaimer and the Open Food Facts attribution appear once, on the result card, where they belong to the shown data.
- **Consequences:** On a phone, a returning user sees the scan button without scrolling. All interactive elements keep 44 px touch targets and visible focus; no inline styles or scripts (CSP unchanged). Owner check on staging and production on 2026-11-15, desktop and phone.

## DR-079 — Faster barcode scanning with the browser's barcode detector

- **Date:** 2026-11-15 · **Milestone:** post-M11 (release 1.3.0) · **Status:** Accepted
- **Context:** On the owner's phone the scanner needed several seconds to focus and recognise a barcode. html5-qrcode 2.3.8 decodes by default with a JavaScript port of ZXing on a 250 × 150 px box at 10 frames per second, with the camera's default resolution.
- **Options:** replace the library (e.g. a WebAssembly ZXing build: new vendored dependency, new review); **tune the vendored library**: use the browser's `BarcodeDetector` through html5-qrcode's `experimentalFeatures.useBarCodeDetectorIfSupported`, higher camera resolution, continuous autofocus, a larger scan box.
- **Decision:** Tune the library, no new dependency: native `BarcodeDetector` where the browser offers it (Chrome on Android; other browsers fall back to the JavaScript decoder automatically); back camera at 1280 × 720 (`ideal`); `focusMode: continuous` via `applyVideoConstraints`, ignored where unsupported; scan box 85 % of the camera width with a flat aspect for 1-D barcodes; 15 frames per second; formats limited to EAN-13, EAN-8 and UPC-A as before. A short vibration confirms a recognised code, a hint explains the distance, and a guard prevents the same code being handled twice.
- **Consequences:** The owner reported clearly faster scanning on the phone (qualitative; no timing measurement). Safari on iOS has no `BarcodeDetector`, so the gain there comes only from resolution, focus and scan box. `experimentalFeatures` is marked experimental by the library; a fallback exists by design. No change to the server or the API.

## DR-080 — Browser caching: revalidate the page and its files on every load

- **Date:** 2026-11-15 · **Milestone:** post-M11 (release 1.3.2) · **Status:** Accepted
- **Context:** After 1.2.0 the page stayed green on the owner's desktop, and after 1.3.1 the Hide button did nothing there: the browser used the new `index.html` but a cached old `app.js` and `styles.css`. The server sent `ETag` and `Last-Modified` but no `Cache-Control`, so browsers applied heuristic caching and did not ask the server again.
- **Options:**
  | | `Cache-Control: no-cache` | Versioned URLs (`app.js?v=1.3.2`) | Content-hashed file names + long `max-age` |
  |---|---|---|---|
  | Old files after a deployment | Never: every load revalidates | Never, if every reference is updated | Never |
  | Network cost | One conditional request per file; `304 Not Modified` without body when unchanged | Full caching | Full caching |
  | Effort | One header in the existing middleware | Change the HTML per release or template it | A build step for the front end (none exists, DR-003) |
- **Decision:** `Cache-Control: no-cache` for `/` and `/static/*`, set in `RequestContextMiddleware` next to the security headers. API responses are unchanged. Three new tests: header on the page and its files, `304` for an unchanged file with `If-None-Match`, no header on `/version`.
- **Consequences:** New versions appear on the next page load in every browser. The page has three small files, so the extra conditional requests do not matter; for a larger front end, hashed file names with long caching would be the better trade-off.

## DR-081 — Releases 1.3.0 and 1.3.1 stayed in staging; production went straight to 1.3.2

- **Date:** 2026-11-15 · **Milestone:** post-M11 · **Status:** Accepted (finding)
- **Context:** Three front-end MRs (!27, !28, !29) were merged within 30 minutes. Each `main` pipeline deployed its version to staging automatically (DR-073); the owner reviewed each one on staging and found the next improvement before promoting.
- **Decision:** Only the last pipeline (1.3.2, `30b7b6c`) was promoted to production. The pipelines of 1.3.0 and 1.3.1 remain "blocked" at the manual production job; they should not be started later: `deploy:production` would roll production back to an older image (`resource_group` serialises deployments but does not stop an older one), unless GitLab's *Prevent outdated deployment jobs* setting (*Settings → CI/CD → General pipelines*) rejects the job. Whether that setting is active in this project was not checked.
- **Consequences:** `release:publish` runs only after `smoke:production`, so GitLab Releases and tags exist only for versions that reached production: `v1.3.2`, not `v1.3.0` or `v1.3.1`. The CHANGELOG still lists all three, so the history of changes is complete; the v1.3.2 release notes contain only the 1.3.2 section. This is the intended behaviour of continuous delivery: staging gets every change, production gets the version the owner approves. Checking and documenting the *Prevent outdated deployment jobs* setting is a small follow-up.
