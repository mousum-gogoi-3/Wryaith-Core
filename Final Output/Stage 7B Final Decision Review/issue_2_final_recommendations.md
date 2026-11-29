# Wryaith — Stage 7B Final Recommendations: Issue #2 (`#2A`, `#2B` + `XGBoost`, `#2C`, `#2D`)

**Date:** 29 November 2026  
**Note:** `DEC-XGB` training & V1 integration are **`APPROVED`** (Stage 7A). All other recommendations below are **`PROPOSED`** or **`UNDECIDED`** until explicit user approval.

---

## 1. `DEC-2A` — Logical Attempt Identity

- **Decision ID:** `DEC-2A`
- **Current Status:** `PROPOSED` (`DEFERRED` in `architecture.md`)
- **Original Problem:** Counting `scanner_stage_results` by `job_id` alone lets prior failed/crashed attempts contaminate retry completeness.
- **Verified Technical Facts:** `worker_leases` tracks temporary worker ownership (`lease_id`, `lease_version`, `attempt_number`), not logical execution identity.
- **Available Options:**
  - *Option A:* Independent `scan_attempts` (`attempt_id UUID`) with `scan_jobs 1:N scan_attempts 1:N worker_leases` and `scan_attempts 1:N scanner_stage_results/findings`.
  - *Option B:* `attempt_id = lease_id` (`REJECTED`).
- **Advantages and Disadvantages:** Option A cleanly separates ownership from execution, preserves historical attempts, and supports future stage-level resume; adds one `scan_attempts` table + FK. Option B breaks on lease handoff/resume.
- **Security Implications:** `lease_id` + `lease_version` + `worker_id` + `ACTIVE` fencing blocks stale workers; verdict queries check `findings` across **all** `attempt_id`s so `MALICIOUS` from Attempt 1 is never lost.
- **Operational Implications:** `completeness` is computed strictly from current `attempt_id`.
- **Dependencies:** Prerequisite for `DEC-GAP01` and `DEC-2B`.
- **Recommended Decision:** **Option A — Independent `scan_attempts` (`attempt_id UUID`)**.
- **Exact Proposed Architectural Behavior:** `claim_worker_leases()` creates a `scan_attempts` row (`attempt_number = retry_count + 1`) and links `worker_leases.attempt_id` to it; `record_stage_result()` tags stage results/findings with `attempt_id`.
- **Remaining Uncertainties:** Display policy for superseded `LOW`/`MEDIUM` findings from failed attempts; `PG-02`/`PG-04` `NOT EXECUTED`.
- **Explicit User Approval Required:** **YES**.

---

## 2. `DEC-2B` & `DEC-XGB` — Required vs. Optional Detection Engines & XGBoost V1 Architecture

- **Decision ID:** `DEC-2B` (paired with `DEC-XGB`)
- **Current Status:** `DEC-XGB` Training & V1 Integration = **`APPROVED`** (Stage 7A); `DEC-2B` `REQUIRED` vs. `OPTIONAL` = **`UNDECIDED`**; Policy Mechanism = **`PROPOSED`**.
- **Original Problem:** `v_required_stages := 1` is hardcoded; no `REQUIRED`/`OPTIONAL` policy exists, and the user approved XGBoost training + V1 integration (`"train"`).
- **Verified Technical Facts:**
  - Approved V1 detection stack: `ClamAV` (**APPROVED**), `YARA` (**APPROVED**), `XGBoost` (**APPROVED**). `Qwen3` is AI Investigator only; `LightGBM` is `DEFERRED`; `Isolation Forest` is `PROPOSED`.
  - PRD §5.5: A model prediction alone must not automatically be presented as confirmed malware.
  - PRD §7.3–7.4: Requires dataset provenance/licensing, strict train/val/test separation (no leakage), precision/recall/FPR/FNR evaluation, `feature_schema_version`, and `model_versions` registry.
