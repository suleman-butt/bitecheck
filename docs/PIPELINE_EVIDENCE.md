# Pipeline evidence

Raw data for the evaluation of the CI/CD pipeline. Pipeline and job IDs refer to the GitLab project `sulemanb/devops-cloud/bitecheck` (project ID 88222865); a pipeline is at `https://gitlab.com/sulemanb/devops-cloud/bitecheck/-/pipelines/<ID>`, a job at `…/-/jobs/<ID>`. Durations are GitLab's pipeline `duration` (wall-clock, without queue time). Dates are UTC.

---

## Table 1 — Pipeline runs

Newest at the bottom.

| Date | Pipeline ID | Trigger (MR / main / tag) | Commit | Result | Duration | Failed job (if any) | Deployed to | Notes |
|---|---|---|---|---|---|---|---|---|
| 2026-10-28 | 3001174992 | MR !1 | `b184ce4` | passed | 31 s | — | — | First pipeline of the project; 7 `verify` jobs, 197 tests, coverage 99.50 % |
| 2026-10-28 | 3001179511 | branch (throwaway) | `54ef994` | failed | 27 s | `test:pytest`, `security:secrets` | — | AC-CI-04.2 first attempt; `security:secrets` failure was a scan-scope bug (DR-030) |
| 2026-10-28 | 3001179519 | branch (throwaway) | `9a9d7d4` | failed | 28 s | `security:dependencies`, `security:secrets` | — | AC-CI-05.2 first attempt; same scan-scope bug |
| 2026-10-28 | 3001179535 | branch (throwaway) | `ecbd79f` | failed | 29 s | `security:secrets` | — | AC-CI-05.3 first attempt |
| 2026-10-28 | 3001185087 | MR !1 | `688024d` | passed | 29 s | — | — | gitleaks limited to `HEAD` history; push to an MR branch created no extra branch pipeline |
| 2026-10-28 | 3001185221 | branch (throwaway) | `6519b63` | failed | 27 s | `test:pytest` | — | AC-CI-04.2: coverage 69.73 % < 85 % |
| 2026-10-28 | 3001185241 | branch (throwaway) | `61bd5af` | failed | 31 s | `security:dependencies` | — | AC-CI-05.2: `starlette==0.47.1` |
| 2026-10-28 | 3001185274 | branch (throwaway) | `3635685` | failed | 30 s | `security:secrets` | — | AC-CI-05.3: fake `glpat-…` token |
| 2026-10-28 | 3001195401 | main | `a978031` | passed | 27 s | — | — | Merge of MR !1; 7 jobs green, coverage 99.50 % |
| 2026-10-28 | 3001208028 | main | `943402e` | passed | 28 s | — | — | Merge of MR !2 (documentation) |
| 2026-11-07 | 3040119664 | MR !3 | `b4cff0b` | failed | 82 s | `image:verify` | — | First `image:verify`: build, size, smoke test passed; Trivy gate failed on 2 fixable HIGH in `zlib1g` (DR-034) |
| 2026-11-07 | 3040122460 | MR !3 | `a9f6429` | passed | 112 s | — | — | Debian security updates in the image; 8 jobs green, 139.8 MB, 197 tests, 99.50 % |
| 2026-11-07 | 3040125529 | MR !4 (throwaway) | `3fab94f` | failed | 34 s | `lint:dockerfile` | — | AC-CI-08.2 first attempt: hadolint DL3002 caught `USER root`; `image:verify` skipped |
| 2026-11-07 | 3040125580 | MR !5 (throwaway) | `4a93a35` | canceled | 89 s | — | — | AC-CI-08.4 first push still contained the security-update step; auto-cancelled by the corrected push |
| 2026-11-07 | 3040125624 | MR !6 (throwaway) | `9dc9370` | failed | 36 s | `lint:python` | — | AC-CI-03.2: ruff format check failed; `image:verify` skipped |
| 2026-11-07 | 3040126171 | MR !5 (throwaway) | `500fe4c` | failed | 99 s | `image:verify` | — | AC-CI-08.4: `python:3.12.0-slim` (Debian 12.2); Trivy: 94 fixable HIGH/CRITICAL in OS packages + 3 in Python packages |
| 2026-11-07 | 3040190597 | MR !4 (throwaway) | `fa29824` | failed | 97 s | `image:verify` | — | AC-CI-08.2: hadolint silenced inline; smoke test `FAIL process runs as UID 0, expected 10001` |
| 2026-11-07 | 3040198570 | branch | `8c21d6f` | passed | 37 s | — | — | SPEC-03 K1 (`feat/k8s-manifests`): 8 `verify` jobs incl. the new `lint:k8s` (job 17832880711, 21 s) |
| 2026-11-07 | 3040203049 | branch (throwaway) | `c36e37d` | failed | 47 s | `lint:k8s` | — | AC-K-11.2: readiness probe removed; all other jobs passed |

Throwaway branches were never merged and were deleted from GitLab and locally (2026-10-28 and 2026-11-07).

## Table 2 — Acceptance evidence

