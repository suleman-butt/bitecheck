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
- SIGTERM → readiness 503 in a real Linux container (M5).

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
- Empty `?allergens=` semantics (M3).
