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
- **Consequences:** Readiness reports `shutting_down` from the moment SIGTERM arrives. Note: uvicorn also stops accepting new connections on SIGTERM, so Kubernetes usually removes the endpoint first; a `preStop` delay is a SPEC-03 concern. Behaviour in a Linux container is to be verified in M5.
