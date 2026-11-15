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
| 2026-11-07 | 3040214198 | main | `676e33d` | passed | 37 s | — | — | Merge of MR !3 (container image check); 7 `verify` jobs, `image:verify` runs only in MRs |
| 2026-11-07 | 3040222788 | branch | `e48b6d0` | passed | 38 s | — | — | K1 branch after merging `main` (M8) into it; the MR was not open yet |
| 2026-11-07 | 3040224490 | MR !7 | `e48b6d0` | passed | 97 s | — | — | K1 MR: 8 `verify` jobs incl. `lint:k8s` (17833024607), `image:verify` (17833024608, 66 s) |
| 2026-11-07 | 3040227544 | main | `ab6587b` | passed | 32 s | — | — | Merge of MR !7 (K1); 8 `verify` jobs green, `lint:k8s` 17833040189 |
| 2026-11-07 | 3040240061 | MR !8 | `e648390` | passed | 102 s | — | — | Terraform `foundation` + `lint:terraform` (job 17833109157, 28 s): valid, tflint clean, Trivy 0 misconfigurations |
| 2026-11-07 | 3040242794 | branch (throwaway) | `bbb1990` | failed | 41 s | `lint:terraform` | — | AC-T-09.2: publicly readable bucket → Trivy `GCP-0001 (HIGH)` |
| 2026-11-07 | 3040242799 | branch (throwaway) | `d1f1944` | failed | 40 s | `lint:terraform` | — | AC-T-09.2: misformatted `versions.tf` → `terraform fmt -check` exit 3 |
| 2026-11-07 | 3040282470 | MR !8 | `c901591` | passed | 109 s | — | — | Budget measures usage before credits |
| 2026-11-07 | 3040287677 | MR !8 | `46e38ff` | passed | 100 s | — | — | Project lookup deferred until the APIs are enabled |
| 2026-11-07 | 3040295129 | MR !8 | `0874702` | passed | 101 s | — | — | Artifact Registry cleanup policies active |
| 2026-11-07 | 3040300705 | MR !8 | `5282347` | passed | — | — | — | T1 documentation |
| 2026-11-07 | 3040306665 | main | `b92eded` | passed | 42 s | — | — | Merge of MR !8; 9 `verify` jobs incl. `lint:terraform` (job 17833483112) |
| 2026-11-07 | 3040318411 | MR !9 | `4067dc8` | passed | 107 s | — | — | `image:publish` / `release:retag` added; MR pipeline has neither (no cloud access) |
| 2026-11-07 | 3040318592 | branch (throwaway) | `b395e2b` | passed (wrongly) | 36 s | — | — | AC-CI-07.3 first attempt: Google rejected the token, but the login helper continued; job green (DR-055) |
| 2026-11-07 | 3040320949 | MR !9 | `8b2499a` | passed | 111 s | — | — | Login helper fails on its own |
| 2026-11-07 | 3040320963 | branch (throwaway) | `43c4c71` | failed | 36 s | `wif:unprotected-probe` | — | AC-CI-07.3: `rejected by the attribute condition`, job failed |
| 2026-11-07 | 3040325352 | main | `30d10a6` | passed | 128 s | — | — (pushed to Artifact Registry) | Merge of MR !9; `image:publish` (job 17833594489, 100 s) pushed `bitecheck:30d10a69` = `sha256:865ddea0…12ab` |
| 2026-11-07 | 3040343232 | MR !10 | `8cfc25a` | passed | 251 s | — | — | M9 documentation; image tag = git tag (`v1.1.0` format) |
| 2026-11-07 | 3040349243 | main | `47074e5` | passed | 259 s | — | — (pushed to Artifact Registry) | Merge of MR !10; `image:publish` (job 17833712306, 102 s) pushed `bitecheck:47074e50` |
| 2026-11-07 | 3040376346 | MR !11 | `cfd4e68` | passed | 111 s | — | — | Kubernetes validation evidence (docs only) |
| 2026-11-07 | 3040380960 | main | `9d634ef` | passed | 248 s | — | — (pushed to Artifact Registry) | Merge of MR !11; `image:publish` pushed `bitecheck:9d634eff` |
| 2026-11-07 | 3040418219 | MR !12 | `a840795` | passed | 115 s | — | — | Shorter namespace, host and IP names (DR-057); `lint:k8s` passed with the new names |
| 2026-11-07 | 3040422886 | main | `b29aa34` | passed | 141 s | — | — (pushed to Artifact Registry) | Merge of MR !12; all 9 `verify` jobs and `image:publish` (job 17834122433, 106 s) pushed `bitecheck:b29aa345` |
| 2026-11-08 | 3042034913 | branch | `6898769` | passed | 31 s | — | — | Terraform `platform` module; `lint:terraform` checks both root modules |
| 2026-11-08 | 3042042392 | MR !13 | `6898769` | passed | 120 s | — | — | Terraform `platform` module (T2) |
| 2026-11-08 | 3042045170 | main | `a7405d1` | passed | 144 s | — | — (pushed to Artifact Registry) | Merge of MR !13; `lint:terraform` (job 17842703989) and `image:publish` (job 17842703990, 107 s) pushed `bitecheck:a7405d1d` |
| 2026-11-08 | 3042088921 | branch | `7e8e89a` | passed | 37 s | — | — | Cluster bootstrap script, startup probe, contact address (K2) |
| 2026-11-08 | 3042092664 | MR !14 | `7e8e89a` | passed | 202 s | — | — | K2 |
| 2026-11-08 | 3042097413 | main | `b5a0f95` | passed | 138 s | — | — (pushed to Artifact Registry) | Merge of MR !14; `image:publish` pushed `bitecheck:b5a0f95d` |
| 2026-11-08 | 3042132976 | branch | `2a34ea9` | passed | 37 s | — | — | HTTPS evidence (K3) |
| 2026-11-08 | 3042137952 | MR !15 | `2a34ea9` | passed | 106 s | — | — | K3 |
| 2026-11-08 | 3042142280 | main | `7f657c0` | passed | 144 s | — | — (pushed to Artifact Registry) | Merge of MR !15 |
| 2026-11-08 | 3042161705 | branch | `ed9b95c` | passed | 36 s | — | — | New stages `validate`/`lint`/`security`/`test`: all 9 jobs started at 15:43:23 |
| 2026-11-08 | 3042166036 | MR !16 | `ed9b95c` | passed | 99 s | — | — | Deploy jobs (M10); `image:verify` 63 s; no deploy jobs in MR pipelines |
| 2026-11-08 | 3042168360 | main | `78dadd1` | passed | 412 s (incl. waiting for the manual click) | — | **staging**, **production** | Merge of MR !16; first pipeline deployment. `image:publish` 105 s, `deploy:staging` 116 s, `smoke:staging` 12 s (staging verified 4 min 32 s after the pipeline started); `deploy:production` started by hand 15:57:12, 134 s; `smoke:production` 12 s |
| 2026-11-08 | 3042182760 | branch | `b31a284` | passed | 39 s | — | — | M10 evidence |
| 2026-11-08 | 3042186739 | MR !17 | `b31a284` | passed | 107 s | — | — | M10 evidence |
| 2026-11-08 | 3042193118 | main | `ec9b8f8` | blocked (production not started) | 277 s to `smoke:staging` | — | **staging** | Merge of MR !17 (docs only): published and deployed to staging automatically; production left on `78dadd1` on purpose |
| 2026-11-08 | 3042203566 | branch | `f179803` | passed | 31 s | — | — | One gate stage `lint-test-security` |
| 2026-11-08 | 3042205487 | MR !18 | `f179803` | passed | — | — | — | One gate stage |
| 2026-11-08 | 3042208837 | main | `4729956` | blocked (production not started) | 272 s | — | **staging** | Merge of MR !18: stages `lint-test-security`, `build`, `staging`, `production` |
| 2026-11-09 | 3045992122 | branch | `2780e0a` | failed | 38 s | `test:pytest` | — | **D2:** traces reported as `contains`; 4 failed, 193 passed; `image:verify` not reached |
| 2026-11-09 | 3046008929 | branch | `cd545de` | passed | 38 s | — | — | D1: vegan / vegetarian badge, 1.1.0 |
| 2026-11-09 | 3046023515 | MR !19 | `2780e0a` | failed | 39 s | `test:pytest` | — | **D2:** "Merge blocked: Pipeline must succeed"; `image:verify` skipped; MR closed unmerged |
| 2026-11-09 | 3046042835 | MR !20 | `cd545de` | passed | 133 s | — | — | D1 |
| 2026-11-09 | 3046091396 | main | `3ec90c8` | passed after retry | 555 s (incl. retry and manual click) | `lint:shell` (first try) | **staging**, **production** | **D1, 1.1.0.** First `lint:shell` failed in `git fetch` (`HTTP 500` from GitLab, infrastructure); retried job 17870736915 passed. `image:publish` 121 s, `deploy:staging` 135 s, `smoke:staging` 9 s, `deploy:production` 209 s, `smoke:production` 19 s |
| 2026-11-09 | 3046167150 | branch | `4aa88fc` | passed | 27 s | — | — | Automatic release job |
| 2026-11-09 | 3046177341 | tag `v1.1.0` | `3ec90c8` | passed | 49 s | — | — | `release:retag` (job 17871326397): `v1.1.0` added to `sha256:ae9cb0ec…8d9d`; tag created by hand |
| 2026-11-09 | 3046180153 | MR !21 | `4aa88fc` | passed | 113 s | — | — | Automatic release job |
| 2026-11-09 | 3046193272 | main | `0404104` | blocked (production not started) | 296 s | — | **staging** | Merge of MR !21 |
| 2026-11-09 | 3046218061 | branch | `18eebb0` | passed | 35 s | — | — | **D3:** passes all CI checks |
| 2026-11-09 | 3046225720 | MR !22 | `18eebb0` | passed | 118 s | — | — | D3 |
| 2026-11-09 | 3046234859 | main | `9379d54` | failed | 396 s | `deploy:staging` | — (rolled back) | **D3:** `ProgressDeadlineExceeded`, automatic `rollout undo` (job 17871762619, 243 s); smoke and production skipped |
| 2026-11-09 | 3046282338 | branch | `15cadf4` | passed | 41 s | — | — | Revert of D3 (GitLab revert branch) |
| 2026-11-09 | 3046284286 | MR !23 | `15cadf4` | passed | 110 s | — | — | Revert of D3 |
| 2026-11-09 | 3046292618 | main | `0bce317` | blocked (production not started) | 288 s | — | **staging** | Merge of MR !23: staging healthy again with the revert |
| 2026-11-09 | 3046348747 | branch | `036c01f` | skipped (`ci.skip`) | — | — | — | 1.2.0; pushed without pipeline to save compute minutes |
| 2026-11-09 | 3046362453 | MR !24 | `036c01f` | passed | 113 s | — | — | 1.2.0: light blue design, named release pipelines |
| 2026-11-09 | 3046368810 | main | `ed34647` | passed | 494 s (incl. manual click) | — | **staging**, **production** | **1.2.0.** `image:publish` 121 s, `deploy:staging` 125 s, `smoke:staging` 21 s, `deploy:production` 147 s, `smoke:production` 20 s, **`release:publish`** 21 s (job 17872837611): `Created v1.2.0 on ed34647d` + GitLab Release |
| 2026-11-09 | 3046401630 | tag `v1.2.0` | `ed34647` | passed | 37 s | — | — | Pipeline named **"Release v1.2.0"**; `release:retag` added `v1.2.0` to `sha256:267f5793…795f`; tag created by the pipeline |
| 2026-11-15 | 3070160927 | branch | `e979b9e` | skipped (`ci.skip`) | — | — | — | 1.3.0, pushed without pipeline |
| 2026-11-15 | 3070160954 | MR !27 | `e979b9e` | passed | 120 s | — | — | 1.3.0: foldable sorted allergen list, faster scanning, project footer; `image:verify` 82 s |
| 2026-11-15 | 3070165092 | main | `7261d94` | blocked (production not started) | 265 s | — | **staging** | 1.3.0. `image:publish` 102 s, `deploy:staging` 118 s, `smoke:staging` 14 s. Not promoted (DR-081) |
| 2026-11-15 | 3070180971 | branch | `824b7f0` | skipped (`ci.skip`) | — | — | — | 1.3.1 |
| 2026-11-15 | 3070181005 | MR !28 | `824b7f0` | passed | 96 s | — | — | 1.3.1: intro text, footer without repetitions |
| 2026-11-15 | 3070184289 | main | `ffde52b` | blocked (production not started) | 287 s | — | **staging** | 1.3.1. `image:publish` 111 s, `deploy:staging` 123 s, `smoke:staging` 18 s. Not promoted (DR-081) |
| 2026-11-15 | 3070197640 | branch | `6cf0227` | skipped (`ci.skip`) | — | — | — | 1.3.2 |
| 2026-11-15 | 3070197677 | MR !29 | `6cf0227` | passed | 98 s | — | — | 1.3.2: `Cache-Control: no-cache`, header layout |
| 2026-11-15 | 3070202839 | main | `30b7b6c` | passed | 447 s (incl. manual click) | — | **staging**, **production** | **1.3.2.** `image:publish` 112 s, `deploy:staging` 120 s, `smoke:staging` 16 s, `deploy:production` 140 s, `smoke:production` 9 s, `release:publish` (job 18042760103): tag `v1.3.2` + GitLab Release |
| 2026-11-15 | 3070221167 | tag `v1.3.2` | `30b7b6c` | passed | — | — | — | Pipeline named **"Release v1.3.2"**; `release:retag` added `v1.3.2` to the image; tag created by the pipeline |

