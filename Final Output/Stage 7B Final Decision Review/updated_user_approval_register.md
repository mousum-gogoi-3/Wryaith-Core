# Wryaith — Updated User Approval Register (Stage 7B)

**Date:** 29 November 2026  
**Instructions:** Review each item **individually**. `DEC-XGB` (training & V1 integration) is already **`APPROVED`** (Stage 7A). All `PROPOSED` / `UNDECIDED` items require your explicit choice before `architecture.md` is updated.

| Decision ID | Subject | Current Status | Recommended Choice | Alternatives | Extra User Input Required? |
|---|---|---|---|---|---|
| **DEC-XGB** | XGBoost training & V1 integration | **APPROVED** (Stage 7A) | Implement V1 training/eval/versioned-inference pipeline | N/A | **NO** for training/integration; **YES** later for dataset provenance & metric thresholds (`NEEDS DECISION`) |
| **DEC-2A** | Logical attempt identity | **PROPOSED** | Independent `scan_attempts` / `attempt_id UUID` | `attempt_id = lease_id` (`REJECTED`) | **Simple Approval** |
| **DEC-2B** | Required vs. optional engines | **UNDECIDED** | Hybrid `stage_policy` snapshot; start with **Profile B** (`ClamAV+YARA` req, `XGBoost` opt), promote to **Profile A** after XGBoost eval & benchmarks | **Profile A** (all 3 req), **Profile B**, **Profile C** | **YES — Choose Profile A, B, or C** |
| **DEC-GAP01** | Multi-stage commit model | **PROPOSED** | **Option 2:** `record_stage_result()` + `finalize_job_attempt()` | **Option 1:** Batched `commit_job_results()` | **YES — Choose Option 2 or Option 1** |
| **DEC-2C** | Cancellation & concurrency | **PROPOSED** | Transactional `cancel_scan_job()` (`scan_jobs` → `worker_leases`) | Soft-cancel flag | **Simple Approval** |
| **DEC-2D** | Pre-`BENIGN` file integrity | **PROPOSED** | Read-only staging + single-open trusted wrapper + SQL `input_hash` + `outcome='SUCCESS'` | SQL-only (`REJECTED`) | **Simple Approval** |
| **DEC-CLAM** | ClamAV configuration | **PROPOSED** | `StreamMaxLength 105M`, `MaxFileSize 105M`, `AlertExceedsMax yes`, provisional `MaxScanSize 400M`/`250M` | Lower app limit to 50M (`REJECTED`) | **Simple Approval** |
| **DEC-WIN** | Windows monitoring & privilege | **PROPOSED** | `LocalService` + `ReadDirectoryChangesW` + folder ACLs + startup/overflow reconciliation | `LocalSystem` (`REJECTED`) | **Simple Approval** |
| **DEC-P013** | PostgreSQL `search_path` | **DEFERRED** / **NEEDS INVESTIGATION** | Keep `DEFERRED` until PG 16 schema audit | Blind `SET search_path` (`REJECTED`) | **NO** (keep `DEFERRED`) |
| **DEC-PGSQL / DEC-REM** | Runtime validation gate | **NOT EXECUTED** | Execute `PG-01..11`, ClamAV 100 MiB, Win11 `LocalService` tests | N/A | **Simple Approval** (as mandatory gate) |

