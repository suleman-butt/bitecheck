# Implementation log

One section per milestone (SPEC-01 §13). Factual record of what was done, how it was verified, and what went wrong.

---

## M1 — Skeleton (2026-10-28)

### What was done
- Created the repository layout of SPEC-01 §4 and initialised git (`main` branch).
- Pinned the latest stable dependencies at implementation time: FastAPI 0.162.0, Starlette 1.10.0, Uvicorn 0.54.0, httpx 0.28.1, Pydantic 2.14.1, pydantic-settings 2.16.2, cachetools 7.2.6; dev: pytest 9.2.0, pytest-asyncio 1.4.1, pytest-cov 7.1.0, respx 0.23.1, ruff 0.17.3.
- `app/config.py`: `Settings` with all variables and defaults of §10.2; `OFF_BASIC_AUTH` is a `SecretStr` so it never appears in `repr()`.
- `app/logging_config.py`: JSON formatter (ISO 8601 UTC timestamp, level, logger, message, request ID from a context variable, `extra=` fields, `exc_info`), stdout handler, uvicorn log routing (DR-004).
- `app/middleware.py`: pure-ASGI middleware for request ID (DR-005), security headers (FR-08, DR-003), access log with route template (FR-07) and last-resort 500 handling (DR-007).
- `app/errors.py`: error codes, `AppError` base class, uniform error body (FR-06), handlers for validation and framework HTTP errors (DR-006).
- Endpoints: `/health/live`, `/health/ready`, `/version`; readiness switches to 503 on SIGTERM (DR-008).
- Placeholder `app/static/index.html` so that FR-08 can already be tested on `/`.
- Tests (34) in `tests/api/` and `tests/unit/test_config.py`; `conftest.py` has an autouse respx guard that fails any un-mocked HTTP call (NFR-Q4).

### Verification
- `ruff check .` and `ruff format --check .`: no findings.
- `pytest --junitxml=reports/junit.xml --cov=app --cov-report=term --cov-report=xml:reports/coverage.xml --cov-fail-under=85`: **34 passed**, total coverage **99 %**.
- Smoke test with the exact start command of §10.1 (port 8089): `/health/ready` → 200, `/version?allergens=milk` → 200 with all security headers and an `X-Request-ID`; every stdout line was JSON, and `milk` did not appear in the log.

### Problems and workarounds
- **Spec gap:** §16 (documentation formats) is referenced but missing; formats chosen in DR-001.
- **Spec ordering:** M1 is "done when FR-08 passes", but AC-08.1 tests `/api/v1/allergens`, which only exists from M3. M1 tests the headers on `/`, `/version`, `/health/live` and a 404; `/api/v1/allergens` will be added to the same test in M3.
- **Environment:** this milestone was developed natively on Windows 11 (Python 3.12.10, Git Bash) instead of WSL2. Nothing in the code is platform-specific; the Linux behaviour (incl. SIGTERM) will be verified in the container in M5.
- **Uvicorn logging:** uvicorn's access log includes query strings, which would break AC-07.3; solved without changing the fixed start command (DR-004).
- **Deprecation warning:** Starlette 1.10 warns that using `httpx` with `starlette.testclient` is deprecated in favour of `httpx2`. It is only a warning; the spec mandates httpx and respx (which mocks httpx), so no change for now. To be revisited if a future Starlette release removes httpx support.

### Open points
- SIGTERM → readiness 503 in a real Linux container (M5) — verified in M5.

---

## M2 — Pure logic (2026-10-28)

### What was done
- `app/barcode.py`: `gs1_check_digit()` and `validate_barcode()`; raises `InvalidBarcodeError` (400 `INVALID_BARCODE`) with a message for each failure type (not digits / wrong length / wrong check digit).
- `app/allergens.py`: the 14 allergens of §7.1 as an ordered tuple, `map_off_tags()` (unknown tags ignored, §7.1 order, no duplicates) and `parse_allergen_ids()` for the `?allergens=` query (DR-012).
- `app/assessment.py`: `assess()` implementing the per-allergen status and the four verdict rules of §7.2.
- `app/normalise.py`: `normalise_product()` implementing every row of §8.3.
- `app/models.py`: `Product`, `AllergenResult`, `Assessment`. `app/errors.py`: `InvalidBarcodeError`, `InvalidAllergenError`.
- **AC-12.2 field-name check** against the staging server (`world.openfoodfacts.net`, `off:off`) for `3017624010701`, `4006381333931`, `00012345600012` and `0000000000000`. All nine requested field names match the spec; no change needed.
- Fixtures of §12.2 created; their origin and edits are documented in `tests/fixtures/off/README.md`.
- Unit tests: `test_barcode.py`, `test_allergens.py`, `test_assessment.py`, `test_normalise.py` (all AC-10.1, AC-11.1–11.6, AC-12.1 cases plus edge cases).

### Verification
- `ruff check .` / `ruff format --check .`: no findings (after one auto-fix, SIM300).
- Full test command (NFR-Q2): **118 passed**, total coverage **99 %**; `barcode.py`, `allergens.py`, `assessment.py`, `normalise.py` each at **100 %** (NFR-Q3).

### Problems and findings
- **Staging data is edited by testers.** Nutella (`3017624010701`) on staging had `brands: "Ferrero, test"`, `allergens_tags: ["en:nuts"]` and milk/soybeans only in traces. `found_contains.json` keeps the real structure but uses the tags required by §12.2; edits are listed in the fixture README.
- **Staging image host** is `images.openfoodfacts.net`, which the §8.3 rule rejects (DR-009).
- **OFF normalises barcodes** (`00012345600012` → `0012345600012`) (DR-011).
- **Not-found responses** come in two forms: HTTP 404 with `{"status": 0, "status_verbose": "product not found"}` for a valid unknown code, and HTTP 200 with `status: 0` (`"no code or invalid code"`) for `0000000000000`. Both are covered by §8.1 ("`status: 0` or HTTP 404"); to be tested in M3.
- `str.isdigit()` accepts non-ASCII digits (e.g. Arabic-Indic `٩`); the barcode check uses an ASCII-only regex instead (tested).

### Open points
- Empty `?allergens=` semantics (M3) — resolved in DR-015.

---

## M3 — Open Food Facts client and business endpoints (2026-10-28)

### What was done
- `app/off_client.py`: `build_http_client()` (base URL, timeout, User-Agent `BiteCheck/{APP_VERSION} ({OFF_CONTACT_EMAIL})`, optional Basic auth, no retries); `OpenFoodFactsClient.get_product()` with a per-entry-TTL cache (DR-013), stale-if-error store (DR-014), `TokenBucket` rate limiter (§8.4) and a log line per lookup (DR-016). All time-dependent parts use an injectable clock.
- `app/errors.py`: `ProductNotFoundError` (404 with `add_product_url`) and `UpstreamUnavailableError` (503 with `Retry-After: 30`).
- `app/config.py`: `OFF_BASIC_AUTH` must be `user:password`; `Settings.off_auth` splits it for httpx.
- `app/routers/allergens.py` (FR-04) and `app/routers/products.py` (FR-05). Barcode and allergen validation run before any upstream call. An empty `?allergens=` gives no assessment (DR-015).
- Lifespan: the shared `httpx.AsyncClient` is created at startup *before* readiness turns true, and closed at shutdown. `create_app()` takes an optional `clock` for tests.
- Tests: `tests/unit/test_off_client.py` (request format, auth, not-found variants, 11 failure types, cache TTLs and size limit, stale-if-error, rate limiter incl. AC-12.3, logging AC-07.4, the network guard itself), `tests/api/test_products_api.py` (AC-05.1–05.10), `tests/api/test_allergens_api.py` (AC-04.1). AC-08.1 now also covers `/api/v1/allergens`; AC-07.3 now also covers the product endpoint.

### Verification
- Ruff lint and format: no findings.
- Full test command (NFR-Q2): **175 passed** in about 5 s, total coverage **99.5 %**; `off_client.py` 100 %.
- **Manual smoke test against the staging server** (`OFF_BASE_URL=https://world.openfoodfacts.net`, `OFF_BASIC_AUTH=off:off`) with uvicorn:
  - `3017624010701?allergens=milk,nuts,gluten` → 200; staging lists nuts as allergen and milk/soybeans as traces, so the verdict was `contains` with `milk: may_contain` — correct for the staging data. `image_url: null` as expected on staging (DR-009). Upstream latency 820 ms (cold TLS connection).
  - Same barcode again → `cache: {hit: true, stale: false}`, no upstream call, 3 ms.
  - `00012345600012` → 404 `PRODUCT_NOT_FOUND` with the add-product link (upstream status 404).
  - `4006381333932` → 400 `INVALID_BARCODE`, no upstream call.
  - Every upstream log line carried the request ID; the string `milk` did not appear in the log.

