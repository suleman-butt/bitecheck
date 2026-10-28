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
