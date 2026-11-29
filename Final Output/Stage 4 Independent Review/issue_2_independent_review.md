# Wryaith — Stage 4 Independent Review of Issue #2 Decisions

**Date:** 29 November 2026  
**Status:** **PROPOSED** (Independent Review — NOT APPROVED, `architecture.md` NOT MODIFIED)  
**Reviewed Document:** [issue_2_decision_recommendations.md](file:///D:/Wryaith%20New/Final%20Output/Stage%203%20Decision%20Resolution/issue_2_decision_recommendations.md)

---

## 1. Critical Architectural Discovery Affecting #2A & #2B

Independent inspection of `commit_job_results()` (`Previous architecture files.md` lines 1099–1489) reveals a **structural defect** whenever `v_required_stages > 1`:
- `commit_job_results()` accepts a **single** `p_scanner_engine`, inserts **one** `scanner_stage_results` row, immediately checks `v_completed_stages < v_required_stages` (setting `lifecycle_state = 'FAILED'`), and **releases the worker lease** (`lease_status = 'RELEASED'`).
- **Consequence:** With 2+ required stages (e.g., ClamAV + YARA), committing Stage 1 prematurely fails the job and releases the lease before Stage 2 can commit.
- **Required Redesign (`PROPOSED`):** Either (a) `commit_job_results()` accepts an array of all Structure A stage envelopes for the attempt and releases the lease once at the end, **or** (b) `record_stage_result()` records individual stages while a separate `finalize_job_attempt()` evaluates completeness/verdict and releases the lease.

---

## 2. Issue #2A — Retry Attempt Isolation (`REVISED`)

### Conceptual Separation
- **Scan Job (`job_id`):** Durable tenant-scoped scan request.
- **Logical Scan Attempt (`attempt_id`):** One logical execution of the scan pipeline (can have `attempt_number`).
- **Worker Lease (`lease_id` + `lease_version`):** Temporary worker ownership of a job/attempt.
- **Scanner-Stage Execution (`execution_id` / `stage_result_id`):** One engine run within an attempt.

### Critique & Alternatives
- **Option A (`PROPOSED` — Independent `attempt_id UUID` decoupled from `lease_id`):** `worker_leases` holds `attempt_id UUID NOT NULL` (multiple leases can reference one `attempt_id` if handoff/resume is ever added, or 1:1 in V1). `scanner_stage_results` and `findings` store `attempt_id` + `attempt_number`. `completeness` is computed strictly over `attempt_id = v_attempt_id`.
- **Option B (`REJECTED` — `attempt_id = lease_id`):** Conflates lease ownership with logical execution; breaks if a lease is transferred or a stage is resumed within the same logical attempt.
- **Option C (`REJECTED` — `attempt_number` integer only):** Fragile if `retry_count` is ever reset or manually re-run.

### All 10 Scenarios Analyzed
1. **Completes successfully:** Single `attempt_id`, all `REQUIRED` stages `COMPLETED`, `completeness = 'COMPLETE'`.
2. **Worker crashes mid-attempt:** Lease expires; `recover_expired_leases()` marks lease `RECLAIMED` and moves job to `RETRY_PENDING`.
3. **Lease expires & Worker B acquires:** `claim_worker_leases()` issues a new `lease_id` + `lease_version`.
4. **Worker B resumes same logical attempt:** Supported structurally by Option A (`worker_leases.attempt_id` points to existing `attempt_id`), though V1 defaults to starting a new `attempt_id` on retry unless stage-resume is explicitly designed (`DEFERRED`).
5. **Retry starts new logical attempt:** New `attempt_id` + `attempt_number = retry_count + 1`; prior attempt rows remain untouched in `scanner_stage_results` and `findings`.
6. **Old worker commits after losing lease:** Blocked by `lease_status = 'ACTIVE'` + `lease_version` fencing; transaction rolls back.
7. **Stage-level retry:** Retrying one stage within an attempt without restarting all stages is **DEFERRED**; Option A's `attempt_id` supports it if needed later (replace/supersede stage row within same `attempt_id`).
8. **Confirmed `MALICIOUS` in earlier attempt:** Preserved! Verdict check queries `findings` across **all** attempts for `job_id`, so a later partial/failed attempt never erases prior confirmed `MALICIOUS` evidence.
9. **Later attempt incomplete/conflicting:** `completeness` reflects only current `attempt_id`; `MALICIOUS` from any attempt takes precedence over `UNKNOWN`/`BENIGN`.
10. **Multiple workers race:** `FOR UPDATE SKIP LOCKED` + `unique_active_lease_idx` + `scan_jobs` → `worker_leases` lock order serialize all updates.

### Unresolved Questions
- Should `LOW`/`MEDIUM` findings from an earlier failed attempt appear in final reports or be tagged `superseded`?

---

## 3. Issue #2B — Required vs. Optional Scanner Stages (`CONFIRMED with REVISIONS`)

- **Policy Versioning & Snapshot:** `scan_jobs` snapshots `stage_policy` (versioned JSONB: `policy_version`, `required_engines[]`, `optional_engines[]`) at `ACCEPTED`/`QUEUED` time. Policy edits never affect already-queued or retrying jobs; retries inherit the exact snapshot.
- **Statuses:** Extend `scanner_stage_results.status` to `('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'SKIPPED', 'UNAVAILABLE', 'CANCELLED')`.
- **Completeness & Verdict Rules:**
  - `SKIPPED` or `UNAVAILABLE` on a `REQUIRED` stage **never** counts as `COMPLETED` and **always** forces `completeness = 'PARTIAL'` (blocking `BENIGN`).
  - `FAILED`, `SKIPPED`, or `UNAVAILABLE` on an `OPTIONAL` stage is recorded in `scanner_stage_results` and does **not** block `completeness = 'COMPLETE'`.
  - Timeouts (`outcome = 'TIMEOUT'`) map to `status = 'FAILED'`.
  - Confirmed `MALICIOUS` evidence overrides stage failures (`lifecycle_state = 'FAILED'`, `completeness = 'PARTIAL'`, `verdict = 'MALICIOUS'`).
- **Status:** **PROPOSED**. **Unresolved:** Exact V1 default `REQUIRED` engine list (e.g., `['clamav', 'yara']`).

---

## 4. Issue #2C — Cancellation Completeness (`REVISED`)

### 10 Race & Edge Scenarios
1. **Cancel before worker starts (`SUBMITTED`..`QUEUED`):** `CANCELLED`, `NOT_APPLICABLE`, `UNKNOWN`, `completed_at = clock_timestamp()`.
2. **Cancel while scanning (`IN_PROGRESS`):** `cancel_scan_job()` locks `scan_jobs` (`FOR UPDATE`) → `worker_leases`, sets `CANCELLED`, `completed_at`, revokes active lease (`RECLAIMED`). Worker's running OS process is **not** killed by SQL; worker must poll/check cancellation cooperatively, and late `commit_job_results()` fails `IN_PROGRESS` + `ACTIVE` checks and rolls back.
3. **Cancel while committing results:** `scan_jobs FOR UPDATE` serializes both; first transaction wins.
4. **Worker completes immediately before cancel:** `cancel_scan_job()` sees terminal `COMPLETED`/`FAILED` and rejects (`409 Conflict`); `completed_at` is never overwritten.
5. **Stale worker commits after cancel:** Rejected by `lifecycle_state = 'IN_PROGRESS'` and `lease_status = 'ACTIVE'` checks.
6. **Multiple cancel requests:** Idempotent `409`/no-op once `CANCELLED`; `completed_at` set **exactly once**.
7. **Lease revocation:** Marked `RECLAIMED` in same transaction as `CANCELLED`.
8. **Temporary-file cleanup:** Deferred until lease is revoked and no worker holds a handle; **never** delete `staging_files` if `verdict = 'MALICIOUS'` (quarantine instead).
9. **Confirmed `MALICIOUS` before cancel:** `cancel_scan_job()` checks durable `findings`; preserves `verdict = 'MALICIOUS'` (`CANCELLED`, `PARTIAL`, `MALICIOUS`).
10. **Cancel after completion:** Rejected (`409 Conflict`); terminal state and `completed_at` preserved.
- **Status:** **PROPOSED**.

---

## 5. Issue #2D — File Integrity Before `BENIGN` (`REVISED`)

- **Why Scanner-Reported Hash Alone Is Insufficient:** A buggy or compromised external adapter could echo `scan_jobs.file_hash` into `provenance.input_hash` without hashing the bytes it actually read, or an external daemon could reopen a replaced/symlinked path (TOCTOU).
- **Recommended Combined Design (Approaches B + C + D + E — `PROPOSED`):**
  1. **Immutable / Read-Only Staging:** Verify ingestion SHA-256 == `expected_file_hash` before `ACCEPTED`; write to server-generated UUID path; set read-only (`0444` / Windows read-only ACL); resolve handles with `GetFinalPathNameByHandle` on Windows to reject reparse-point escapes.
  2. **Trusted Wryaith Wrapper Single-Open Streaming:** Wryaith's trusted worker wrapper opens the staged file handle **once**, streams the exact bytes **simultaneously** to `hashlib.sha256()` and to each scanner (`zINSTREAM` for ClamAV; in-memory/handle buffer for YARA/XGBoost)—never passing raw paths for external re-open.
  3. **Archive Extraction Integrity:** For archives, the wrapper extracts into an isolated temp dir with bomb/traversal limits and hashes extracted members under the same trusted boundary.
  4. **Pre-Commit & SQL Gate:** Wrapper asserts `wrapper_hash == scan_jobs.file_hash` and `bytes_read == scan_jobs.file_size`, writes `wrapper_hash` into `provenance.input_hash`, and `commit_job_results()` blocks `BENIGN` unless every `REQUIRED` stage has `provenance.input_hash == scan_jobs.file_hash`.
- **Remaining Risks:** Does not defend against a compromised Wryaith worker process or host root/admin tampering; pre-staging endpoint live-file scanning on Windows retains `FILE_SHARE_WRITE` TOCTOU unless VSS or exclusive read-sharing is used.
- **Status:** **PROPOSED**.