### Problems and workarounds
- **Two TTLs:** `TTLCache` cannot hold entries with different TTLs; used `TLRUCache` (DR-013).
- **Slow tests:** each test's httpx client spent about 0.3 s loading the CA bundle (suite 4 s → 32 s); fixed by building the TLS context once per process (DR-018).
- **Smoke-test tooling:** the PowerShell one-liner used to stop uvicorn matched its own parent shell by command line and terminated it (exit code 255). The server had stopped correctly; only the script output after that point was lost and was re-read from the log file. Lesson for later milestones: stop the server by PID, not by command-line pattern.

### Open points
- None for M3. Concurrency limits are documented in DR-017.

---

## M4 — Web page (2026-10-28)

### What was done
- Vendored `html5-qrcode` 2.3.8: downloaded the npm tarball, checked it against the registry's `dist.integrity` (sha512) and `shasum` (sha1) — both matched — and copied `html5-qrcode.min.js` unchanged plus its Apache-2.0 licence to `app/static/vendor/` (`sha256 660b1243…b1d8e`). Inspected the file for CSP problems before use (DR-019).
- `app/static/index.html`: header, "My allergens" chips, "Check a product" (scan button, scanner area, manual entry form with label), message area, result card (verdict banner, image, name, brand, quantity, Nutri-Score, per-allergen list, ingredients in `<details>`, attribution, disclaimer), footer with version and `/docs` link. No inline scripts, inline styles or event-handler attributes.
- `app/static/app.js`: allergen chips from `/api/v1/allergens`, selection stored under `bitecheck.allergens` with `try/catch` and in-memory fallback; lookups with the spec's messages for 400/404/503; camera scanning with `Html5Qrcode`; insecure-context and camera-failure handling (DR-020); footer from `/version`. All dynamic text is set with `textContent` (no `innerHTML`).
- `app/static/styles.css`: mobile-first layout, 44 px minimum touch targets, visible focus outline, verdict colours with icon and text.
- `tests/api/test_static.py`: AC-14.1, AC-14.2, plus automated checks for no inline script/style/handlers, local-only scripts, labels for all inputs, the required page elements, the disclaimer and attribution, the spec's UI texts, and that "safe" / "allergen-free" never appear.

### Verification
- Ruff: no findings. Full test command: **188 passed**, total coverage **99.5 %**.
- **Browser test** (built-in browser of the Claude desktop app, app running locally against the *production* Open Food Facts API, a handful of requests):
  - Page loads with no console errors and no CSP violations; the footer shows `BiteCheck 0.4.0-dev (e1816ed)` from the injected env vars.
  - Selected *Milk* and *Tree nuts*, typed `3017624010701` → red banner "⛔ Contains: Tree nuts", product image from `images.openfoodfacts.org`, Nutri-Score E badge, milk "May contain", tree nuts "Contains", attribution and disclaimer. `localStorage["bitecheck.allergens"]` = `["milk","nuts"]`.
  - `4006381333932` → "This doesn't look like a valid barcode…"; `00012345600012` → "Product not found in Open Food Facts." with the add-product link.
  - **AC-14.4 (manual):** opened via the LAN IP `http://192.168.0.97:8089/` (not a secure context): scan button disabled, HTTPS message shown, manual lookup still worked. As the origin differs, storage was empty, which also showed the "Select your allergens above…" hint without a verdict.
  - Phone viewport 375 × 812: no horizontal scrolling, layout as intended.
  - Camera start in the browser pane (camera blocked) → scan button disabled with the DR-020 message; manual entry unaffected.
  - The server log of the session contained no `milk`.

### Problems and workarounds
- **Camera cannot be tested here:** the browser pane blocks camera access, so a successful scan (AC-14.3) still has to be checked on a phone over HTTPS — this becomes possible once SPEC-03 provides the HTTPS ingress, or earlier with an HTTPS tunnel. AC-C.5 (desktop camera on `localhost`) is checked in M5.
- **Test-driver hiccup:** a click by screen coordinates missed the input because selecting chips reflowed the layout; repeated using element references. No app problem.
- Stopped the test server by the PID listening on port 8089, as planned after the M3 incident.

### Open points
- AC-14.3 (phone scan over HTTPS) and the README screenshot of the result card — manual, for M6 / after SPEC-03.

---

## M5 — Container image (2026-10-28)

### What was done
- `Dockerfile`: `builder` stage creates `/opt/venv` (without pip, DR-024) and installs `requirements.txt`; the final `python:3.12-slim` stage copies only the venv and `app/`, precompiles bytecode (the root filesystem is read-only at runtime), creates user/group `bitecheck` with UID/GID 10001, sets the OCI labels and the `APP_VERSION`/`GIT_COMMIT_SHA`/`BUILD_TIME` env vars from build args, `EXPOSE 8080`, runs Uvicorn as PID 1 via `sh -c "exec …"` (DR-022). No `HEALTHCHECK` (DR-023).
- `.dockerignore`: everything from NFR-C7 plus caches, dev files and Markdown.
- `tests/unit/test_container_files.py`: static checks of NFR-C1–C7, C9 and C10, so regressions are caught without Docker (NFR-Q4).

### Verification (Docker Desktop 29.8.2, containerd image store)
- **AC-C.1** `docker build --build-arg APP_VERSION=1.0.0 --build-arg GIT_COMMIT_SHA=abc1234 --build-arg BUILD_TIME=… -t bitecheck:local .` succeeded (first build about 29 s).
- **AC-C.2** `docker run -p 8090:8080 bitecheck:local` (host port 8090 chosen to avoid clashing with other local servers; 8080 was later confirmed free and works the same): `/health/ready` → 200 `{"status":"ready"}`; `/version` → `1.0.0`, `abc1234`; `GET /` → 200 `text/html`.
- **AC-C.3** `docker run --rm bitecheck:local id -u` → `10001`.
- **AC-C.4** `docker run --read-only --tmpfs /tmp -p 8091:8080 bitecheck:local`: page, `/api/v1/allergens`, vendored JS and a live product lookup (production Open Food Facts) all returned 200.
- **Startup:** about 2.0 s from container start to "Application startup complete" (§10.4: under 5 s).
- **SIGTERM (open point from M1):** `docker stop` → log line "SIGTERM received, readiness now reports shutting_down", then uvicorn "Shutting down" → "Application shutdown complete"; 0.23 s, exit code 0. Uvicorn ran as PID 1.
- **NFR-C8:** 156.5 MB uncompressed (sum of layers), about 53 MB compressed (DR-024).
- Labels checked with `docker image inspect`. Base at build time: Python 3.12.16, Debian 13.7 (DR-026).
- Tests: **197 passed**, coverage 99.5 %; ruff clean.

### Problems and workarounds
- **Image size looked too big:** 224 MB reported by `docker image ls`, which with the containerd store includes compressed and unpacked copies. Measured properly and removed pip from the venv (DR-024).
- **Git Bash path conversion:** `--tmpfs /tmp` was rewritten to a Windows path (`C:/…`) and the container failed to start ("mount path must be absolute"); my wait loop then had no timeout and hung until stopped. Fix: `MSYS_NO_PATHCONV=1` and a bounded loop. With path conversion disabled, `curl -o /dev/null` (Windows curl) then failed with exit code 23 even though the HTTP status was 200, which briefly looked like "not ready". The container logs showed the app had been ready after 2 s. Lesson: run Docker commands in WSL2 or PowerShell, as the spec intends, or avoid Unix paths as arguments in Git Bash.
- **Readiness 503 during shutdown** cannot be observed from outside a single container, because Uvicorn closes its listening socket on SIGTERM. The flip is proven by the log line here and by the unit test in M1. In Kubernetes the probe matters together with a `preStop` delay (SPEC-03).

### Manual checks by the project owner (2026-10-28)
- **AC-C.5 — passed.** The owner ran `docker run --rm -p 8080:8080 bitecheck:local` (PowerShell/WSL2), opened `http://localhost:8080` in a desktop browser, selected allergens, scanned a real product barcode with the webcam and got the result card. In a dedicated follow-up test of the camera scanner the owner confirmed: the barcode was read reliably and the result appeared very quickly. No changes to the scanner settings (scan box 250 × 150 px, 10 fps) were needed. The owner also re-checked `/health/ready`, `/version`, the `--read-only --tmpfs /tmp` variant and the graceful stop with Ctrl+C, and reported all working.

### Open points
- **DR-025:** choose a licence for the repository / image label — resolved in M6 (MIT).

---

## M6 — README, documentation review and release 1.0.0 (2026-10-28)