Throwaway branches were never merged and were deleted from GitLab and locally (2026-10-28 and 2026-11-07).

## Table 2 — Acceptance evidence

| AC | Evidence | Result |
|---|---|---|
| AC-CI-01.1 *(manual)* | `git push origin ci/m7-quality-gate:main` → `remote: GitLab: You are not allowed to push code to protected branches on this project.` `! [remote rejected] … (pre-receive hook declined)` (2026-10-28). Screenshot: `ac-ci-01-1-push-rejected.png` (owner) | Passed |
| AC-CI-01.2 *(manual)* | **D2**, MR !19: pipeline 3046023515 failed in `test:pytest` (4 failed, e.g. `test_ac_11_2_trace_only_is_may_contain`); MR page: "Merge blocked: 1 check failed — Pipeline must succeed"; no image built (`image:verify` skipped). MR closed unmerged. Screenshot by owner | Passed |
| AC-CI-02.1 | MR !1 opened → only pipeline 3001174992 (`merge_request_event`); a later push to the MR branch → only 3001185087, no `push` pipeline for `ci/m7-quality-gate` | Passed |
| AC-CI-02.2 | Pipelines 3001174992, 3001185087 and 3040122460 (with `image:verify`): no job declares `id_tokens` or uses Google Cloud credentials; `image:verify` builds, tests and scans locally and pushes nothing. With publishing added: MR !9 pipelines 3040318411 and 3040320949 contain neither `image:publish` nor `release:retag` (the only jobs with `id_tokens`) | Passed |
| AC-CI-03.1 | Stages in the pipeline graph: `lint-test-security`, `build`, `staging`, `production` (`release` in tag pipelines); the spec's single `verify` stage under a descriptive name, after a short-lived layout with four gate stages (pipelines 3042161705–3042193118, DR-065). Screenshot by owner | Passed (screenshot by owner) |
| AC-CI-03.2 | Pipeline 3040125624 (MR !6): `lint:python` 17832469488 failed (ruff format), `image:verify` 17832469495 **skipped**. Also 3040125529: `lint:dockerfile` failed → `image:verify` skipped | Passed |
| AC-CI-04.1 | Pipeline 3001174992: test report summary 197 tests / 197 passed, coverage 99.50 % (pipeline and job `test:pytest` 17555127817). MR widget screenshot: `ac-ci-04-1-mr-tests-coverage.png` (owner) | Passed (API); screenshot by owner |
| AC-CI-04.2 | Pipeline 3001185221, job `test:pytest` 17555195665 failed: coverage 69.73 % (branch deleted `tests/api/` and `tests/unit/test_off_client.py`); all other jobs passed | Passed |
| AC-CI-05.1 | `main` pipeline 3001195401: `lint:python` 17555265792, `lint:dockerfile` 17555265794, `lint:shell` 17555265796 passed | Passed |
| AC-CI-05.2 | Pipeline 3001185241, job `security:dependencies` 17555195898 failed; `requirements.txt` pinned `starlette==0.47.1` (advisories fixed in 0.47.2–1.3.1, e.g. CVE-2025-54121); all other jobs passed | Passed |
| AC-CI-05.3 | Pipeline 3001185274, job `security:secrets` 17555196222 failed on a planted, obviously fake GitLab token (`glpat-` + 20 random characters) in `fake_secret_for_ci_test.py`; all other jobs passed; branch deleted | Passed |
| AC-CI-07.1 | `main` pipeline 3040325352, job `image:publish` 17833594489: `Workload Identity Federation: logging in as bitecheck-ci-publisher@…`, `Authenticated as …`, build + 7 smoke checks `PASS` + Trivy gate passed, `Login Succeeded`, `30d10a69: digest: sha256:865ddea026ab…12ab`; `build.env` with `IMAGE_DIGEST` / `IMAGE_REF` (dotenv artifact, expires 2027-02-05) | Passed |
| AC-CI-07.2 *(manual)* | `gcloud iam service-accounts keys list --managed-by=user` → 0 keys for `bitecheck-ci-publisher` and `bitecheck-ci-deployer` (2026-11-07, see AC-T-08.6) | Passed |
| AC-CI-07.3 | Throwaway branch (unprotected), temporary job `wif:unprotected-probe` with the non-secret values hard-coded (the Protected variables are absent there): pipeline 3040320963, job 17833570066 failed with `Error code unauthorized_client: The given credential is rejected by the attribute condition.` First attempt 3040318592 was rejected by Google too, but the job ended green because the helper did not stop (fixed, DR-055). Branch deleted | Passed |
| AC-CI-07.4 | Log of `image:publish` 17833594489 searched for JWTs (`eyJ` + 10 characters), access tokens (`ya29.`), `access_token` and private keys: no match. Only `token=eyJraWQiO` appears in the runner's own artifact-upload lines, truncated by GitLab (encoded JWT header, not a secret). Probe log 17833570066: no token either | Passed |
| AC-CI-08.1 | Pipeline 3040122460, job `image:verify` 17832449961: log shows each check — `PASS GET /health/live -> 200`, `/health/ready -> 200`, `/version -> 200, version 1.0.0, commit_sha a9f6429…`, `/api/v1/allergens -> 200, 14 items`, `/ -> 200, contains id="scan-button"`, CSP header, `process runs as UID 10001` | Passed |
| AC-CI-08.2 | Pipeline 3040190597, job `image:verify` 17832836400 failed: `FAIL process runs as UID 0, expected 10001` (branch set `USER root`, weakened the static test and silenced hadolint inline); container logs printed. First attempt 3040125529 was already stopped by hadolint DL3002 | Passed |
| AC-CI-08.3 | `reports/trivy-report.json` is attached to every `image:verify` job that reached the scan, also when the gate failed: 17832434002 (failed), 17832449961 (passed), 17832472544 (failed). Job 17832836400 has no report because the smoke test failed before the scan (steps run in the order of SPEC-02 §8.1) | Passed |
| AC-CI-08.4 | Pipeline 3040126171, job `image:verify` 17832472544 failed at the Trivy gate: `python:3.12.0-slim` (Debian 12.2) → `Total: 94 (HIGH: 81, CRITICAL: 13)` fixable in OS packages, 3 HIGH in Python packages; nothing pushed (no push step in MRs) | Passed |
| AC-K-09.1 | Local, 2026-11-07: `kustomize edit set image bitecheck=<repo>@sha256:…` in a temporary copy of each overlay; `diff` of the render before and after shows only the Deployment's `image` line changed (staging and production) | Passed |
| AC-K-07.1 | 2026-11-08, `gcloud container clusters describe bitecheck --region europe-west3`: `autopilot.enabled: true`, `releaseChannel.channel: REGULAR`, `location: europe-west3`, `status: RUNNING`, version `1.36.4-gke.2377000`, node service account `bitecheck-gke-nodes@bitecheck-iu.iam.gserviceaccount.com` | Passed |
| AC-K-07.2 | 2026-11-08, first deployment to `bitecheck-stage` by hand (temporary copy of the overlay, `kustomize edit set image bitecheck=…/bitecheck@sha256:4ef1615f…51c0`, `kubectl apply -k`): both pods `Running`, `imageID …/bitecheck@sha256:4ef1615fc2fc…51c0`, image pulled by the nodes (`bitecheck-gke-nodes`) without an image-pull error or pull secret | Passed |
| AC-K-07.3 *(manual)* | Replaced by SPEC-04 AC-T-08.4 (destroy and recreate with Terraform), which was not performed (DR-071) | Not done (DR-071) |
| AC-K-10.1 *(manual)* | Budget "BiteCheck monthly budget", 50 EUR, alerts at 50/90/100 %, created by Terraform in T1 (DR-051); console screenshot by the owner | Passed (screenshot by owner) |
| AC-K-13.1 | 2026-11-08, `kubectl -n bitecheck-stage run pspcheck --image=busybox --privileged --restart=Never -- true` → `Error from server (Forbidden): pods "pspcheck" is forbidden: violates PodSecurity "restricted:latest": privileged (container "pspcheck" must not set securityContext.privileged=true), allowPrivilegeEscalation != false (…), unrestricted capabilities (…), runAsNonRoot != true (…)`; no pod created | Passed |
| AC-K-13.2 | 2026-11-08, `kubectl exec` into `bitecheck-f869ff999-7s7vd`: `id -u` → `10001`; `touch /probe` → `Read-only file system`; `touch /tmp/probe` → works | Passed |
| K2 port-forward check | `kubectl -n bitecheck-stage port-forward service/bitecheck 18080:80`: `/health/live` 200, `/health/ready` 200, `/version` 200 (`1.0.0`, commit `b29aa345…`, `environment: staging`), `/api/v1/allergens` 200, `/api/v1/products/3017620422003` 200 (Nutella, from the Open Food Facts staging server with the Secret's credentials) | Passed |
| AC-K-08.1 | 2026-11-08 15:15 UTC: `curl -sS -D - https://bitecheck-stage.sulemanb.com/version` and `https://bitecheck.sulemanb.com/version` → `HTTP/2 200`, `environment` `staging` / `production`, certificate verified by curl (no `-k`); `openssl s_client`: issuer `C = US, O = Google Trust Services, CN = WR3`, subject the host name. `curl -I` (HEAD) gets `405`, because the app only allows `GET` (FR-08); the check therefore uses `GET` | Passed |
| AC-K-08.2 | `curl -sI http://bitecheck-stage.sulemanb.com/` → `HTTP/1.1 301 Moved Permanently`, `Location: https://bitecheck-stage.sulemanb.com:443/`; production the same | Passed |
| AC-K-08.3 | Responses through the load balancer (`via: 1.1 google`) carry `content-security-policy`, `x-content-type-options: nosniff`, `referrer-policy: no-referrer`, `permissions-policy: camera=(self), geolocation=(), microphone=()` and `x-request-id` | Passed |
| AC-K-08.4 *(manual)* | 2026-11-08, owner: `https://bitecheck.sulemanb.com` on a phone, real product barcode scanned with the camera → correct result card (SPEC-01 AC-14.3). Screenshot by the owner | Passed (screenshot by owner) |
| AC-K-08.5 *(manual)* | `gcloud compute backend-services get-health`: production `HEALTHY` 10.60.128.146 and .147, staging `HEALTHY` 10.60.128.5 and .6 (health check `/health/ready`, BackendConfig) | Passed; console screenshot by owner |
| AC-K-09.4 | 2026-11-08 15:16:37 UTC, `kubectl -n bitecheck-stage delete pod bitecheck-f869ff999-7s7vd` during a loop against `https://bitecheck-stage.sulemanb.com/version` every 0.5 s: replacement `bitecheck-f869ff999-4bwpk` ready, 2/2 ready again after **16 s**; loop: **107 requests, 107 × 200** | Passed |
| AC-K-09.5 | `kubectl rollout history deployment/bitecheck`: staging revision 3 `pipeline 3042168360 commit 78dadd17 by suleman-butt` (earlier revisions: manual deploys of K2/K3); production revision 2, same text (job 17843417578) | Passed |
| AC-K-09.2 | **D1** rollout of 1.1.0 to staging (pipeline 3046091396): loop against `https://bitecheck-stage.sulemanb.com/version` every 0.5 s from 16:40:02 to 16:50:07 UTC: **651 requests, 651 × 200**; `commit_sha` switched from `4729956b` to `3ec90c88` (mixed answers 16:48:37–16:49:00 while the pods were replaced one by one). Production rollout (same pipeline): 331 of 332 × 200, one request without answer at 16:53:22 while a new endpoint was added to the load balancer (DR-070). Baseline without deployment (production, 17:25–17:35): 644 × 200 | Passed (staging); production finding in DR-070 |
| AC-K-09.3 | **D3**: new pod `CreateContainerConfigError`, never ready; the Deployment reported `Progressing False ProgressDeadlineExceeded`; the two old pods kept running (13–14 min old afterwards) and served every answered request | Passed |
| AC-K-11.1 | `main` pipeline 3040227544 (merge of MR !7, `ab6587b`), job `lint:k8s` 17833040189 passed. Before: branch pipeline 3040198570 (job 17832880711) and MR pipeline 3040224490 (job 17833024607) | Passed |
| AC-K-11.2 | Pipeline 3040203049, job `lint:k8s` 17832905199 failed: `FAIL: Deployment bitecheck, container bitecheck: no readinessProbe` (both overlays), `ERROR: Kubernetes manifest validation failed`; throwaway branch `throwaway/ac-k-11-2-no-readiness-probe` (`c36e37d`) removed the probe from `k8s/base/deployment.yaml`; all other jobs passed. Not merged; branch deleted from GitLab and locally on 2026-11-07 | Passed |
| AC-CI-08.5 *(manual)* | `gcloud artifacts docker images list … --include-tags` → one image `sha256:865ddea0…12ab` with tag `30d10a69` (2026-11-07 17:03). `gcloud artifacts docker tags delete …:30d10a69` → `FAILED_PRECONDITION: cannot delete tag 30d10a69. The repository has enabled tag immutability`; tag unchanged | Passed |
| AC-CI-09.1 | Tag pipeline 3046177341: `v1.1.0` and `3ec90c88` → one digest `sha256:ae9cb0ec1cd4…8d9d`; tag pipeline 3046401630 ("Release v1.2.0"): `v1.2.0` and `ed34647d` → `sha256:267f5793020c…795f` (`gcloud artifacts docker tags list`). No rebuild | Passed |
| AC-CI-10.1 | Merge of MR !16 → pipeline 3042168360 → `deploy:staging` (job 17843417575) ran without manual action. GitLab environments API: `staging` and `production` `available`, last deployment `success`, commit `78dadd17`, pipeline 3042168360. Environment page screenshot by owner | Passed |
| AC-CI-10.2 | `deploy:production` (job 17843417578) logs the images of both namespaces: `bitecheck-stage` and `bitecheck-prod` both `…/bitecheck@sha256:b5cd98c5a5706db360d4b6c535a3ed1cca2ba61592506bb61cdb9eff9df49bf5` | Passed |
| AC-CI-10.3 | **D3**, pipeline 3046234859, job 17871762619: `error: deployment "bitecheck" exceeded its progress deadline` → diagnostics (`CreateContainerConfigError`, `couldn't find key OFF_STAGING_TOKEN in Secret bitecheck-stage/bitecheck-off-auth`) → `Automatic rollback: kubectl rollout undo` → `deployment.apps/bitecheck rolled back` → job failed (exit 1). Request loop during the release: 1,287 of 1,288 requests 200, all from the old version (one timeout, DR-070) | Passed |
| AC-CI-10.4 | `smoke:staging` (job 17843417576): `Waiting for https://bitecheck-stage.sulemanb.com to serve 78dadd1787706b51812367b4d1d8eb50927a4ae8`, `PASS /version`, allergens 14, page, TLS; `deploy:production` was a manual job that needed `smoke:staging` (not startable before). `smoke:production` (job 17843417579) passed the same way | Passed |
| AC-CI-10.5 | GitLab **Re-deploy** of an older deployment: not performed; skipped by the owner to save time and compute minutes (DR-071). Path 3 is documented in the README | Not done (DR-071) |
| AC-T-01.1 *(manual)* | 2026-11-07, `bootstrap_state.sh` → `gcloud storage buckets describe gs://bitecheck-iu-tfstate`: `location: EUROPE-WEST3`, `versioning_enabled: true`, `public_access_prevention: enforced`, `uniform_bucket_level_access: true`, lifecycle rule `isLive: false, numNewerVersions: 10` | Passed |
| AC-T-01.2 *(manual)* | Second run of the script: `gs://bitecheck-iu-tfstate already exists, nothing to change`, settings unchanged | Passed |
| AC-T-08.1 *(manual)* | `foundation` (T1): `terraform apply tfplan` → `Apply complete! Resources: 19 added, 0 changed, 0 destroyed.` in 112 s (the 8 APIs took 74 s). First plan attempt failed on the fresh project (DR-049). `platform` (T2, 2026-11-08): plan `6 to add, 0 to change, 0 to destroy` → `Apply complete! Resources: 6 added, 0 changed, 0 destroyed.` in 307 s (cluster 4 min 39 s, IPs 12 s, node service account 16 s, IAM 5–9 s) | Passed |
| AC-T-08.2 *(manual)* | `foundation`: `terraform plan -detailed-exitcode` after the apply → exit 0, `No changes. Your infrastructure matches the configuration.`; again after the cleanup-policy change (`0 added, 1 changed, 0 destroyed`) → `No changes.` `platform` (2026-11-08): `terraform plan -detailed-exitcode` right after the apply → exit 0, `found no differences, so no changes are needed`; `foundation` re-checked at the same time → no changes | Passed |
| AC-T-08.5 *(manual)* | `gcloud storage ls --all-versions gs://bitecheck-iu-tfstate/foundation/` lists 3 generations of `default.tfstate` after the first apply; `…/platform/` lists 2 generations of `default.tfstate` (empty state at init, state after the apply) and the lock objects of the four runs | Passed |
| AC-T-08.6 *(manual)* | `gcloud iam service-accounts keys list --managed-by=user` → 0 keys for `bitecheck-ci-publisher` and `bitecheck-ci-deployer` (2026-11-07) and for `bitecheck-gke-nodes` (2026-11-08, `Listed 0 items.`) | Passed |
| AC-T-09.1 | `lint:terraform` passed in MR !8 pipelines 3040240061, 3040282470, 3040287677, 3040295129 and on `main` in pipeline 3040306665 (job 17833483112) and 3040325352 | Passed |
| AC-T-09.2 | Pipeline 3040242794, job `lint:terraform` 17833127130 failed: `GCP-0001 (HIGH): Bucket allows public access.` (bucket with an `allUsers` reader binding). Pipeline 3040242799, job 17833127181 failed: `terraform fmt -check` diff for `versions.tf`, exit code 3. All other jobs passed in both; not merged, branches deleted | Passed |
| AC-T-08.3 *(manual)* | Drift detection and correction: not performed (DR-071) | Not done (DR-071) |
| AC-T-08.4 *(manual)* | Destroy and recreate of `platform`: not performed before submission (DR-071); `terraform destroy` follows after the assessment | Not done (DR-071) |
| AC-K-10.2 *(manual)* | Real cost per day after 7 days of running (from 2026-11-15) | Pending (owner, billing report) |

## Table 3 — DORA-style metrics

Calculated by hand from Table 1 for 2026-11-08 to 2026-11-15, the period with pipeline deployments (M10, M11 and the 1.3.x front-end releases).

| Metric | Definition used | Value |
|---|---|---|
| Deployment frequency | production deployments through the pipeline | 4 (`78dadd1`, `3ec90c8` = 1.1.0, `ed34647` = 1.2.0, `30b7b6c` = 1.3.2) on 3 days; staging: 11 (1.3.0 and 1.3.1 only in staging, DR-081) |
| Lead time for changes | branch push → successful `smoke:production` (median) | about 16 min (78dadd1: 15:43 → 15:59; 1.1.0: 16:20 → 16:54, incl. the infrastructure retry; 1.2.0: 17:51 → 18:06; 1.3.2: 10:01 → 10:13) |
| Change failure rate | production deployments that needed rollback or hotfix ÷ all production deployments | 0 / 4. In staging 1 of 11 deployments failed (D3, on purpose) and was undone automatically |
| Time to restore | failure detected → service healthy again | D3: no restore needed, the old pods kept serving. The failed rollout was undone 4 min after the deployment started (17:20:18 → 17:24:21), mostly the 150 s progress deadline |

These numbers come from a small solo project over a few days. They are illustrative, not statistically meaningful.

## Table 4 — Screenshot checklist

Stored outside the repository by the project owner; file names only.

| Screenshot | File name | Status |
|---|---|---|
| Direct push to `main` rejected (AC-CI-01.1) | `ac-ci-01-1-push-rejected.png` | Open |
| Pipeline graph — MR | `pipeline-graph-mr.png` | Open (possible now: pipeline 3040122460) |
| Pipeline graph — main | `pipeline-graph-main.png` | Open (e.g. pipeline 3046368810) |
| MR with test + coverage widget (MR !1) | `ac-ci-04-1-mr-tests-coverage.png` | Open |
| Blocked MR (D2) | `d2-blocked-mr.png` | Taken (owner, 2026-11-09) |
| Environments page with history | `environments-history.png` | Open |
| Artifact Registry tags | `artifact-registry-tags.png` | Open |
| WIF provider configuration | `wif-provider.png` | Open |
| Empty service-account key list | `sa-keys-empty.png` | Open |
| D3 rollback log | `d3-rollback-log.png` | Open |
| Footer with commit SHA on staging and production | `footer-staging.png`, `footer-production.png` | Open |
| D3 MR page "Failed to deploy to staging" / "Skipped deployment to production" | `d3-mr-failed-deploy.png` | Taken (owner, 2026-11-09) |
| Load balancers with healthy backends | `load-balancing.png` | Taken (owner, 2026-11-08) |
| Release v1.2.0 tag pipeline | `release-v1-2-0-pipeline.png` | Taken (owner, 2026-11-09) |
| Phone result card (AC-K-08.4) | `phone-result-card.png` | Open |
| Header, folded allergen section and footer (1.3.2) | `ui-1-3-2-desktop.png`, `ui-1-3-2-phone.png` | Open |
| Release v1.3.2 (GitLab Releases page) | `release-v1-3-2.png` | Open |