- **Available Options (All Three Profiles Evaluated):**
  - **Profile A (`ClamAV + YARA + XGBoost` all `REQUIRED`):** Technically defensible **only after** XGBoost passes independent test evaluation (precision/recall/FPR/FNR), `model_versions` activation/rollback is verified, and inference latency/CPU/RAM budgets are benchmarked. Until then, any XGBoost model-load failure or timeout blocks `BENIGN` for every file.
  - **Profile B (`ClamAV + YARA` `REQUIRED`; `XGBoost` `OPTIONAL`):** Deterministic signature/rule engines gate `BENIGN`; XGBoost runs in V1 and enriches findings, degrading gracefully without blocking `BENIGN` if the ML model is unavailable/retraining/rolled back.
  - **Profile C (`ClamAV` or `YARA` `REQUIRED`; others `OPTIONAL`):** Highest availability, lowest detection coverage.
- **Advantages and Disadvantages:** Profile A maximizes multi-layer coverage at the cost of coupling `BENIGN` availability to ML inference health; Profile B balances deterministic reliability with V1 ML integration; Profile C risks missing YARA-only detections when YARA is down.
- **Security Implications:** `REQUIRED` `SKIPPED`/`UNAVAILABLE`/`FAILED`/`TIMED_OUT` **never** yields `BENIGN`. ML `raw_score` stays in `detection_data` (never mislabeled as calibrated `confidence` without calibration, and never auto-`MALICIOUS` without policy).
- **Operational Implications:** Configurable per-job `stage_policy` snapshot (`policy_id`, `policy_version`, `required_engines[]`, `optional_engines[]`) stored at `ACCEPTED` so mid-flight policy/model changes never affect queued/retrying jobs.
- **Dependencies:** Depends on `DEC-2A`; gates `DEC-GAP01`.
- **Recommended Decision:** **Adopt configurable hybrid `stage_policy` snapshot (`PROPOSED`); start V1 with Profile B while XGBoost pipeline is calibrated/benchmarked, with explicit promotion criteria to Profile A once XGBoost passes independent evaluation, `model_versions` rollback, and CPU/RAM/latency benchmarks.** *(User must explicitly select Profile A, B, or C.)*
- **Exact Proposed Architectural Behavior (Including All 12 XGBoost Requirements):**
  1. *Dataset & Labels (`PROPOSED`/`NEEDS DECISION`):* Curated benign + malicious datasets (e.g., EMBER/BODMAS per PRD §7.2 after license/quality review) with documented provenance and trustworthy labels.
  2. *Split Separation (`APPROVED` principle):* Strict train/validation/independent-test separation with zero sample/hash overlap.
  3. *Feature Extraction & Schema Versioning (`PROPOSED`):* Versioned feature extractor (`feature_schema_version`) enforced compatible with `model_versions.feature_schema_version` before inference.
  4. *Training & Reproducibility (`PROPOSED`):* Deterministic seeds, logged hyperparameters, `joblib` artifact + SHA-256 checksum.
  5. *Evaluation (`APPROVED` principle / thresholds `NEEDS DECISION`):* Precision, recall, FPR, and FNR tracked separately (no invented numeric targets).
  6. *Model Registry, Activation & Rollback (`PROPOSED`):* `model_versions` table (`model_name`, `model_version`, `training_dataset`, `feature_schema_version`, `metrics`, `artifact_path`, `approval_status`, `deployment_status`) supporting atomic promotion and rollback.
  7. *Inference & Resources (`APPROVED` V1 integration / `PROVISIONAL` budgets):* Shared Security Intelligence Engine invokes XGBoost within configurable CPU, RAM, and latency timeouts.
  8. *Score Separation (`APPROVED`):* `raw_score` vs. calibrated probability (`confidence` in `[0,1]`) vs. `SUSPICIOUS` vs. confirmed `MALICIOUS` kept strictly distinct.
- **Remaining Uncertainties:** User choice of Profile A/B/C; dataset provenance & metric acceptance thresholds (`NEEDS DECISION`); `PG-05` `NOT EXECUTED`.
- **Explicit User Approval Required:** **YES** (Profile A, B, or C; XGBoost training/V1 integration is already `APPROVED`).

