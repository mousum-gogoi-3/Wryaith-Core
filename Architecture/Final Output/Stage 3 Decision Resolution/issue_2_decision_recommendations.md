# Wryaith — Issue #2 Deferred Decision Recommendations

**Date:** 29 November 2026  
**Status:** **PROPOSED** (Recommendations only — NOT APPROVED, NOT IMPLEMENTED)  
**Authoritative Reference:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) §12, §14.3, §18  
**Source Register:** [Wryaith_Problem_Register_FINAL.md](file:///D:/Wryaith%20New/Problem%20Register/Wryaith_Problem_Register_FINAL.md) §13.6

> **Rule:** None of the four recommendations below are approved until explicitly reviewed and approved by the project owner. All four preserve the approved three-dimensional outcome model (`lifecycle_state`, `completeness`, `verdict`), malicious-evidence precedence, and non-`BENIGN` rule for incomplete scans.

---

## 1. Issue #2A — Retry Attempt Isolation (`DEFERRED` → `PROPOSED`)

### Original Status & Technical Context
- **Original Status:** **DEFERRED** (Issue #2A / Issue #6A).
- **Problem:** In `Previous architecture files.md` §10.1 (lines 1414–1419), `commit_job_results()` counts `v_completed_stages` and `v_failed_stages` from `scanner_stage_results WHERE job_id = p_job_id`. Because `scanner_stage_results` and `findings` have no attempt-specific identifier, a retry (`attempt_number = 2`) inherits `COMPLETED` or `FAILED` stage rows from `attempt_number = 1`. A retry could either falsely achieve `completeness = 'COMPLETE'` using stale stage results from a crashed attempt, or falsely inherit `FAILED` from a transient error on attempt 1.
- **Note on Existing Schema:** `worker_leases` already has `attempt_number INTEGER NOT NULL DEFAULT 1` and `lease_id UUID`.

### Options Considered
1. **Option A — Explicit `attempt_id UUID` + `attempt_number INTEGER` on `scanner_stage_results` and `findings`:**
   - Every worker claim (`claim_worker_leases()`) generates a unique `attempt_id` (or uses `worker_leases.lease_id` as the attempt key) and stores `attempt_number`.
   - `scanner_stage_results` and `findings` store `attempt_id` (and `attempt_number`) with composite FK `(tenant_id, job_id)` preserved.
   - `commit_job_results()` validates that the caller's `p_lease_id` matches the active lease (which uniquely identifies the current attempt), inserts stage results/findings tagged with `attempt_id`, and computes `completeness` **only** over `scanner_stage_results WHERE job_id = p_job_id AND attempt_id = v_attempt_id`.
   - **Verdict across attempts:** Per approved rule, confirmed `MALICIOUS` findings from *any* attempt are preserved (`SELECT EXISTS (... FROM findings WHERE job_id = p_job_id AND severity IN ('HIGH','CRITICAL'))`), while `completeness` reflects only the current attempt. Duplicate findings across retries are prevented per-attempt via `UNIQUE (attempt_id, finding_id)` (or `evidence_id` generated per attempt) while preserving historical rows.
2. **Option B — `attempt_number` integer only (no `attempt_id` UUID):**
   - Simpler column, but relies on monotonic `retry_count + 1` consistency across `scan_jobs` and `worker_leases`. Any race or manual reset of `retry_count` could collide with historical `attempt_number` rows.

### Trade-offs & Implications
- **Security:** Prevents stale workers from an older attempt from contaminating the current attempt (`lease_id` + `lease_version` fencing already blocks stale commits, and `attempt_id` isolates stage aggregation). Preserves full audit trail of earlier attempts and ensures confirmed malicious evidence from an earlier attempt is never lost.
- **Operational:** Minimal storage overhead (one UUID column + index `(tenant_id, job_id, attempt_id)`). Requires updating `scanner_stage_results`, `findings`, `commit_job_results()`, and Alembic migration scripts.

### Recommended Approach (**PROPOSED**)
- **Adopt Option A (`attempt_id UUID` tied to `worker_leases.lease_id` + `attempt_number`).**
- Compute `completeness` strictly from the current `attempt_id`, while evaluating `verdict = 'MALICIOUS'` across all durable `findings` for `job_id` (unless explicitly superseded by analyst `disposition`).
- **Dependencies:** Blocks `Issue #5` (retry policy) and `Issue #6` (`commit_job_results()` completeness accuracy).
- **Remaining Question:** Should `findings` from a failed attempt that were *non-malicious* (`LOW`/`MEDIUM`) be surfaced in the final report or marked `superseded_by_attempt_id` in UI/API?

---

## 2. Issue #2B — Required vs. Optional Scanner Stages (`DEFERRED` → `PROPOSED`)

### Original Status & Technical Context
- **Original Status:** **DEFERRED** (Issue #2B / Issue #6A / Issue #8).
- **Problem:** `commit_job_results()` hardcodes `v_required_stages := 1` (line 1117). It has no way to distinguish a mandatory scanner (e.g., ClamAV or YARA) from an optional enrichment/ML stage (e.g., XGBoost or future Isolation Forest), nor how to represent `SKIPPED` or `UNAVAILABLE` stages.

### Options Considered
1. **Option A — Scan-Profile Stage Policy Table / JSONB Config (`REQUIRED` vs `OPTIONAL` per stage):**
   - Each scan job references a `scan_profile` (or `scan_jobs.required_engines TEXT[]` / `scan_profile_config JSONB` snapshotted at job `ACCEPTED` time).
   - Each configured stage is classified as `REQUIRED` or `OPTIONAL`.
   - Extend `scanner_stage_results.status` CHECK constraint to include `'SKIPPED'` and `'UNAVAILABLE'` (in addition to `'PENDING'`, `'RUNNING'`, `'COMPLETED'`, `'FAILED'`, `'CANCELLED'`).
   - **Completeness Rules:**
     - `COMPLETE`: Every `REQUIRED` stage in the job's snapshot has `status = 'COMPLETED'` (for the current `attempt_id`). Optional stage failures/timeouts/skips are recorded in `scanner_stage_results` and do **not** prevent `COMPLETE` (or are surfaced as warnings).
     - `PARTIAL`: At least one `REQUIRED` stage has `status IN ('FAILED', 'CANCELLED', 'UNAVAILABLE', 'SKIPPED')` or has not yet reached `'COMPLETED'`.
   - **Verdict Independence:**
     - If confirmed malicious evidence exists (`HIGH`/`CRITICAL` shortcut or future Detection Policy Layer), `verdict = 'MALICIOUS'` **even if** a `REQUIRED` stage failed (`lifecycle_state = 'FAILED'`, `completeness = 'PARTIAL'`, `verdict = 'MALICIOUS'`).
     - If no malicious evidence exists and any `REQUIRED` stage failed/timed out/is missing, `verdict` **cannot** be `BENIGN` (remains `UNKNOWN`, `lifecycle_state = 'FAILED'`, `completeness = 'PARTIAL'`).
2. **Option B — Static Global List in Application Config:**
   - Simpler, but if the global list changes while jobs are `QUEUED`, in-flight jobs would be evaluated against the wrong stage count.

### Trade-offs & Implications
- **Security:** Eliminates the hardcoded `v_required_stages := 1` flaw where a single stage completing could falsely allow `BENIGN` even when other required scanners never ran. Snapshotting required engines at job creation prevents mid-flight policy drift.
- **Operational:** Requires defining the default V1 `REQUIRED` set (e.g., `['clamav', 'yara']` when both are enabled in V1, with `xgboost` `OPTIONAL` or `REQUIRED` per profile—must be explicitly approved by user, not invented).

### Recommended Approach (**PROPOSED**)
- **Adopt Option A (per-job snapshotted `REQUIRED` vs `OPTIONAL` stage list + `'SKIPPED'`/`'UNAVAILABLE'` stage statuses).**
- **Dependencies:** Blocks `Issue #8` and `Issue #6` (`commit_job_results()`).
- **Remaining Question:** Which exact engines (`clamav`, `yara`, `xgboost`) are `REQUIRED` vs `OPTIONAL` in the default V1 desktop/SDK profile?

---

## 3. Issue #2C — Cancellation Completeness & Persistence (`DEFERRED` → `PROPOSED`)

### Original Status & Technical Context
- **Original Status:** **DEFERRED** (Issue #2C / Issue #3).
- **Problem:** `CANCELLED` is listed as a terminal `lifecycle_state`, but no SQL function, API endpoint, lease-revocation rule, or completeness matrix exists for cancellation across upload, queue, active scan, or retry states.

### Options Considered
1. **Option A — Dedicated `cancel_scan_job(p_job_id, p_tenant_id, p_reason)` Transactional Operation:**
   - **Before scanning begins** (`SUBMITTED`, `UPLOADING`, `ACCEPTED`, `QUEUED`):
     - `lifecycle_state = 'CANCELLED'`, `completeness = 'NOT_APPLICABLE'`, `verdict = 'UNKNOWN'`, `completed_at = clock_timestamp()`.
     - Any active `upload_sessions` marked `'CANCELLED'`; staged/partial files queued for cleanup.
   - **During scanning or retries** (`IN_PROGRESS`, `RETRY_PENDING`):
     - Lock `scan_jobs` (`FOR UPDATE`), then active `worker_leases` (consistent lock order: `scan_jobs` → `worker_leases`).
     - Set active `worker_leases.lease_status = 'RECLAIMED'` (or `'RELEASED'`) so any in-flight worker attempting `commit_job_results()` fails fencing (`ACTIVE` check fails) and rolls back.
     - Check existing durable `findings` for `job_id`:
       - If confirmed malicious evidence already exists → preserve `verdict = 'MALICIOUS'`!
       - Otherwise → `verdict = 'UNKNOWN'`.
     - Completeness:
       - If any `scanner_stage_results` exist (or scanning started) → `completeness = 'PARTIAL'`.
       - If no stage started (e.g., `RETRY_PENDING` before attempt 1 ran, or `IN_PROGRESS` before any stage committed) → `completeness = 'PARTIAL'` if any stage was `RUNNING`/`FAILED`, else `'NOT_APPLICABLE'` (or `'PARTIAL'` uniformly once `IN_PROGRESS` is entered).
     - Set `lifecycle_state = 'CANCELLED'`, `completed_at = clock_timestamp()`.
     - Preserve all existing `findings` and `scanner_stage_results` for audit; do not delete quarantined malicious files automatically on cancel.
   - **Already terminal** (`COMPLETED`, `FAILED`, `CANCELLED`): Reject cancellation with `409 Conflict` / `invalid_state` (idempotent return if already `CANCELLED`).
2. **Option B — Soft-cancel flag only (wait for worker to finish):**
   - Leaves jobs stuck in `IN_PROGRESS` if a worker is hung or crashed.

### Recommended Approach (**PROPOSED**)
- **Adopt Option A (`cancel_scan_job()` transactional lease invalidation + malicious-evidence preservation + atomic `completed_at`).**
- **Dependencies:** Resolves `Issue #3` (`CANCELLED` `completed_at` persistence gap) and `Issue #2C`.
- **Remaining Question:** When a worker is mid-scan on a cancelled job, should `staging_files` for non-malicious cancelled jobs be deleted immediately or via TTL cleanup?

---

## 4. Issue #2D — File Integrity Verification Before `BENIGN` (`DEFERRED` → `PROPOSED`)

### Original Status & Technical Context
- **Original Status:** **DEFERRED** (Issue #2D / Issue #8).
- **Problem:** `commit_job_results()` assigns `verdict = 'BENIGN'` when `v_completed_stages >= v_required_stages`, `v_failed_stages = 0`, and `NOT v_has_high_or_critical`. It never verifies that the bytes scanned by every `REQUIRED` engine (`provenance.input_hash`) match the accepted file hash (`scan_jobs.file_hash` / `staging_files.file_hash`) or that the staged file was not modified/replaced before or during scanning (TOCTOU).

### Options Considered
1. **Option A — Two-Point Cryptographic Hash Verification (Staging + Per-Engine `provenance.input_hash`):**
   - **Point 1 (Ingestion/Staging):** Stream upload with O(1) SHA-256; verify `computed_hash == expected_file_hash` before `ACCEPTED`; store immutable `scan_jobs.file_hash` and `staging_files.file_hash`.
   - **Point 2 (Scanner Execution & Commit):**
     - Each scanner adapter computes/verifies the SHA-256 of the exact stream/handle it reads (or reads from an immutable content-addressed staging path) and records it in `Structure A.provenance.input_hash` (already in the Structure A schema!).
     - Inside `commit_job_results()`, before assigning `verdict = 'BENIGN'`, verify:
       1. `p_results_data->'provenance'->>'input_hash'` is non-null and equals `scan_jobs.file_hash` (and `staging_files.file_hash` when `staging_id` is present).
       2. Every `REQUIRED` stage in `scanner_stage_results` for the current `attempt_id` has a matching `input_hash == scan_jobs.file_hash`.
     - **Failure Behavior:** If `input_hash` is missing or mismatches `scan_jobs.file_hash`, **reject `BENIGN`**, set `lifecycle_state = 'FAILED'`, `completeness = 'PARTIAL'` (or `'UNKNOWN'`), `verdict = 'UNKNOWN'`, and record `error_message = 'File integrity mismatch or missing input_hash'`. (If `MALICIOUS` evidence was already found, preserve `MALICIOUS`.)
2. **Option B — Re-hash staging file on disk only after all scans finish:**
   - Detects post-scan replacement on disk, but does **not** prove the scanner itself actually read those exact bytes (vulnerable to TOCTOU between scanner open and post-scan hash, especially on Windows with `FILE_SHARE_WRITE`).

### Trade-offs & Implications
- **Security:** Ties the `BENIGN` verdict directly to the exact SHA-256 bytes each required scanner processed (`provenance.input_hash`), without inventing unsupported OS-level immutability guarantees. Explicitly acknowledges Windows `FILE_SHARE_WRITE` TOCTOU caveats (where VSS or exclusive read sharing is needed for endpoint files).
- **Operational:** Uses the already-documented `provenance.input_hash` field in Structure A; streaming SHA-256 during scanner read adds negligible CPU/O(1) memory overhead.

### Recommended Approach (**PROPOSED**)
- **Adopt Option A (Two-point SHA-256 verification: Ingestion `file_hash` + `commit_job_results()` check that every `REQUIRED` stage's `provenance.input_hash == scan_jobs.file_hash` before `BENIGN`).**
- **Dependencies:** Blocks `Issue #8` and `Issue #6` (`commit_job_results()`).
- **Remaining Question:** Should `input_hash` be persisted as a dedicated indexed column on `scanner_stage_results` (for fast SQL verification) or queried from `result_data->'provenance'->>'input_hash'`?

