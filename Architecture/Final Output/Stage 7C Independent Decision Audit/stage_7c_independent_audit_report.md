# Wryaith — Stage 7C Independent Architectural Decision Audit Report

**Date:** 29 November 2026  
**Audit Scope:** Independent critical audit of all 9 Stage 7B documents against Stage 6, Stage 7A, Stage 4/5, Problem Register, and Previous Architecture.  
**Execution Status:** Documentation-only audit (`NOT EXECUTED`; `architecture.md` and all Stage 1–7B/source files untouched).

---

## 1. Audit of Approved XGBoost Direction & `DEC-2B`

- **Preservation Check:** Stage 7B accurately preserves XGBoost training, evaluation pipeline, and V1 integration as **`APPROVED`**, while keeping XGBoost's `REQUIRED` vs. `OPTIONAL` status, dataset acceptance criteria, and performance thresholds **`UNDECIDED`** (`NEEDS DECISION`).
- **Profile B Compatibility Check:** Profile B (`ClamAV + YARA` `REQUIRED`, `XGBoost` `OPTIONAL`) **is compatible** with running XGBoost inference during V1 scans **only if** `OPTIONAL` is explicitly defined as *"scheduled and executed on every eligible V1 scan when healthy, with graceful degradation if XGBoost fails/times out"*—not *"skipped by default"*. Stage 7B lacked this explicit distinction (**`GAP-7C-01`**).

---

## 2. Audit of `DEC-GAP01` (Option 2: `record_stage_result()` + `finalize_job_attempt()`)

- **Confirmed Strengths:** Immediately persists Stage 1 `MALICIOUS` findings before Stage 2 runs; preserves `lease_version` + `worker_id` fencing and exact-1-row lease release in `finalize_job_attempt()`.
- **Missing SQL-Level Invariants Found:**
  1. **`GAP-7C-02` (Abandoned Attempt Closure):** If a worker commits Stage 1 via `record_stage_result()` and crashes before `finalize_job_attempt()`, `recover_expired_leases()` moves `scan_jobs` to `RETRY_PENDING`, leaving `scan_attempts` row 1 open unless `recover_expired_leases()` explicitly transitions the abandoned attempt (`status = 'ABANDONED'`/`'EXPIRED'`, `ended_at = v_current_time`).
  2. **`GAP-7C-03` (Attempt Ownership & Lock Order + `evidence_id` PK):** `record_stage_result()` and `finalize_job_attempt()` must both assert `p_attempt_id = worker_leases.attempt_id` and lock `scan_jobs` → `scan_attempts` → `worker_leases` in fixed order. Also, `findings.finding_id` (`evidence_id`) is a `PRIMARY KEY`—retries must generate fresh `evidence_id` UUIDs per attempt so Attempt 2 does not collide with Attempt 1 (`23505`).

---

## 3. Audit of Issue `#2A–#2D`

- **`#2A` (Attempt Isolation):** Sound once `GAP-7C-02` and `GAP-7C-03` are added; preserves `MALICIOUS` across attempts and isolates `completeness` to current `attempt_id`.
- **`#2B` (Required/Optional Policy):** Sound once `OPTIONAL` (invoked by default in V1) vs. `DISABLED` is distinguished (`GAP-7C-01`).
- **`#2C` (Cancellation):** Race serialization (`scan_jobs` → `worker_leases`) is sound, **except** Stage 7B omitted `upload_sessions` locking/cancellation when cancelling in `SUBMITTED`/`UPLOADING` (`GAP-7C-04`).
- **`#2D` (File Integrity):** Read-only staging + trusted wrapper streaming + SQL `input_hash` + `outcome = 'SUCCESS'` is sound for `clamd` (`zINSTREAM`), **but** Stage 7B did not address how `pyYARA` reads 100 MiB files without either passing a raw path (reopen risk) or loading 100 MiB into RAM (`yara.match(data=...)`) (`GAP-7C-05`).

---

## 4. Audit of ClamAV, Windows Monitoring & PostgreSQL Readiness

- **ClamAV (`DEC-CLAM`):** Verified facts (`M` = MiB, `StreamMaxLength 105M`, `MaxFileSize 105M`, `AlertExceedsMax yes`) are cleanly separated from benchmark-dependent settings (`MaxScanSize 400M/250M`, `MaxRecursion 16`, `MaxFiles 10000`, `MaxThreads 10`, `MaxQueue 50`). Not production-validated (`NOT EXECUTED`).
- **Windows (`DEC-WIN`):** `LocalService` + `ReadDirectoryChangesW` + startup/overflow reconciliation is defensible for V1. **Additional gap (`GAP-7C-06`):** An open `ReadDirectoryChangesW` handle on a watched folder prevents the user from deleting/renaming that folder until closed; agent must handle `ERROR_ACCESS_DENIED` / folder removal gracefully.
- **PostgreSQL (`DEC-P013` & `DEC-PGSQL`):** `search_path` kept `DEFERRED` pending PG 16 schema/extension audit; all 8 RLS tables (`wryaith_app_user` + `wryaith_maint`), `SECURITY INVOKER`, `SET LOCAL`, composite FKs, and `PG-01..11` remain **`NOT EXECUTED`**.