### What was done
- `README.md` with all nine parts of §14: what BiteCheck does, architecture (Mermaid diagram, rendered by GitLab), running locally in WSL2, tests and lint, Docker build and run, configuration table, privacy, disclaimer, data attribution; plus an endpoint table, the status of the manual checks and links to the project documentation.
- Licence: the owner chose MIT. Added `LICENSE`, set the Dockerfile's `LICENSE` build arg to `MIT` and updated DR-025. Added the ODbL notice to the fixture README.
- `CHANGELOG.md`: the `[Unreleased]` entries were consolidated into release **`[1.0.0] - 2026-10-28`**, with known limitations; compare/tag links added. Tagged `v1.0.0` in git.
- Documentation review:
  - **Gap found:** the note required by §8.2 that the cache is per pod and a shared cache is future work was missing. Added as **DR-027**; it should have been written in M3.
  - Updated DR-008 (SIGTERM now verified in a container) and DR-019 (webcam scanning verified, phone scan pending), and marked resolved open points in this log.
  - **Mislabelled test:** `test_ac_04_3_…` used an AC ID that does not exist in the spec (taken from the example name in §0). It tests AC-10.1 and was renamed `test_ac_10_1_invalid_check_digit_message_matches_spec`.

### Verification (Definition of Done, §15)
| Item | Status |
|---|---|
| All automated AC-xx.y covered by named tests and passing | Done. Test names cover AC-01.1, 02.1–02.3, 03.1–03.2, 04.1, 05.1–05.10, 06.1–06.2, 07.1–07.5, 08.1, 09.1, 10.1, 11.1–11.6, 12.1, 12.3, 14.1, 14.2. AC-12.2 was a one-off check against staging (M2); AC-C.1–C.5 were checked with Docker (M5) and backed by static Dockerfile tests. |
| Coverage NFR-Q3 | Done. 99.5 % total; `barcode`, `allergens`, `assessment`, `normalise` (and `off_client`) at 100 %. |
| No test makes a real network call | Done. respx guard with `assert_all_mocked`, with a test proving it blocks un-mocked calls. |
| Ruff lint + format | Done. No findings. |
| Image builds, runs as UID 10001, works with `--read-only` | Done. Rebuilt as `bitecheck:1.0.0` in M6: 156.5 MB, label `licenses=MIT`, ready, `/version` correct, graceful SIGTERM. |
| `/version` and footer reflect build args | Done (M4 browser test, M5/M6 container runs). |
| Manual checks AC-14.3, AC-14.4, AC-C.5 noted in README | AC-14.4 and AC-C.5 passed. **AC-14.3 pending** (needs HTTPS, SPEC-03). |
| No features beyond the spec | Done. Additions are recorded as decisions (e.g. extra error codes DR-006, re-check on allergen change DR-021, `outcome` log field DR-016). |
| README and DECISIONS written | Done. 27 decision records. |
| One commit per milestone | Done: `feat(m1)` … `feat(m5)`, `docs(m6)`, plus small `chore`/`docs` commits for line endings and log corrections. |
- Secrets scan of the repository (`git grep` for password/secret/token/API-key assignments): none. The only credential-like string is `off:off`, the public login of the Open Food Facts staging server, published in the spec; it is used only in tests and docs.

### Problems and workarounds
- **Missing screenshot:** the README references `docs/screenshot-result.png`, but no screenshot has been added yet; the owner will add one (the browser used for testing cannot save screenshots to the repository).
- **Label check in PowerShell:** `docker image inspect --format '{{index .Config.Labels "org.…"}}'` failed because of PowerShell quoting; read the labels via `ConvertFrom-Json` instead.
- The M6 test image was built from the working tree before the M6 commit, so its `revision` label is the previous commit (`bb8eee0`). Release images should be built by the CI pipeline from the `v1.0.0` tag (SPEC-02).

### Open points (carried into SPEC-02 / SPEC-03)
- AC-14.3: scan on a phone over HTTPS, plus README screenshot.
- Base image digest pinning and image scanning in CI (DR-026).
- Shared cache / rate limiter if more than two replicas share an outgoing IP (DR-027).

---

## M7 — CI quality gate (SPEC-02, 2026-10-28)

### What was done
- `.gitlab-ci.yml` with `workflow:rules` (MR, `main` and branch pipelines, no duplicate branch pipeline while an MR is open; tag pipelines follow in M9, DR-030) and the `verify` stage: `lint:python` (ruff check + format check), `lint:dockerfile` (hadolint), `lint:shell` (shellcheck over `ci/` and `infra/`), `check:version`, `test:pytest` (exact NFR-Q2 command, JUnit + Cobertura reports kept 30 days, coverage regex), `security:dependencies` (pip-audit on `requirements.txt`), `security:secrets` (gitleaks over the full history of the commit under test). All jobs `interruptible`, each with its own `timeout`; pip cache keyed on `requirements*.txt`. Versions in DR-031.
- `VERSION` (`1.0.0`) and `ci/check_version.sh` (single-line file, SemVer 2.0.0 grammar, matching `## [<VERSION>]` heading in `CHANGELOG.md`). Tested locally with valid and invalid values (`1.0`, `v1.0.0`, `01.0.0`, CRLF, two lines, version without CHANGELOG section, pre-release and build metadata).
- `.cache/` added to `.gitignore` (pip cache inside the project directory on the runner).
- GitLab project settings of SPEC-02 §4.2 applied by the owner (DR-030). Numeric GitLab project ID: **88222865** (needed for Workload Identity Federation, SPEC-04 T1).
- Decision records DR-028 (CI/CD tool), DR-029 (Free tier, budget), DR-030 (triggers, gitleaks scope, merge settings), DR-031 (tool versions). New `docs/PIPELINE_EVIDENCE.md`.

### Verification
- **Pipeline(s):** MR !1 pipelines [3001174992](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3001174992) and [3001185087](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3001185087), `main` pipeline [3001195401](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3001195401) — all 7 jobs green, 197 tests, coverage 99.50 % shown on the pipeline and the MR. Negative tests: [3001185221](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3001185221) (coverage), [3001185241](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3001185241) (vulnerable dependency), [3001185274](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3001185274) (fake secret). Details per AC in `docs/PIPELINE_EVIDENCE.md`.
- **Durations:** MR pipeline 29–31 s, `main` pipeline 27 s wall-clock (targets: 8 min / 12 min — but only the `verify` stage exists so far).
- **Compute minutes used:** about 17.5 (sum of job durations of the nine M7 pipelines, 1,047 s, cost factor 1). Estimated from the API, not read from GitLab's usage page.
- AC-CI-01.1: `git push origin ci/m7-quality-gate:main` → `remote: GitLab: You are not allowed to push code to protected branches on this project.` / `[remote rejected] … (pre-receive hook declined)`.
- Locally before pushing: ruff clean, 197 tests passed (99.5 %), shellcheck 0.11.0 clean on `ci/check_version.sh`, YAML parsed.

