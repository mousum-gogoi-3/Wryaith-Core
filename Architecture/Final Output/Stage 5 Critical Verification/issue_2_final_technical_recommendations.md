# Wryaith — Issue #2 Final Technical Decision Packages

**Date:** 29 November 2026  
**Status:** **PROPOSED** (Decision packages for explicit user approval — NOT APPROVED)  
**References:** `Knowledge/All knowledge and decision records.md` §4, §8; `PRD/prd.md` §5–6; `Final Output/architecture.md` §12, §14, §18

---

## 1. Issue #2A — Logical Attempts vs. Worker Leases (`PROPOSED`)

- **Validated Conclusion:** `attempt_id` **must remain independent** from `worker_leases.lease_id` (**Stage 4 conclusion confirmed**).
- **Conceptual Data Model (`PROPOSED`):**
  - `scan_jobs (job_id PK)` `1:N` `scan_attempts (attempt_id PK, tenant_id, job_id, attempt_number, status, started_at, ended_at)`
  - `scan_attempts (attempt_id)` `1:N` `worker_leases (lease_id PK, ..., attempt_id FK)`
  - `scan_attempts (attempt_id)` `1:N` `scanner_stage_results (..., attempt_id FK)`
  - `scan_attempts (attempt_id)` `1:N` `findings (..., attempt_id FK)`
  - Composite tenant FKs `(tenant_id, job_id)` retained on all child tables for RLS & tenant integrity.
- **10-Scenario Verification:**
  1. *Worker crash (unexpired lease):* Wait for `lease_expiry`, `recover_expired_leases()` sets lease `RECLAIMED` and job `RETRY_PENDING`.
  2. *Lease expiry & recovery:* New worker claims job; in V1 default, creates new `attempt_id` (`attempt_number = retry_count + 1`).
  3. *New worker resumes same logical attempt:* Structurally supported by `worker_leases.attempt_id` pointing to the existing `attempt_id` if stage-resume is enabled later.
  4. *Explicit retry creates new attempt:* New `attempt_id`; old attempt's `scanner_stage_results` and `findings` remain intact for audit.
  5. *Stage-level retry within an attempt:* `UNIQUE (attempt_id, scanner_engine, stage_order)` with explicit superseded/retry tracking (deferred for V1).
  6. *Old worker stale commit:* Blocked by `lease_id`, `lease_version`, `worker_id`, `lease_status = 'ACTIVE'`, `lease_expiry > v_current_time`.
  7. *Concurrent worker race:* Serialized by `FOR UPDATE SKIP LOCKED`, `unique_active_lease_idx`, and `scan_jobs` → `worker_leases` lock order.
  8. *Malicious evidence from earlier attempt:* Verdict query checks `findings` across **all** `attempt_id`s for `job_id` → `MALICIOUS` never lost.
  9. *Incomplete evidence from later attempt:* `completeness` queries **only** current `attempt_id` → incomplete retry never yields `BENIGN`.
  10. *Cancellation during attempt:* Marks active attempt `CANCELLED`, revokes active lease, preserves `MALICIOUS` if already persisted.

---

## 2. Issue #2B — Required vs. Optional Scanner-Stage Policy (`PROPOSED`)

- **Approved-Source Engine Check (No Invented List!):**
  - **Approved detection engines in V1 stack (`Knowledge` §4, `architecture.md` §4):** `ClamAV` (signatures), `YARA` (rules), `XGBoost` (ML baseline). (`LightGBM` is **DEFERRED**; `Isolation Forest` is **PROPOSED**; `Qwen3` is **AI Investigator only**.)
  - **Critical Gap (`UNRESOLVED USER DECISION`):** None of the approved source documents (`Knowledge`, `PRD`, `Problem Register`, `Previous Architecture`) explicitly define which subset of `{ClamAV, YARA, XGBoost}` is `REQUIRED` vs. `OPTIONAL` in the default V1 profile! **The user must explicitly decide the V1 required-engine list.**
