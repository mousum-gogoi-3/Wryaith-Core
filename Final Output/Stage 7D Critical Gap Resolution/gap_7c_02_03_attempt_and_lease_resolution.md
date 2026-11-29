# Wryaith — `GAP-7C-02` & `GAP-7C-03` Resolution: Attempts, Leases & Fencing

**Date:** 29 November 2026  
**Status:** **`PROPOSED`** (`NOT IMPLEMENTED`, `NOT EXECUTED`)

---

## 1. `GAP-7C-02` — Closing Abandoned Attempts in `recover_expired_leases()`

1. **Detect Expired Lease:** Lock `scan_jobs` (`FOR UPDATE OF j SKIP LOCKED`), then `scan_attempts`, then `worker_leases` where `lifecycle_state = 'IN_PROGRESS'`, `lease_status = 'ACTIVE'`, `lease_expiry < v_current_time` (captured via `clock_timestamp()` after lock acquisition).
2. **Fence Expired Worker:** Mark `worker_leases.lease_status = 'RECLAIMED'`, `lease_expiry = v_current_time`.
3. **Close Associated Attempt:** Update `scan_attempts SET status = 'ABANDONED', ended_at = v_current_time WHERE attempt_id = v_attempt_id AND status = 'IN_PROGRESS'`.
4. **Preserve History:** Existing `scanner_stage_results` and `findings` for that `attempt_id` remain untouched in PostgreSQL for audit and `MALICIOUS` preservation.
5. **Retry / Exhaustion:** If `retry_count < LEAST(p_max_retries, max_retries)`, transition `scan_jobs` to `RETRY_PENDING` (`retry_count + 1`, `completed_at = NULL`); otherwise `FAILED` (`PARTIAL`, `UNKNOWN` or `MALICIOUS` if confirmed findings exist, `completed_at = v_current_time`).
6. **New Attempt Creation:** A new `scan_attempts` row is created **only** when a worker claims `QUEUED` or `RETRY_PENDING` via `claim_worker_leases()`.
7. **Idempotency & Races:** Re-checking `lifecycle_state = 'IN_PROGRESS'`, `lease_status = 'ACTIVE'`, and `lease_expiry < v_current_time` after locking prevents double-recovery if a worker renewed or committed concurrently.

---

## 2. `GAP-7C-03` — Attempt Fencing, Lock Order & `finding_id` Uniqueness

1. **Attempt Ownership Predicate:** Both `record_stage_result()` and `finalize_job_attempt()` **must** verify `p_attempt_id = v_lease_attempt_id` (from the locked `ACTIVE` `worker_leases` row) and `v_attempt_status = 'IN_PROGRESS'`. A stale worker cannot write to an `'ABANDONED'` attempt.
2. **Consistent 3-Table Lock Order:** Every mutating PL/pgSQL function (`record_stage_result()`, `finalize_job_attempt()`, `recover_expired_leases()`, `cancel_scan_job()`) **must** acquire row locks in exact order:
   `scan_jobs` → `scan_attempts` → `worker_leases` (`FOR UPDATE`).
3. **Lease Expiry & Heartbeat Races:** Heartbeat renewal (`UPDATE worker_leases SET lease_expiry = ... WHERE lease_id = ... AND worker_id = ... AND lease_version = ... AND lease_status = 'ACTIVE' AND lease_expiry > clock_timestamp()`) must fail cleanly (`0` rows) if already `RECLAIMED` or expired. Inside `record_stage_result()` and `finalize_job_attempt()`, `v_current_time := clock_timestamp()` is captured *after* acquiring locks and checked against `v_lease_expiry > v_current_time`.
4. **`findings.finding_id` (`evidence_id`) Uniqueness Across Retries:** Because `finding_id` is `PRIMARY KEY`, workers **must** generate fresh `evidence_id` UUIDs per `(attempt_id, execution_id)`—never deterministic hashes that collide across Attempt 1 and Attempt 2. Historical findings from Attempt 1 remain intact without overwriting.
5. **Exact-Once Lease Release:** `finalize_job_attempt()` releases the lease with `WHERE lease_id = p_lease_id AND attempt_id = p_attempt_id AND lease_version = p_lease_version AND lease_status = 'ACTIVE'` and asserts `GET DIAGNOSTICS v_affected_rows = ROW_COUNT; IF v_affected_rows != 1 THEN RAISE EXCEPTION`.

