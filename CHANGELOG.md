# Changelog

All notable changes to BiteCheck are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- M1 skeleton: FastAPI app factory, settings from environment variables (SPEC-01 §10.2).
- `GET /health/live`, `GET /health/ready` (503 while starting or shutting down), `GET /version`.
- JSON logging to stdout with request IDs; one access-log line per request using the route template; health checks logged at DEBUG only.
- Security headers (CSP, `nosniff`, `no-referrer`, `Permissions-Policy`) on every response, with a relaxed CSP on `/docs` only.
- Uniform error format for validation errors, unknown routes, wrong methods and unhandled exceptions.
- OpenAPI at `/openapi.json`, Swagger UI at `/docs`.
- Placeholder `index.html` (the real page follows in M4).
- Ruff and pytest configuration; test-wide guard that fails any un-mocked HTTP call.
- M2 pure logic: GS1 barcode validation (EAN-8, UPC-A, EAN-13, GTIN-14), the 14 EU allergens with Open Food Facts tag mapping and query parsing, the allergen verdict logic, and normalisation of Open Food Facts product JSON.
- Open Food Facts fixtures in `tests/fixtures/off/`, based on real staging responses where possible.
- `.gitattributes` forcing LF line endings.
- M3 `GET /api/v1/allergens` and `GET /api/v1/products/{barcode}?allergens=...` with allergen verdict.
- Open Food Facts client: shared `httpx.AsyncClient`, User-Agent, optional Basic auth (staging), timeout, no retries.
- In-memory cache (24 h for found products, 1 h for not-found), stale-if-error fallback, and a per-pod token-bucket rate limit (default 6 requests per minute).
- Error responses `PRODUCT_NOT_FOUND` (with "add product" link) and `UPSTREAM_UNAVAILABLE` (with `Retry-After: 30`).
- One INFO log line per Open Food Facts lookup (`upstream`, `upstream_status`, `upstream_duration_ms`, `cache_hit`, `outcome`).
- M4 web page (mobile-first, no build step): allergen chips saved in the browser only, camera barcode scanner, manual entry, result card with verdict banner, Nutri-Score, per-allergen status, ingredients, attribution and disclaimer; footer with version and commit.
- Vendored `html5-qrcode` 2.3.8 (Apache-2.0), verified against the npm registry checksum.
- M5 multi-stage `Dockerfile` (`python:3.12-slim`, non-root UID/GID 10001, OCI labels, build args `APP_VERSION`/`GIT_COMMIT_SHA`/`BUILD_TIME`, no pip in the runtime venv, works with a read-only root filesystem) and `.dockerignore`. Image: 156.5 MB uncompressed, about 53 MB compressed.