| AC | Evidence | Result |
|---|---|---|
| AC-CI-01.1 *(manual)* | `git push origin ci/m7-quality-gate:main` → `remote: GitLab: You are not allowed to push code to protected branches on this project.` `! [remote rejected] … (pre-receive hook declined)` (2026-10-28). Screenshot: `ac-ci-01-1-push-rejected.png` (owner) | Passed |
| AC-CI-01.2 *(manual)* | Demo D2 | Pending (after M8) |
| AC-CI-02.1 | MR !1 opened → only pipeline 3001174992 (`merge_request_event`); a later push to the MR branch → only 3001185087, no `push` pipeline for `ci/m7-quality-gate` | Passed |
| AC-CI-02.2 | Pipelines 3001174992, 3001185087 and 3040122460 (with `image:verify`): no job declares `id_tokens` or uses Google Cloud credentials; `image:verify` builds, tests and scans locally and pushes nothing | Passed (re-check when publishing is added) |
| AC-CI-03.1 | Pipeline graph screenshot | Pending (needs all stages) |
| AC-CI-03.2 | Pipeline 3040125624 (MR !6): `lint:python` 17832469488 failed (ruff format), `image:verify` 17832469495 **skipped**. Also 3040125529: `lint:dockerfile` failed → `image:verify` skipped | Passed |
| AC-CI-04.1 | Pipeline 3001174992: test report summary 197 tests / 197 passed, coverage 99.50 % (pipeline and job `test:pytest` 17555127817). MR widget screenshot: `ac-ci-04-1-mr-tests-coverage.png` (owner) | Passed (API); screenshot by owner |
| AC-CI-04.2 | Pipeline 3001185221, job `test:pytest` 17555195665 failed: coverage 69.73 % (branch deleted `tests/api/` and `tests/unit/test_off_client.py`); all other jobs passed | Passed |
| AC-CI-05.1 | `main` pipeline 3001195401: `lint:python` 17555265792, `lint:dockerfile` 17555265794, `lint:shell` 17555265796 passed | Passed |
| AC-CI-05.2 | Pipeline 3001185241, job `security:dependencies` 17555195898 failed; `requirements.txt` pinned `starlette==0.47.1` (advisories fixed in 0.47.2–1.3.1, e.g. CVE-2025-54121); all other jobs passed | Passed |
| AC-CI-05.3 | Pipeline 3001185274, job `security:secrets` 17555196222 failed on a planted, obviously fake GitLab token (`glpat-` + 20 random characters) in `fake_secret_for_ci_test.py`; all other jobs passed; branch deleted | Passed |
| AC-CI-08.1 | Pipeline 3040122460, job `image:verify` 17832449961: log shows each check — `PASS GET /health/live -> 200`, `/health/ready -> 200`, `/version -> 200, version 1.0.0, commit_sha a9f6429…`, `/api/v1/allergens -> 200, 14 items`, `/ -> 200, contains id="scan-button"`, CSP header, `process runs as UID 10001` | Passed |
| AC-CI-08.2 | Pipeline 3040190597, job `image:verify` 17832836400 failed: `FAIL process runs as UID 0, expected 10001` (branch set `USER root`, weakened the static test and silenced hadolint inline); container logs printed. First attempt 3040125529 was already stopped by hadolint DL3002 | Passed |
| AC-CI-08.3 | `reports/trivy-report.json` is attached to every `image:verify` job that reached the scan, also when the gate failed: 17832434002 (failed), 17832449961 (passed), 17832472544 (failed). Job 17832836400 has no report because the smoke test failed before the scan (steps run in the order of SPEC-02 §8.1) | Passed |
| AC-CI-08.4 | Pipeline 3040126171, job `image:verify` 17832472544 failed at the Trivy gate: `python:3.12.0-slim` (Debian 12.2) → `Total: 94 (HIGH: 81, CRITICAL: 13)` fixable in OS packages, 3 HIGH in Python packages; nothing pushed (no push step in MRs) | Passed |
| AC-K-09.1 | Local, 2026-11-07: `kustomize edit set image bitecheck=<repo>@sha256:…` in a temporary copy of each overlay; `diff` of the render before and after shows only the Deployment's `image` line changed (staging and production) | Passed |
| AC-K-11.1 | Branch pipeline 3040198570, job `lint:k8s` 17832880711 passed (both overlays valid, security and probe checks passed). On `main`: after the merge | Passed on the branch; `main` pending |
| AC-K-11.2 | Pipeline 3040203049, job `lint:k8s` 17832905199 failed: `FAIL: Deployment bitecheck, container bitecheck: no readinessProbe` (both overlays), `ERROR: Kubernetes manifest validation failed`; throwaway branch `throwaway/ac-k-11-2-no-readiness-probe` (`c36e37d`) removed the probe from `k8s/base/deployment.yaml`; all other jobs passed. Not merged; branch deleted from GitLab and locally on 2026-11-07 | Passed |

## Table 3 — DORA-style metrics

Calculated by hand from Table 1 for the period M10–M11 (no deployments yet).

| Metric | Definition used | Value |
|---|---|---|
| Deployment frequency | production deployments per week | — |
| Lead time for changes | first commit of MR → successful `smoke:production` (median) | — |
| Change failure rate | production deployments that needed rollback or hotfix ÷ all production deployments | — |
| Time to restore | failure detected → service healthy again | — |

These numbers come from a small solo project over a short period. They are illustrative, not statistically meaningful.

## Table 4 — Screenshot checklist

Stored outside the repository by the project owner; file names only.

| Screenshot | File name | Status |
|---|---|---|
| Direct push to `main` rejected (AC-CI-01.1) | `ac-ci-01-1-push-rejected.png` | Open |
| Pipeline graph — MR | `pipeline-graph-mr.png` | Open (possible now: pipeline 3040122460) |
| Pipeline graph — main | `pipeline-graph-main.png` | Open (after M10) |
| MR with test + coverage widget (MR !1) | `ac-ci-04-1-mr-tests-coverage.png` | Open |
| Blocked MR (D2) | `d2-blocked-mr.png` | Open |
| Environments page with history | `environments-history.png` | Open |
| Artifact Registry tags | `artifact-registry-tags.png` | Open |
| WIF provider configuration | `wif-provider.png` | Open |
| Empty service-account key list | `sa-keys-empty.png` | Open |
| D3 rollback log | `d3-rollback-log.png` | Open |
| Footer with commit SHA on staging and production | `footer-staging.png`, `footer-production.png` | Open |