- **Policy Model Comparison:**
  - *A. Inline JSONB snapshot per job* (`scan_jobs.stage_policy JSONB`) — self-contained, zero join overhead.
  - *B. Reference to immutable versioned policy table* (`scan_policies(policy_id, version, ...)`).
  - *C. Hybrid (`PROPOSED` — Recommended):* Store `policy_id` + `policy_version` **and** snapshot the resolved `required_engines[]` / `optional_engines[]` JSONB on `scan_jobs` at `ACCEPTED` time.
- **Rules (`PROPOSED`):**
  - Policy changes never affect already-queued or retrying jobs; retries inherit the job's snapshot.
  - Distinct stage statuses: `'PENDING'`, `'RUNNING'`, `'COMPLETED'`, `'FAILED'`, `'TIMED_OUT'` (or `'FAILED'` + timeout flag), `'SKIPPED'`, `'UNAVAILABLE'`, `'CANCELLED'`.
  - Any `REQUIRED` stage in `('FAILED', 'TIMED_OUT', 'SKIPPED', 'UNAVAILABLE', 'CANCELLED')` forces `completeness = 'PARTIAL'` and **blocks `BENIGN`**.
  - `OPTIONAL` stage failures/skips/unavailability are recorded but do **not** block `completeness = 'COMPLETE'`.
  - Confirmed `MALICIOUS` evidence always preserves `verdict = 'MALICIOUS'` even when `lifecycle_state = 'FAILED'` and `completeness = 'PARTIAL'`.

---

## 3. Issue #2C — Cancellation & Commit Concurrency (`PROPOSED`)

- **Serialization Point:** Every mutating operation (`cancel_scan_job()`, `commit_job_results()` / `finalize_job_attempt()`, `recover_expired_leases()`) **must** lock `scan_jobs` (`WHERE job_id = p_job_id FOR UPDATE`) **before** locking `worker_leases` (**Consistent Lock Order**).
- **Race Outcomes:**
  1. *Cancel wins before commit:* Sets `lifecycle_state = 'CANCELLED'`, `completed_at = clock_timestamp()`, revokes active lease (`RECLAIMED`). Subsequent commit fails `lifecycle_state = 'IN_PROGRESS'` and rolls back.
  2. *Commit wins before cancel:* Sets `COMPLETED`/`FAILED` and `completed_at`; `cancel_scan_job()` sees terminal state and returns `409 Conflict` (no-op; `completed_at` set once).
  3. *Concurrent start:* `FOR UPDATE` serializes them deterministically.
  4. *Worker loses lease while committing:* Fencing (`lease_status = 'ACTIVE'` / `lease_version`) rejects commit.
  5. *Duplicate cancel:* Idempotent return if already `CANCELLED`; `completed_at` untouched.
  6. *Cancel after completion:* Rejected (`409 Conflict`).
  7. *Malicious finding committed before cancel:* `cancel_scan_job()` queries durable `findings` → preserves `verdict = 'MALICIOUS'` alongside `lifecycle_state = 'CANCELLED'`, `completeness = 'PARTIAL'`.
  8. *Temp file in use:* Physical deletion deferred until lease revoked + worker grace/cleanup sweep; `MALICIOUS` files are quarantined, never deleted on cancel.
- **Completeness Agreement with Approved Model:**
  - Pre-scan (`SUBMITTED`..`QUEUED`): `CANCELLED` / `NOT_APPLICABLE` / `UNKNOWN` — aligns with `Knowledge` & `Problem Register` §13.6 guidance.
  - Mid-scan (`IN_PROGRESS`, `RETRY_PENDING` after any stage started): `CANCELLED` / `PARTIAL` / `UNKNOWN` (or `MALICIOUS` if confirmed).

---

## 4. Decisions Requiring Explicit User Input
1. **GAP-01:** Approve Option 1 (single-transaction multi-stage `commit_job_results()`) or Option 2 (`record_stage_result()` + `finalize_job_attempt()`).
2. **Issue #2A:** Approve independent `scan_attempts` / `attempt_id` model.
3. **Issue #2B:** **Select exact V1 default `REQUIRED` vs. `OPTIONAL` engines** (e.g., `ClamAV` + `YARA` required, `XGBoost` optional?).
4. **Issue #2C & #2D:** Approve `cancel_scan_job()` concurrency model and trusted-wrapper + SQL integrity model.