### Problems and workarounds
- **gitleaks scanned other branches.** In the first round of negative tests, `security:secrets` failed on all three throwaway branches, not only on the one with the fake token (pipelines 3001179511, 3001179519, 3001179535). `gitleaks git` uses `git log --all` by default, and the clone contained the fake-secret branch, which had been pushed at the same time. Fixed with `--log-opts="HEAD"` (DR-030), then the throwaway branches were rebased onto the fix and pushed again: each failed only its own job.
- **Choosing a vulnerable dependency for AC-CI-05.2.** `httpx==0.22.0` (CVE-2021-41945) could not be used: pip-audit could not resolve it together with Starlette 1.10 (anyio conflict), which would have been a resolution error rather than a vulnerability finding. Used `starlette==0.47.1` instead (still satisfies FastAPI's `starlette>=0.46.0`); a local pip-audit run reported six advisories with fixes in 0.47.2–1.3.1.
- **Lowering coverage for AC-CI-04.2** by deleting tests needed more than one file: without the product API and client tests coverage was still 95 %. Deleting `tests/api/` and `tests/unit/test_off_client.py` gave 69.73 % with all remaining tests passing, so the job failed only on the threshold.
- **Job logs are not public.** The project's pipelines and job results can be read through the API without a token, but job logs return `401`. The owner could not find the "Public pipelines" setting (renamed *Project-based pipeline visibility* in current GitLab). Not needed for M7; AC-CI-07.4 (M9) requires reading job logs.
- **Local tools:** Docker Desktop was not running and hadolint/gitleaks are not installed on the dev machine, so hadolint and gitleaks ran for the first time in CI (both passed on the first attempt). shellcheck was run locally from the `shellcheck-py` wheel in a scratch venv.
- **Protected `main`:** documentation for this milestone went in through a second MR, because nobody can push to `main` any more.
- **Commit message style:** the two pipeline commits merged with MR !1 used a milestone scope (`ci(m7): …`). The owner asked for plain Conventional Commits without internal milestone IDs; history on the protected `main` is not rewritten, and all later commits use types such as `ci:`, `docs:`, `feat:`, `chore:` with a descriptive scope or none.

### Open points
- **AC-CI-01.2** (MR with a failed pipeline cannot be merged): shown in demo D2 (after M8).
- **AC-CI-03.2** (failed `verify` job → no `build` job): needs the `build` stage of M8.
- **AC-CI-03.1** / **AC-CI-04.1** screenshots (pipeline graph, MR test and coverage widget): by the owner.
- Coverage and pipeline badges in the README: M11 (SPEC-02 §12).

---

## M8 — Container image build, smoke test and scan in merge requests (SPEC-02, 2026-11-07)

### What was done
- New `build` stage with `image:verify`, only in merge-request pipelines: Docker-in-Docker with TLS (`docker:29.9.2-cli` + `docker:29.9.2-dind`, DR-032), `needs` on all seven `verify` jobs (without their artifacts), `timeout: 20m`, Trivy database cache, `reports/trivy-report.json` kept 30 days and uploaded also on failure.
- `ci/build_and_test_image.sh`: build with `APP_VERSION` from `VERSION`, `GIT_COMMIT_SHA=$CI_COMMIT_SHA`, `BUILD_TIME` (UTC) and `SOURCE_URL=$CI_PROJECT_URL` (fills the OCI labels), prints the labels, size check (sum of uncompressed layers ≤ 200,000,000 bytes), container smoke test, Trivy scan (full JSON report, then gate on fixable HIGH/CRITICAL, DR-033). `PUSH=true` is rejected until publishing is added.
- `ci/container_smoke_test.sh`: the seven checks of SPEC-02 §8.2, reported one by one, container logs on failure, container always removed (DR-035).
- `Dockerfile`: runtime stage installs Debian security updates (DR-034). `.trivyignore` (empty, with the rules as a comment). `.dockerignore`: CI files and caches excluded from the build context.
- Decision records DR-032 (Docker-in-Docker vs Kaniko vs Buildah), DR-033 (vulnerability policy), DR-034 (security updates in the image), DR-035 (smoke test details); DR-031 extended with Docker, Trivy and the Alpine packages.

### Verification
- **Pipeline(s):** MR !3 [3040122460](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040122460) — 8 jobs green; `image:verify` (job 17832449961): image 139,815,606 bytes, all 7 smoke checks `PASS` (ready after about 1 s), Trivy gate passed. Negative tests: [3040190597](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040190597) (root user), [3040126171](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040126171) (old base image), [3040125624](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040125624) (lint failure stops the build). Details in `docs/PIPELINE_EVIDENCE.md`.
- **Durations:** MR pipeline 112 s wall-clock with `image:verify` (75 s of it); target ≤ 8 min. No `main` pipeline change in this milestone (`image:verify` runs only in MRs).
- **Compute minutes used:** about 21 (1,264 s of job time in the eight M8 pipelines, read from the API).
- Locally: shellcheck 0.11.0 clean on all `ci/*.sh`, YAML parsed, 197 tests passed. Docker Desktop was not running, so the container steps ran for the first time in CI.

### Problems and workarounds
- **The Trivy gate failed on the first run** (pipeline 3040119664): two fixable HIGH vulnerabilities in `zlib1g` of the base image, which had not yet been rebuilt with Debian's fix. Build, size check and all smoke checks had passed. Fixed in the image (DR-034), not ignored.
- **Root user was caught earlier than planned.** The first AC-CI-08.2 attempt (pipeline 3040125529) never reached `image:verify`: hadolint failed with `DL3002 Last USER should not be root`, and the static test `test_nfr_c2_runs_as_uid_10001` had to be weakened on the throwaway branch as well. To prove the container check itself, the branch also silenced hadolint inline; then the smoke test failed with `FAIL process runs as UID 0, expected 10001`. Finding for the report: three independent layers (unit test, linter, running container) catch this mistake.
- **Old base image:** the throwaway branch used `python:3.12.0-slim` (Debian 12.2) *without* the new security-update step, because that step would have patched most findings. Trivy reported 94 fixable HIGH/CRITICAL in Debian packages (81 HIGH, 13 CRITICAL) plus 3 in Python packages. A first push of this branch still contained the update step by mistake; its pipeline (3040125580) was cancelled automatically when the corrected commit was pushed.
- **Negative tests need MRs:** `image:verify` runs only in MR pipelines, so the throwaway branches were pushed as draft MRs (!4, !5, !6). The branches were deleted afterwards; the MRs have to be closed by the owner (the CLI token is read-only).
- **API rate limit:** polling the GitLab API without a token hit the per-IP limit for unauthenticated traffic (HTTP 429) for over an hour. The owner created a read-only (`read_api`) token for `glab`; job logs are also readable through `…/-/jobs/<id>/raw` without a token.
- **Shared working folder:** a second session (Kubernetes manifests) worked in the same checkout at the same time. One of my git commands ran on its branch after a failed branch switch and swept its uncommitted changes into a wrongly labelled commit. Nothing was lost or pushed; the commit was undone, its changes restored as uncommitted, and this milestone continued in a separate git worktree. Lesson: parallel sessions need separate worktrees, and command chains must stop when a branch switch fails.
- **Image size differs from M5:** 139.8 MB in CI vs. 156.5 MB on Docker Desktop (DR-035).

### Open points
- **AC-CI-01.2** (an MR with a failed pipeline cannot be merged): demo D2.
- Pipeline graph screenshot for MRs (`pipeline-graph-mr.png`): by the owner, now possible with both stages.
- Close MRs !4, !5, !6 (owner).

---

## K1 — Kubernetes manifests (SPEC-03, 2026-11-07)

### What was done
- `k8s/base/`: Deployment `bitecheck` (SPEC-03 K-01: 2 replicas, `RollingUpdate` 1/0, `minReadySeconds` 5, `progressDeadlineSeconds` 150, `revisionHistoryLimit` 5, requests = limits 250m / 256Mi, readiness and liveness probes, `preStop` `sleep 5`, grace period 30 s, in-memory `emptyDir` at `/tmp`, pod and container security context, zone spread), ServiceAccount without token, Service with NEG and BackendConfig annotations (K-02), BackendConfig (K-03), PodDisruptionBudget `minAvailable: 1` (K-04). The image is the placeholder `bitecheck`.
- `k8s/overlays/staging` and `k8s/overlays/production`: namespace, common labels, `configMapGenerator` `bitecheck-config` with the values of SPEC-03 §6.1, Ingress, ManagedCertificate, FrontendConfig. Staging adds Spot Pods and `envFrom` the Secret `bitecheck-off-auth` (patch). No other differences.
- `k8s/cluster/namespaces.yaml`: `bitecheck-staging` and `bitecheck-production` with Pod Security Admission `restricted` (enforce, warn, audit).
- `ci/validate_k8s.sh` and the `lint:k8s` job in the `verify` stage (alpine 3.24.3, kustomize 5.8.3, kubeconform 0.8.0, yq 4.54.1, all SHA-256-checked). `image:verify` now also needs `lint:k8s`. `k8s/` added to `.dockerignore`.
- Decision records DR-036 to DR-043; DR-031 extended with the new tool versions.
- Branch `feat/k8s-manifests`, stacked on the M8 branch `ci/container-image-verify` (both change `.gitlab-ci.yml`; K1 is merged after M8).

### Verification
- Locally on Windows with the same tool versions (kubectl's built-in kustomize was 5.8.1, so the standalone 5.8.3 binary was used):
  - `ci/validate_k8s.sh`: namespaces 2/2 valid; staging and production each 9 objects rendered (ServiceAccount, ConfigMap, Service, Deployment, PodDisruptionBudget, BackendConfig, ManagedCertificate, FrontendConfig, Ingress), kubeconform `Valid: 9, Invalid: 0, Errors: 0, Skipped: 0`, security and probe checks passed.
  - **AC-K-09.1:** in a temporary copy of each overlay, `kustomize edit set image bitecheck=europe-west3-docker.pkg.dev/example-project/bitecheck/bitecheck@sha256:0123…cdef`, then `kustomize build`; `diff` against the render before shows exactly one changed line, `image: bitecheck` → the digest reference, in both overlays.
  - **Negative cases (preparation for AC-K-11.2):** missing readiness probe, `readOnlyRootFilesystem: false`, missing `runAsNonRoot`, unknown Deployment field, unknown BackendConfig field and a broken `kustomization.yaml` each made the script exit 1 with a specific message.
  - shellcheck 0.11.0: no findings in `ci/*.sh`. `.gitlab-ci.yml` parses; `image:verify` needs all eight `verify` jobs.
- **Pipeline(s):** branch pipeline [3040198570](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040198570) (`8c21d6f`): all 8 `verify` jobs green, `lint:k8s` 21 s; the download and checksum steps worked on the first run. Negative test [3040203049](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040203049) (throwaway branch without the readiness probe): only `lint:k8s` failed, with `no readinessProbe` for both overlays (AC-K-11.2). The throwaway branch was not merged and was deleted from GitLab and locally on 2026-11-07.
- **Merge:** MR !7 (pipeline [3040224490](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040224490), 9 jobs incl. `image:verify`, 97 s), merged on 2026-11-07; `main` pipeline [3040227544](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040227544) green, `lint:k8s` passed (AC-K-11.1).
- **Durations:** branch pipelines 37–47 s (`verify` only), MR pipeline 97 s, `main` pipeline 32 s wall-clock.
- **Compute minutes used:** about 14.8 (888 s, sum of job durations of the five K1 pipelines 3040198570, 3040203049, 3040222788, 3040224490 and 3040227544; from the API, not GitLab's usage page).

### Problems and workarounds
- **Docker Desktop was not running**, so the `lint:k8s` job image could not be tried locally. The script ran natively in Git Bash with the Windows builds of the same tool versions; the job's download and checksum steps run for the first time in GitLab.
- **yq operator precedence:** the first version of the policy check reported an empty container name and false failures. `a | b, c` in yq groups as `(a | b), c`, not as in jq. Fixed with explicit parentheses; the negative cases then reported the right container.
- **kubeconform's default schema location** is the `master` branch of `yannh/kubernetes-json-schema`, which is not reproducible. Both schema sources are pinned to commits (DR-042).
- **Kubernetes version without a cluster:** the schemas use 1.36.4, the default of the GKE Regular channel for new clusters (release notes, 2026-10-26). To be checked against the real cluster in K2.
- **Labels:** the first render showed the common labels only on base objects; the overlay objects (Ingress, certificate, ConfigMap) had none. Added the same `labels` block to both overlays.

### Open points
- **`OFF_CONTACT_EMAIL`:** placeholder `contact@example.com` until the owner decides on the real address (before K2).
- **PSA `enforce-version`:** keep `latest` or pin to the cluster's minor version: decide in K2.
- SPEC-03 decision records that need the cluster or DNS (managed Kubernetes choice, TLS and DNS, global load balancer, secrets handling, public control plane, platform cost, single cluster with two namespaces): K2 and K3.

---

## T1 — Terraform state and `foundation` module (SPEC-04, 2026-11-07)

### What was done
- `infra/terraform/bootstrap_state.sh`: creates `gs://<project>-tfstate` in `europe-west3` with uniform access, public access prevention, versioning and a lifecycle rule (10 non-current versions); idempotent (DR-046).
- Root module `infra/terraform/foundation/` (Terraform 1.16.7, provider `google` 8.8.1, lock file with hashes for Linux, Windows and macOS): 8 APIs, Artifact Registry `bitecheck` with immutable tags and cleanup policies (DR-048), Workload Identity Federation pool `gitlab-pool` / provider `gitlab-com` with the attribute condition on project ID `88222865` and protected refs (DR-047), service accounts `bitecheck-ci-publisher` and `bitecheck-ci-deployer` with five additive IAM bindings (DR-050), budget of 50 EUR measured before credits (DR-051), outputs for the six GitLab CI/CD variables. `terraform.tfvars.example`, `infra/terraform/README.md` (workflow, variables, teardown).
- `lint:terraform` job in the `verify` stage (DR-053); `.gitignore` (Terraform state, plans, `.terraform/`, `terraform.tfvars`) and `.dockerignore` (`infra/`).
- Google Cloud project `bitecheck-iu` (number 115342052711) created by the owner inside the organisation `sahmad-ent-org`, linked to the billing account (EUR, free trial).
- Decision records DR-044 to DR-054; DR-031 extended with Terraform, provider, tflint and ruleset.
- This milestone was developed in a separate git worktree (`D:\devops-cloud\bitecheck-t1`), so it could not collide with the parallel SPEC-03 session (lesson from M8).

### Verification
- **Local, before pushing:** `terraform fmt`, `init -backend=false`, `validate`, tflint 0.65.0 with the Google ruleset and `trivy config` (0 misconfigurations), all with the pinned, checksum-verified binaries; shellcheck clean on `bootstrap_state.sh`.
- **Bootstrap (AC-T-01.1/01.2):** bucket created with `EUROPE-WEST3`, versioning, public access prevention `enforced`; the second run changed nothing.
- **Plan:** `Plan: 19 to add, 0 to change, 0 to destroy.` (8 APIs, repository, pool, provider, 2 service accounts, 5 IAM bindings, budget). The owner approved it before the apply.
- **Apply:** `Apply complete! Resources: 19 added, 0 changed, 0 destroyed.` in 112 s; enabling the 8 APIs took 74 s, everything else 2–30 s per resource.
- **Cleanup policies activated:** plan `0 to add, 1 to change, 0 to destroy` (`cleanup_policy_dry_run: true -> false`), approved and applied (`1 changed`). The repository was empty.
- **Idempotency (AC-T-08.2, foundation):** `terraform plan -detailed-exitcode` → exit 0, `No changes.` after both applies.
- **No keys (AC-T-08.6):** 0 user-managed keys on both CI service accounts.
- **State versions (AC-T-08.5):** three generations of `foundation/default.tfstate` in the bucket.
- **Pipeline(s):** MR !8 [3040240061](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040240061), 3040282470, 3040287677, 3040295129 — all green, `lint:terraform` about 28 s. Negative tests (AC-T-09.2): [3040242794](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040242794) (public bucket, Trivy `GCP-0001 (HIGH)`), [3040242799](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040242799) (`terraform fmt -check` exit 3).
- **Durations:** MR pipeline 100–109 s wall-clock (target 8 min).
- **Compute minutes used:** about 24 (1,467 s of job time in the six T1 pipelines, read from the API).

### Problems and workarounds
- **First plan failed on the fresh project:** `Error 403: Cloud Resource Manager API has not been used in project bitecheck-iu before or it is disabled`. The `google_project` data source was read at plan time, before the module enables that API. Fixed by making the data source depend on the APIs (DR-049); the plan then succeeded without manual API steps.
- **Budget would never alert on a trial account:** Google budgets include credits by default, so free-trial credits keep the net cost at zero. Changed to `EXCLUDE_ALL_CREDITS` before the apply (DR-051).
- **ADC quota project:** the owner's Application Default Credentials named another project (`climatelens-iu`) as quota project. Instead of changing that global setting, the provider bills quota to `bitecheck-iu` itself (`user_project_override`, DR-049).
- **Expected plan count was wrong in the instructions:** 18 resources were announced to the owner, the plan showed 19 (8 APIs, not 7). The plan was correct; the announcement was a counting mistake.
- **Insecure bucket for AC-T-09.2:** a bucket without public access prevention is only MEDIUM in Trivy and would not fail the HIGH/CRITICAL policy; the negative test used a publicly readable bucket instead (DR-053).
- **Who ran Terraform:** SPEC-04 has the owner run Terraform. At the owner's request, the assistant ran the bootstrap, `init`, `plan` and both `apply` commands on the owner's machine with the owner's credentials, each `apply` only after the owner's explicit approval of the shown plan (DR-052).
- **Waiting on pipelines:** two of the assistant's wait loops queried the API with a filter that never matched (MR refs and branch names), so the owner saw finished pipelines before the assistant reported them. Later checks used pipeline IDs directly.
- **WSL2 has no Linux distribution installed** on the dev machine; the bash script and Terraform ran in Git Bash on Windows (`terraform.exe` 1.16.7, checksum-verified).

### Open points
- GitLab CI/CD variables: the owner pastes the six `terraform output` values (all Protected); needed in M9.
- AC-T-09.1 on `main`: resolved — `lint:terraform` passed in `main` pipeline 3040306665 after the merge of MR !8.
- T2 (`platform`: cluster, node service account, static IPs) and the remaining parts of AC-T-08.1/08.2/08.5/08.6.

---

## M9 — Image publishing and release tags (SPEC-02, 2026-11-07)

### What was done
- `image:publish` (stage `build`, `main` only): same Docker-in-Docker build, size check, container smoke test and Trivy gate as `image:verify` (shared template `.image_build`), then keyless login as `bitecheck-ci-publisher` and push to `europe-west3-docker.pkg.dev/bitecheck-iu/bitecheck/bitecheck:<short SHA>`; digest from the registry into `build.env` (`dotenv`, 90 days). A retried job reuses an already published image (DR-056). `IMAGE_REPO` is derived from the Protected `GCP_*` variables.
- `release:retag` (stage `release`, tag pipelines for `v*`): checks the tag against `VERSION`, finds `<repo>:<short SHA>` and adds the git tag (e.g. `v1.1.0`) to that digest — no rebuild (`ci/retag_release.sh`). The image tag uses the `v` prefix at the owner's request (DR-056).
- `ci/gcp_auth.sh`: shared Workload Identity Federation login with `id_tokens`, credentials in a private temporary directory, docker login with a short-lived access token (DR-055).
- `workflow:rules` accept tag pipelines for `v*`; all `verify` jobs share a `.verify` template that keeps them out of tag pipelines.
- Decision records DR-055 (publishing details) and DR-056 (build once, deploy by digest); DR-031 extended.

### Verification
- **Pipeline(s):** MR !9 [3040318411](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040318411) and [3040320949](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040320949) (no publish job in MRs); `main` [3040325352](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040325352): `image:publish` (job 17833594489) authenticated without a key, passed all checks and pushed `bitecheck:30d10a69` = `sha256:865ddea026ab9864e03bb68e2bf5bcfb3ef291b3e1ce01db4489623701da12ab` (AC-CI-07.1). Throwaway probe from an unprotected branch: [3040320963](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3040320963), rejected `by the attribute condition` (AC-CI-07.3).
- **Registry (AC-CI-08.5):** one image with tag `30d10a69`, 48.7 MB compressed (console); deleting the tag was refused: `FAILED_PRECONDITION: cannot delete tag 30d10a69. The repository has enabled tag immutability`.
- **No secrets in logs (AC-CI-07.4):** publish and probe logs searched for JWTs, access tokens and keys: none.
- **No keys (AC-CI-07.2):** 0 user-managed keys on both CI service accounts.
- **Durations:** MR pipeline 107–111 s; `main` pipeline 128 s, of which `image:publish` 100 s (target up to the staging smoke test: 12 min).
- **Compute minutes used:** about 20 (1,206 s of job time in the five M9 pipelines, read from the API).
- shellcheck clean (with `-x` for the sourced helper); YAML structure checked locally.

### Problems and workarounds
- **The first unprotected-branch probe passed.** Google rejected the token correctly (`unauthorized_client: The given credential is rejected by the attribute condition`), but `gcp_login` did not stop: the probe called it without `set -e`, so the job ended green (pipeline 3040318592). Every step of the helper now returns non-zero by itself, and the actual token exchange (`gcloud auth print-access-token`) runs before anything else uses the credentials. The second probe failed as intended. The real scripts use `set -euo pipefail` and would have stopped anyway, but the helper must not depend on that. Note: `gcloud auth login --cred-file` prints "Authenticated with external account credentials" without contacting Google, which makes such a log look like a success.
- **AC-CI-07.3 needed hard-coded values:** on an unprotected branch the Protected `GCP_*` variables are not available, so a probe using them would fail for the wrong reason. The throwaway job hard-coded the (non-secret) provider and service account to reach the real token exchange.
- **AC-CI-09.1 cannot be shown yet:** `v1.0.0` is on a commit from before the pipeline (no image). The owner decided against tagging the current image by hand; the first retag is `v1.1.0` in M11 (DR-056).
- **Image tag format:** changed from the spec's bare version to the git tag (`v1.1.0`) at the owner's request, to match the owner's other registry.
- **`glab ci lint` was not possible** with the read-only token (`insufficient_scope`); the pipeline structure was checked with PyYAML instead, and the MR pipeline validated it on GitLab.
- **A push hung** for over two minutes once (no output); it was stopped and repeated with a timeout, which went through at once.
- **Local tooling:** the scratch Python environment had been partly cleaned up by Windows (broken `yaml`, missing `pip`); a fresh one was created.

### Open points
- AC-CI-09.1 with `v1.1.0` (M11, demo D1).
- `release:retag` has not run yet; its first run is part of D1.
- Next in the overall order: SPEC-04 T2 (`platform`: GKE cluster, node service account, static IPs).

---

## T2 — Terraform `platform` module: GKE Autopilot cluster (SPEC-04, 2026-11-08)

### What was done
- Root module `infra/terraform/platform/` (Terraform 1.16.7, provider `google` 8.8.1, same lock file as `foundation`), state prefix `platform`:
  - GKE Autopilot cluster `bitecheck`, regional `europe-west3`, release channel Regular, public control-plane endpoint, `deletion_protection = false` (DR-060, DR-061).
  - Node service account `bitecheck-gke-nodes` with `roles/container.defaultNodeServiceAccount` on the project and `roles/artifactregistry.reader` on the `bitecheck` repository only; set via `cluster_autoscaling.auto_provisioning_defaults.service_account` (DR-059).
  - Global static IPs `bitecheck-stage-ip` and `bitecheck-prod-ip` (names per DR-057).
  - Outputs `gke_cluster_name`, `gke_location`, `staging_ip`, `production_ip`, `gke_nodes_service_account`, `get_credentials_command`; `terraform.tfvars.example`.
- Inputs from `foundation` as plain variables (DR-058). `lint:terraform` cache now keyed on both lock files (DR-053).
- `infra/terraform/README.md` (platform workflow, outputs, costs), README infrastructure section and diagram, CHANGELOG.
- Decision records DR-058 to DR-061. Missing pipeline rows for MR !11 and MR !12 added to the evidence.

### Verification
- **Local, before the plan:** `terraform fmt -check`, `validate`, tflint (both modules, 0 issues), `trivy config` → 0 HIGH/CRITICAL after the inline suppression of `GCP-0061` (DR-061); remaining notes LOW/MEDIUM (`GCP-0049`, `GCP-0051`, `GCP-0059`).
- **Plan:** `Plan: 6 to add, 0 to change, 0 to destroy.` (cluster, node service account, 2 IAM bindings, 2 addresses). The owner approved it before the apply.
- **Apply (AC-T-08.1):** `Apply complete! Resources: 6 added, 0 changed, 0 destroyed.` in 307 s; the cluster took 4 min 39 s.
- **Idempotency (AC-T-08.2):** `terraform plan -detailed-exitcode` → exit 0, no changes, in `platform` and again in `foundation`. No `lifecycle.ignore_changes` was needed for Autopilot-managed fields.
- **Cluster (AC-K-07.1):** Autopilot, release channel Regular, `europe-west3`, `RUNNING`, GKE `1.36.4-gke.2377000`, nodes as `bitecheck-gke-nodes`.
- **State versions (AC-T-08.5):** two generations of `platform/default.tfstate` in the bucket (plus three of `foundation`).
- **No keys (AC-T-08.6):** 0 user-managed keys on `bitecheck-gke-nodes`.
- **Outputs:** staging IP `136.81.20.14`, production IP `136.81.10.157` (for the Cloudflare records).
- **Pipeline(s):** branch [3042034913](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3042034913), MR !13 [3042042392](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3042042392), `main` [3042045170](https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/3042045170) — all green.
- **Cost:** GKE's free-tier credit covers the management fee of one Autopilot cluster per billing account; no other project on the billing account has a GKE cluster. Until K2 only the two reserved, unused static IPs cost money. Real numbers per day: AC-K-10.2 after 7 days.

### Problems and workarounds
- **Local Terraform version:** the `terraform` on `PATH` (winget) is 1.16.5 and was refused by `required_version = "= 1.16.7"`, as intended. The checksum-verified 1.16.7 binary from T1 was used.
- **`kubectl` access:** `gcloud container clusters get-credentials` worked, but `kubectl` needs `gke-gcloud-auth-plugin`, which is not installed on the dev machine. AC-K-07.2 (pod with the published image) moves to K2, where SPEC-03 lists it anyway.
- **Who ran Terraform:** as in T1, the assistant ran `init`, `plan` and `apply` on the owner's machine with the owner's credentials; `apply` only after the owner's explicit approval of the shown plan (DR-052).

### Open points
- Owner: GitLab CI/CD variables `GKE_CLUSTER_NAME = bitecheck` and `GKE_LOCATION = europe-west3` (Protected).
- Owner: Cloudflare A records `bitecheck-stage` → `136.81.20.14` and `bitecheck` → `136.81.10.157`, DNS only (can wait until K3, when the Ingresses use the IPs).
- Owner: install `gke-gcloud-auth-plugin` (`gcloud components install gke-gcloud-auth-plugin`) before K2.
- AC-T-08.3 (drift) any time now; AC-T-08.4 (destroy and recreate) before the final demo.

---

## K2 — Namespaces, staging Secret and first deployment (SPEC-03, 2026-11-08)

### What was done
- `infra/cluster/bootstrap_namespaces.sh`: checks that the `kubectl` context is the GKE cluster `bitecheck`, applies `k8s/cluster/namespaces.yaml`, and creates the Secret `bitecheck-off-auth` in `bitecheck-stage` from a hidden prompt or the `OFF_BASIC_AUTH` environment variable. The value reaches `kubectl` only through stdin (`create`/`replace`, not `apply`, so it is not copied into an annotation); an existing Secret is kept unless `REPLACE_SECRET=true`. `infra/cluster/README.md` documents the steps after Terraform and the first deployment by hand.
- Contact address for Open Food Facts: `bitecheck@sulemanb.com` (Cloudflare Email Routing to the owner's mailbox, set up and tested by the owner) in both overlays (DR-062).
- Manifest changes from the first deployment: startup probe, liveness without initial delay, `terminationGracePeriodSeconds: 25` (DR-062; DR-038 and DR-039 annotated).
- Decision record DR-062.

### Verification
- **Namespaces:** `bitecheck-stage` and `bitecheck-prod` created with `pod-security.kubernetes.io/enforce: restricted` and the `environment` label.
- **Secret:** `secret/bitecheck-off-auth created`; the script lists only the key `OFF_BASIC_AUTH`.
- **Pod Security (AC-K-13.1):** a privileged busybox pod is rejected by `restricted:latest` with four violations.
- **First deployment (AC-K-07.2):** digest `sha256:4ef1615f…51c0` (image `b29aa345`, published by pipeline 3040422886) set with kustomize 5.8.3 in a temporary copy of the staging overlay, `kubectl apply -k`. Both pods pulled the image from Artifact Registry through the node service account and run on a Spot node. Rollout complete about 2.5 minutes after the apply, including a new node.
- **Second rollout** with the startup probe: complete, 0 restarts.
- **Port-forward check:** health, version (`1.0.0`, `staging`), allergens and a real product lookup (`3017620422003`, from the Open Food Facts staging server with the Secret's credentials) all answer 200.
- **Inside the pod (AC-K-13.2):** UID 10001, root filesystem read-only, `/tmp` writable.
- **Ingress:** created with the static IP `136.81.20.14`; the managed certificate is `Provisioning` until the DNS record exists (K3).
- **Budget (AC-K-10.1):** 50 EUR budget with alerts exists since T1 (DR-051).

### Problems and workarounds
- **Liveness restarts on the first start:** the app needed about 37 s (new node) and 11 s (warm node) to start at 250m CPU, instead of under 5 s locally; the liveness probe restarted each pod once. Fixed with a startup probe (DR-062).
- **Autopilot lowered the grace period** for Spot Pods from 30 s to 25 s with a warning; the base manifest now says 25 s (DR-062).
- **Deprecated Ingress annotation warning** (`kubernetes.io/ingress.class`): kept, because GKE's external Ingress is selected this way (DR-062).
- **Running the bootstrap script:** the assistant's attempt to start the script in the owner's terminal was blocked by the assistant's own permission check (it writes a Secret). At the owner's request, the assistant then ran it with the public staging value passed as environment variable `OFF_BASIC_AUTH`; the value never appeared on a `kubectl` command line.
- **No standalone `kustomize` on the dev machine:** the release binary 5.8.3 (same version as `lint:k8s`, checksum-verified) was used from a temporary directory; `kubectl`'s built-in kustomize cannot run `edit set image`.
- **`gke-gcloud-auth-plugin`** (open point from T2) was installed by the owner; `kubectl` works with the cluster.

### Open points
- K3: Cloudflare A records (DNS only) `bitecheck-stage` → `136.81.20.14` and `bitecheck` → `136.81.10.157`, certificates `Active`, HTTPS checks, production overlay, phone test.
- The Ingress (load balancer) for staging exists from now on and is billed.

---

## K3 — HTTPS for staging and production (SPEC-03, 2026-11-08)

### What was done
- Cloudflare A records, **DNS only**, created by the owner: `bitecheck-stage` → `136.81.20.14`, `bitecheck` → `136.81.10.157`; no CAA record exists (DR-063).
- First deployment to `bitecheck-prod` by hand, same digest as staging (`b29aa345`, `sha256:4ef1615f…51c0`), same method as in K2; Ingress, ManagedCertificate, FrontendConfig and BackendConfig created by the production overlay.
- `kubernetes.io/change-cause` set by hand on both Deployments for the manual deploys.
- Decision records DR-063 (DNS only, Google-managed certificate) and DR-064 (global load balancer, data residency); DR-037 annotated (API versions accepted).
- README: architecture diagram (user → Cloudflare DNS → load balancer → Ingress → Service → pods → Open Food Facts), setup order, useful commands, costs and teardown; AC-14.3 marked passed.

### Verification
- **Production rollout:** 2/2 ready 64 s after `kubectl apply -k`, 0 restarts.
- **Certificates:** both `Active` at 15:15 UTC; checks started 15:04 (production certificate created 15:03, DNS records about 14:55), i.e. **about 11–20 minutes** to provision. Issuer Google Trust Services (WR3).
- **HTTPS (AC-K-08.1):** `/version` → `HTTP/2 200` on both hosts, valid certificate.
- **Redirect (AC-K-08.2):** `http://…/` → `301` to `https://…`.
- **Security headers (AC-K-08.3):** CSP, `nosniff`, `referrer-policy`, `permissions-policy` arrive through the load balancer.
- **Phone (AC-K-08.4 / SPEC-01 AC-14.3):** the owner scanned a real barcode on `https://bitecheck.sulemanb.com` and got the correct result card.
- **Load balancer health (AC-K-08.5):** all four endpoints `HEALTHY`.
- **Self-healing (AC-K-09.4):** one staging pod deleted; replacement ready after 16 s; 107 requests every 0.5 s during the test, all `200`.
- **Rollout history (AC-K-09.5):** `CHANGE-CAUSE` visible; the pipeline sets it from M10.

### Problems and workarounds
- **"Website not reachable" on the phone** during provisioning: HTTPS was already configured on the load balancer, but without an issued certificate it closed the TLS connection (`SSL_ERROR_SYSCALL`). Nothing was changed; the certificates became `Active` on their own.
- **`curl -I` returns 405:** SPEC-03 checks with `curl -sSI`, i.e. `HEAD`; the app only allows `GET` on its endpoints. The checks used `GET` with the headers printed (`curl -sS -D -`).
- **Windows line endings in `gcloud` output** broke a loop over backend-service names in Git Bash; fixed with `tr -d '
'`.

### Open points
- Screenshots by the owner: phone result card (for the report and README), healthy backends in the console, certificate `Active`.
- SPEC-02 M10: pipeline deployments, then AC-K-09.2 (zero-downtime rolling update) and AC-K-09.3 (contained failed rollout).
- Costs: two load balancers and four pods run from now on; real cost per day after 7 days (AC-K-10.2).

---

## M10 — Deployment stages (SPEC-02, 2026-11-08)

### What was done
- Deployment jobs in `.gitlab-ci.yml` (DR-066): `deploy:staging` and `smoke:staging` (automatic on `main`), `deploy:production` (manual, needs `smoke:staging`, pipeline *blocked* until started) and `smoke:production`, manual `rollback:staging` / `rollback:production`; GitLab environments `staging` / `production` with URL and tier; `resource_group` per environment.
- `ci/deploy.sh` (dry run, apply by digest, change-cause, rollout status, automatic undo with diagnostics, images of both namespaces), `ci/smoke_test.sh` (HTTPS checks with retry), `ci/rollback.sh`, `ci/k8s_env.sh` (environment → namespace, cluster login).
- Quality gate split into the stages `validate`, `lint`, `security`, `test` at the owner's request; all jobs still start at once. Because eight stages did not fit on one screen, the owner then asked for one stage again: `lint-test-security` (DR-065, follow-up MR).
- README CI/CD section rewritten (diagram, job table, path to production, three rollback paths); DR-031 extended (kubectl 1.36.5, GKE plugin, smoke image); DR-065, DR-066.
- GitLab CI/CD variables `STAGING_URL` and `PRODUCTION_URL` (Protected) added by the owner.

### Verification
- **Local:** shellcheck clean; `ci/smoke_test.sh` passed against both live URLs and failed with a wrong commit SHA; the deploy tool setup (GKE plugin, kubectl, kustomize, checksums) ran in `google/cloud-sdk:590.0.1-alpine` under Docker; GitLab's lint API simulated the `main` pipeline (`dry_run_ref=main`) with the expected jobs, stages and manual jobs.
- **Branch pipeline 3042161705:** all 9 quality-gate jobs started at the same second (15:43:23), 36 s in total.
- **First pipeline deployment, `main` pipeline 3042168360:** `deploy:staging` logged in as `bitecheck-ci-deployer`, server-side dry run and apply succeeded, rolling update done in 34 s; `smoke:staging` passed on the first try. The owner started `deploy:production` (rollout and smoke passed). Both namespaces run digest `sha256:b5cd98c5…49bf5` (AC-CI-10.2); GitLab environments list both deployments with commit and pipeline (AC-CI-10.1); rollout history shows the change-cause (AC-K-09.5).
- **Durations:** merge → staging verified 4 min 32 s (target NFR-CI-P2: ≤ 12 min); MR pipeline 99 s (target ≤ 8 min). `deploy:*` about 2 min each, of which about 30 s tool setup and about 35–60 s rollout.

### Problems and workarounds
- **kubectl version:** Alpine's `kubectl` package is 1.34, two minor versions behind the cluster (1.36), outside kubectl's supported version skew; gcloud's `kubectl` component added 40 s per job. Used the official 1.36.5 binary with SHA-256 check (DR-031).
- **Deployer rights untested before the merge:** checking them by impersonating the service account would have needed an extra IAM role for the owner; not granted. The first `main` pipeline confirmed `roles/container.developer` is enough, including for the GKE custom resources.
- **Docker Desktop was not running** at first; the owner started it for the local test of the job image.

### Open points
- M11: demos D2, D1 (release `1.1.0`, zero-downtime loop AC-K-09.2) and D3 (automatic undo AC-CI-10.3, Re-deploy AC-CI-10.5, contained rollout AC-K-09.3); screenshots (pipeline graph, environments page); README badges; DORA metrics.

---

## M11 — Demonstrations, releases 1.1.0 and 1.2.0 (SPEC-02, 2026-11-09)

### What was done
- **D2 (broken change):** MR !19 reported allergen traces as `contains`. `test:pytest` failed (4 tests), GitLab blocked the merge, no image was built; MR closed unmerged, branch deleted.
- **D1 (feature + release 1.1.0):** vegan / vegetarian badge from Open Food Facts `ingredients_analysis_tags` (DR-067; new response field `diet`, badges on the result card, 12 new tests, 209 in total, coverage 99.5 %), `VERSION` 1.1.0, CHANGELOG `[1.1.0]` covering all work since 1.0.0. Merged (MR !20) → staging automatically → production by click → tag `v1.1.0` by hand → `release:retag`.
- **Automatic releases** (MR !21, DR-068): `release:publish` creates tag `v<VERSION>` and a GitLab Release with the CHANGELOG notes after `smoke:production`, when the merge changed `VERSION`; job token, no new secret.
- **D3 (failed release):** MR !22 referenced a missing Secret key in the staging overlay (DR-069); CI green, staging rollout undone automatically, production skipped; reverted with MR !23.
- **Release 1.2.0** (MR !24): light blue design (contrast kept at WCAG AA, verdict colours unchanged), tag pipelines named "Release v<VERSION>". First real run of `release:publish`: tag `v1.2.0`, GitLab Release "BiteCheck 1.2.0" and the version image tag were all created by the pipeline.
- Zero-downtime measurements with a request loop and a baseline (DR-070); evidence Tables 1–4 completed; DORA-style metrics; decision records DR-067 to DR-071; README badges.

### Verification
- **D2:** MR pipeline 3046023515 failed in 39 s; "Merge blocked: 1 check failed — Pipeline must succeed" (owner's screenshot).
- **D1:** `main` pipeline 3046091396; staging loop 651/651 × 200 while the commit switched; both environments on digest `sha256:ae9cb0ec…8d9d`; `/version` → `1.1.0` on both URLs; badge checked in the browser (Twix ice cream → "Not vegan"). Tag pipeline 3046177341: image carries `3ec90c88` and `v1.1.0` (AC-CI-09.1).
- **D3:** `main` pipeline 3046234859: `ProgressDeadlineExceeded`, `couldn't find key OFF_STAGING_TOKEN`, automatic `rollout undo`, job failed, smoke and production skipped; loop 1,287/1,288 × 200, all from the old version. Revert deployed by pipeline 3046292618.
- **1.2.0:** `main` pipeline 3046368810 → `release:publish` `Created v1.2.0 on ed34647d` → tag pipeline 3046401630 "Release v1.2.0" → image `ed34647d` + `v1.2.0` on `sha256:267f5793…795f`. Both URLs serve 1.2.0 with the blue stylesheet.
- **Lead time** branch push → production smoke about 16 min (median of three); production change failure rate 0/3 (Table 3).

### Problems and workarounds
- **GitLab infrastructure error:** in pipeline 3046091396 `lint:shell` failed while fetching the repository (`HTTP 500`, `expected flush after ref listing`); the gate correctly stopped the build. The owner retried the job, and the pipeline continued.
- **One stalled request per rollout** in two of three measured rollouts, at the moment a new endpoint was attached to the load balancer; baseline without deployment clean (DR-070). The first loop did not record curl's exit code; it was added for the later runs.
- **"Version tag missing" in the console:** Artifact Registry's version list shows only one tag per image; `gcloud artifacts docker tags list` and the image detail page show both. `main` pipelines are shown as "In main", because the version is only known from the tag pipeline (DR-068, DR-071).
- **Page still green after 1.2.0:** the browser had cached the old `styles.css`; a hard reload showed the blue design. Both URLs served the new stylesheet.
- **Compute minutes:** about 88 of 400 were left; the 1.2.0 branch was pushed with `ci.skip`, and three manual checks were left out (DR-071).
- **Local test server:** `APP_ENV=development` is not an allowed value (`local`, `staging`, `production`); started with `APP_ENV=local`.

### Open points
- Owner: screenshots (pipeline graph `main`, environments page, phone result card with the blue design), AC-K-10.2 real costs from 2026-11-15, teardown after the assessment (`terraform destroy` in `platform`, DNS records, email routing, GitLab token).
- Not done by decision (DR-071): AC-CI-10.5, AC-T-08.3, AC-T-08.4.
- Decision record "Platform cost" (SPEC-03 §14.3 item 13): estimate versus the real numbers of AC-K-10.2, written with the billing report after 2026-11-15.
- Documentation review (2026-11-09): five mandatory decision records that had been decided and implemented but not written down were added as DR-072 (managed Kubernetes), DR-073 (continuous delivery vs deployment), DR-074 (deployment mechanism), DR-075 (Secrets handling) and DR-076 (one cluster, two namespaces); README CI/CD section completed with the access model and the variable list.

---

## Front-end usability, releases 1.3.0–1.3.2 (2026-11-15)

### What was done
- **1.3.0** (MR !27): Hide / Show button for "My allergens" with a summary line, state remembered on the device; allergens sorted alphabetically on the chips and the result card; faster scanning (native `BarcodeDetector`, HD camera, continuous autofocus, wide scan box, 15 fps, vibration on success, scan tip, double-handling guard; DR-079); footer with the university project, developer and programme.
- **1.3.1** (MR !28): short description under the title; footer without the repeated disclaimer and data source (DR-078).
- **1.3.2** (MR !29): `Cache-Control: no-cache` for the page and its files (DR-080); tagline "[ Check before you bite ]" next to the title, one-line description.
- Decision records DR-078 to DR-081, CHANGELOG sections 1.3.0 to 1.3.2.

### Verification
- Locally (`APP_ENV=local`, port 8077) at desktop width and at 375 × 812 (phone): chips start with Celery, Cereals containing gluten, Crustaceans; Hide → summary "Selected: Peanuts", state kept after reload; Show restores the chips; no horizontal overflow; no console errors. Camera scanning could not be tested in the local browser.
- Tests: 209 → 214 (three new cache-header tests, see DR-080); ruff lint and format clean.
- MR pipelines 3070160954, 3070181005, 3070197677 passed; `main` pipelines 3070165092 (1.3.0) and 3070184289 (1.3.1) deployed to staging; `main` pipeline 3070202839 (1.3.2) deployed to staging and production, `smoke:production` passed (job 18042760101), `release:publish` (job 18042760103) created `v1.3.2`.
- `/version` on both URLs: `1.3.2`, commit `30b7b6c4`; `curl -I https://bitecheck.sulemanb.com/` shows `cache-control: no-cache`.
- Owner check on 2026-11-15: layout, folding and scanning work on desktop and phone; scanning noticeably faster on the phone.

### Problems and workarounds
- **Hide button "not responding" on desktop:** the browser ran a cached `app.js` from before 1.3.0 (the chips were also unsorted). Fixed for the future with DR-080; one hard reload was needed once.
- **Tagline with `white-space: nowrap`** made the header wider than a phone screen in the first draft; replaced by a wrapping flex layout before the commit.
- **Releases 1.3.0 and 1.3.1** were never promoted to production, so they have no tag and no GitLab Release (DR-081).
- Compute minutes: branch pushes used `ci.skip`; only MR and `main` pipelines ran.

### Open points
- Owner: new screenshot of the blue result card for `docs/screenshot-result.png` and the phone screenshot (AC-K-08.4).

---

## Teardown after the assessment (2026-12-24)

### What was done
- Assessment passed; the owner approved the removal of the complete Google Cloud project after reviewing both destroy plans.
- Both Ingresses deleted first, so that GKE removed the load balancers it had created outside Terraform; the static IPs changed from `IN_USE` to `RESERVED`.
- `platform`: `Apply complete! Resources: 0 added, 0 changed, 6 destroyed.` (cluster 6 min 4 s).
- `foundation`: `Apply complete! Resources: 0 added, 0 changed, 19 destroyed.` (registry with all images, CI identity, budget).
- The two Cloudflare A records removed by the owner; the project shut down, including the state bucket.
- README: offline status and *Bring it back online*; `infra/terraform/README.md`: corrected teardown order.

### Verification
- Before the shutdown: no clusters, instances, disks, addresses, forwarding rules or image repositories left; both Terraform states empty.
- After it: project state `DELETE_REQUESTED`, billing disabled.

### Notes
- The installed Terraform was 1.16.5, the modules pin 1.16.7: the destroy ran from a temporary copy with the version constraint relaxed. The code in the repository is unchanged.
- The project can be restored for about 30 days, but not the resources destroyed before the shutdown.
- A complete rebuild from the code was not tested.