---

## 3. `DEC-2C` — Cancellation Semantics & Concurrency

- **Decision ID:** `DEC-2C`
- **Current Status:** `PROPOSED` (`DEFERRED` in `architecture.md`)
- **Original Problem:** `CANCELLED` has no SQL/API persistence, lease-revocation, or completeness model.
- **Verified Technical Facts:** `completed_at` must be set once atomically; SQL lease revocation does not kill an OS process.
- **Available Options:** Transactional `cancel_scan_job()` locking `scan_jobs` → `worker_leases` vs. soft-cancel flag only.
- **Advantages and Disadvantages:** Transactional lock serializes cancel/commit races deterministically; soft-cancel leaves crashed workers stuck `IN_PROGRESS`.
- **Security Implications:** Preserves confirmed `MALICIOUS` verdicts and all historical `findings`; prevents late worker commits via `IN_PROGRESS` + `ACTIVE` lease fencing; never deletes `MALICIOUS` staging files.
- **Operational Implications:** Workers poll cancellation cooperatively; non-malicious staging cleanup waits for lease revocation + handle release.
- **Dependencies:** Resolves `Issue #3` (`CANCELLED` `completed_at`).
- **Recommended Decision:** **Transactional `cancel_scan_job()`**.
- **Exact Proposed Architectural Behavior:** Pre-scan (`SUBMITTED`..`QUEUED`) → `CANCELLED`/`NOT_APPLICABLE`/`UNKNOWN`; mid-scan/retry (`IN_PROGRESS`/`RETRY_PENDING`) → `CANCELLED`/`PARTIAL`/`UNKNOWN` (or `MALICIOUS` if confirmed) + active lease `RECLAIMED` + `completed_at`; terminal → `409 Conflict` / idempotent no-op.
- **Remaining Uncertainties:** `PG-06` `NOT EXECUTED`.
- **Explicit User Approval Required:** **YES**.

---

## 4. `DEC-2D` — Pre-`BENIGN` File-Integrity Verification

- **Decision ID:** `DEC-2D`
- **Current Status:** `PROPOSED` (`DEFERRED` in `architecture.md`)
- **Original Problem:** `commit_job_results()` can assign `BENIGN` without proving scanned bytes match `scan_jobs.file_hash`.
- **Verified Technical Facts:** Scanner-reported hashes alone can be echoed/forged or hit path-reopen TOCTOU.
- **Available Options:** Trusted Wryaith wrapper single-open simultaneous SHA-256 + read-only staging + SQL `input_hash` + `outcome='SUCCESS'` gate vs. SQL-only check (`REJECTED`).
- **Advantages and Disadvantages:** Eliminates external path-reopen TOCTOU on staged files; adds negligible streaming hash CPU.
- **Security Implications:** Guarantees (within trusted host TCB) that scanned bytes equal `scan_jobs.file_hash` **and** scan completed (`outcome='SUCCESS'`). Residual risks: host/root compromise, and pre-staging Windows endpoint `FILE_SHARE_WRITE` TOCTOU unless VSS/exclusive read-share is used.
- **Operational Implications:** Uses existing `Structure A.provenance.input_hash`.
- **Dependencies:** Interacts with `DEC-GAP01` and `DEC-CLAM` (`AlertExceedsMax yes`).
- **Recommended Decision:** **Combined read-only staging + single-open trusted wrapper + SQL gate**.
- **Exact Proposed Architectural Behavior:** Verify upload SHA-256 → mark staging read-only (`0444`/ACL) → wrapper opens once, streams simultaneously to `hashlib.sha256()` and scanners → `finalize_job_attempt()` blocks `BENIGN` unless all `REQUIRED` stages have `outcome='SUCCESS'` and `provenance.input_hash == scan_jobs.file_hash`.
- **Remaining Uncertainties:** Integrity/symlink tests `NOT EXECUTED`.
- **Explicit User Approval Required:** **YES**.

