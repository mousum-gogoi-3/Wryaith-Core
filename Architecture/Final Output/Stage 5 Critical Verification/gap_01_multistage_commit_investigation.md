# Wryaith — GAP-01 Investigation: Multi-Stage `commit_job_results()` & Premature Lease Release

**Date:** 29 November 2026  
**Status:** **CONFIRMED DEFECT** (Static SQL Verification) / **PROPOSED** Fix (`NOT EXECUTED`)  
**Source Evidence:** `Previous architecture files.md` §10.1 (`claim_worker_leases()` lines 984–1067; `commit_job_results()` lines 1099–1489); `Final Output/architecture.md` §14.3

> **Evidence Labels Used:** **Verified Fact** (observed directly in SQL/docs) | **Approved Decision** (Issue #2/#6A) | **Proposed Recommendation** (awaiting user approval) | **Test Not Executed** (PostgreSQL 16 unavailable).

---

## 1. Confirmation of GAP-01 & Exact Defective Logic

**GAP-01 IS CONFIRMED.** Inspecting `commit_job_results()` (`Previous architecture files.md` lines 1099–1489) proves the following exact control flow (**Verified Fact**):

1. **Lease Acquisition (`claim_worker_leases()` lines 1009–1064):** Worker acquires ownership via `FOR UPDATE SKIP LOCKED`, `scan_jobs.lifecycle_state` becomes `'IN_PROGRESS'`, and one `'ACTIVE'` row is inserted into `worker_leases` with `lease_version = nextval('lease_version_seq')`.
2. **Single-Stage Recording (`commit_job_results()` lines 1105–1108, 1364–1401):** `commit_job_results()` accepts a **single** `p_scanner_engine text`, `p_stage_order integer`, `p_results_data jsonb`, and `p_findings jsonb`. It inserts **one** row into `scanner_stage_results` and inserts `p_findings` into `findings`.
3. **Stage Counting (lines 1414–1419):** Counts `v_completed_stages` and `v_failed_stages` from `scanner_stage_results WHERE job_id = p_job_id` (using hardcoded `v_required_stages := 1` at line 1117).
4. **Immediate Job Finalization (lines 1428–1466):** Immediately transitions `scan_jobs.lifecycle_state` to `'COMPLETED'` or `'FAILED'`, sets `completeness` (`'COMPLETE'`/`'PARTIAL'`), sets `verdict` (`'MALICIOUS'`/`'UNKNOWN'`/`'BENIGN'`), and sets `completed_at = v_current_time`.
5. **Immediate Lease Release (lines 1469–1483):** Immediately updates `worker_leases SET lease_status = 'RELEASED'` and enforces `v_affected_rows = 1`.
6. **Return:** Function returns `void` after **one** stage commit—**not** after the entire attempt completes.

### Exact Failure Trigger when `v_required_stages > 1`
If `v_required_stages = 2` (e.g., ClamAV + YARA):
- When Stage 1 commits successfully (`v_completed_stages = 1 < 2`, `v_failed_stages = 0`), `commit_job_results()` hits `ELSIF v_completed_stages < v_required_stages` (line 1439):
  - **Lifecycle:** Prematurely set to `'FAILED'` (`completed_at = v_current_time`).
  - **Completeness:** Prematurely set to `'PARTIAL'`.
  - **Verdict:** Set to `'UNKNOWN'` (or `'MALICIOUS'` if Stage 1 had `HIGH`/`CRITICAL`).
  - **Lease:** Immediately set to `'RELEASED'`.
- When Stage 2 subsequently attempts to call `commit_job_results()`, Step 1 (`WHERE j.job_id = p_job_id AND j.lifecycle_state = 'IN_PROGRESS'`, line 1302) **fails with `NOT FOUND` (`invalid_state`)**, and Step 2 (`lease_status = 'ACTIVE'`) also fails! Stage 2 can **never** execute or commit under valid ownership.

---

## 2. Concurrency & Failure Scenarios (A–J)

| Scenario | Behavior Under Current SQL | Behavior Under Recommended Model (`PROPOSED`) |
|---|---|---|
| **A. Two required stages complete sequentially** | Stage 1 fails job (`v_completed_stages=1<2`) & releases lease; Stage 2 rejected. | Both stages commit within attempt; `COMPLETED`, `COMPLETE`, `BENIGN`/`MALICIOUS`; lease released once at end. |
| **B. Two required stages finish concurrently** | Second caller fails `IN_PROGRESS` / `ACTIVE` lease check. | Both stage results are serialized in one atomic attempt-commit (Option 1) or staged before `finalize_job_attempt()` (Option 2). |
| **C. Stage 1 commits, then worker crashes** | If lease already released on Stage 1, `recover_expired_leases()` never recovers job—permanently stuck `FAILED`! | Lease remains `ACTIVE` until attempt finalizes; crash causes lease expiry → `recover_expired_leases()` → `RETRY_PENDING`. |
| **D. Stage 1 commits and releases lease prematurely** | Exact GAP-01 defect; job orphaned in `FAILED` with no active lease. | Eliminated—lease is never released until attempt finalization. |
| **E. Second worker acquires job after first lease released** | Impossible unless recovered; `unique_active_lease_idx` blocks duplicate `ACTIVE` leases. | Only possible after `recover_expired_leases()` marks old lease `RECLAIMED` and moves job to `RETRY_PENDING`. |
| **F. Old worker commits after losing ownership** | Rejected by `lease_status = 'ACTIVE'` + `lease_version` check (rolls back). | Same fencing preserved (`lease_version`, `worker_id`, `lease_status = 'ACTIVE'`, `lease_expiry > v_current_time`). |
| **G. Stage result submitted twice** | Second call fails because lease was released; if before release, duplicate `scanner_stage_results` row created! | Enforced idempotency via `UNIQUE (attempt_id, scanner_engine, stage_order)` (or `execution_id`) + `ON CONFLICT DO NOTHING` / rejection. |
| **H. Required stage fails while another succeeds** | If failing stage commits first, job fails prematurely; succeeding stage blocked. | Both stage results recorded; `finalize` sees `FAILED` required stage → `FAILED`, `PARTIAL`, `UNKNOWN`. |
| **I. Malicious finding committed before another required stage fails** | Stage 1 sets `MALICIOUS`, but releases lease so Stage 2 never records its failure! | Stage 1 `findings` + Stage 2 `FAILED` both recorded; `FAILED`, `PARTIAL`, **`MALICIOUS`** preserved (**Approved Invariant**). |
| **J. Stage-level retry occurs** | Not supported; `scanner_stage_results` has no `attempt_id` and lease is already `RELEASED`. | Handled cleanly via `attempt_id` (new attempt or in-attempt stage retry per #2A). |

---

## 3. Recommended Transactional Model (**PROPOSED**)

Compare the two cleanest ways to fix GAP-01 while preserving **all** Issue #6A rules (`IN_PROGRESS` check, `SECURITY INVOKER` default, exact-1-row lease release, `provenance.emitted_at` TZ, Structure B, `p_findings` array):

1. **Option 1 (Simplest Atomic Model — Recommended for V1): Single-Transaction Multi-Stage Attempt Commit**
   - Worker executes all applicable stages for the attempt, holding its `ACTIVE` lease (with heartbeats).
   - `commit_job_results()` accepts `p_stage_results jsonb` (a JSONB array of Structure A envelopes, each carrying its own `findings` array) OR `p_results_data` + `p_findings` per stage, validates **every** Structure A & B payload, inserts **all** `scanner_stage_results` and `findings` rows tagged with `attempt_id`, evaluates `completeness` across the attempt's stages against `scan_jobs.stage_policy`, evaluates `verdict` (`MALICIOUS` across all attempts takes precedence), updates `scan_jobs` (`COMPLETED`/`FAILED`, `completed_at`), and releases the **single** `ACTIVE` lease (`ROW_COUNT = 1`).
   - *Trade-off:* If the worker crashes after Stage 1 (before calling `commit_job_results()`), Stage 1's in-memory result is lost and re-run on retry; however, it requires **zero** intermediate job states and **zero** risk of orphaned `IN_PROGRESS` stage rows without a finalizer.
2. **Option 2 (Incremental Persistence): `record_stage_result()` + `finalize_job_attempt()`**
   - `record_stage_result()` validates `IN_PROGRESS` + `ACTIVE` lease (without releasing the lease or updating `scan_jobs` terminal state), persisting one stage + its findings immediately.
   - `finalize_job_attempt()` runs after all stages finish, evaluates completeness/verdict, updates `scan_jobs`, and releases the lease (`ROW_COUNT = 1`).
   - *Advantage:* Preserves Stage 1 `MALICIOUS` findings in DB even if the worker crashes during Stage 2!
   - *Trade-off:* Slightly more API surface (2 functions instead of 1).

**Recommendation (`PROPOSED`):** **Option 2 (`record_stage_result()` + `finalize_job_attempt()`)** is safer for long-running 100 MiB scans because confirmed `MALICIOUS` evidence from Stage 1 is durably persisted immediately before Stage 2 runs, while **Option 1** is simpler if all stages run quickly in one worker pass. Both completely eliminate GAP-01.

**Required Tests (`NOT EXECUTED`):** `GAP-01` (2+ required stages sequential/concurrent), crash after Stage 1, duplicate stage submission, and `MALICIOUS` + subsequent stage failure.

