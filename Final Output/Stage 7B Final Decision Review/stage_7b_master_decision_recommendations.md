# Wryaith — Stage 7B Master Decision Recommendations

**Date:** 29 November 2026  
**Status Rule:** Only Stage 7A (`DEC-XGB` training & V1 integration) and previously approved source/Issue #6A decisions are `APPROVED`. All Stage 7B recommendations remain `PROPOSED`, `UNDECIDED`, `DEFERRED`, or `NEEDS INVESTIGATION` until explicit user approval. Tests remain `NOT EXECUTED`.

---

## Summary of All Decisions Under Review

| Decision ID | Subject | Current Status | Recommended Decision (`PROPOSED`) | Explicit User Approval Required? |
|---|---|---|---|---|
| **DEC-GAP01** | Multi-stage `commit_job_results()` transaction model | `PROPOSED` | **Option 2:** `record_stage_result()` + `finalize_job_attempt()` | **YES** (Option 2 vs. Option 1) |
| **DEC-2A** | Logical attempt identity vs. worker leases | `PROPOSED` | Independent `scan_attempts` / `attempt_id UUID` (`scan_jobs 1:N scan_attempts 1:N worker_leases`) | **YES** |
| **DEC-2B** | Required vs. optional detection engines | `UNDECIDED` | Configurable per-job `stage_policy` snapshot; start with **Profile B** (`ClamAV+YARA` req, `XGBoost` opt) and promote to **Profile A** once XGBoost passes eval & inference benchmarks | **YES** (User must choose Profile A, B, or C) |
| **DEC-XGB** | XGBoost training, eval & V1 integration | **APPROVED** (Training/V1 Integration) / `UNDECIDED` (`REQUIRED` vs `OPTIONAL`) | Implement V1 training/eval/versioned-inference pipeline (`model_versions`, `feature_schema_version`, train/val/test split, precision/recall/FPR/FNR, rollback); keep `REQUIRED` vs `OPTIONAL` separate in `DEC-2B` | **NO** for training/V1 integration (already `APPROVED`); **YES** for dataset provenance & eval thresholds (`NEEDS DECISION`) |
| **DEC-2C** | Cancellation semantics & concurrency | `PROPOSED` | Transactional `cancel_scan_job()` locking `scan_jobs` → `worker_leases` (`NOT_APPLICABLE` pre-scan / `PARTIAL` mid-scan, preserves `MALICIOUS`) | **YES** |
| **DEC-2D** | Pre-`BENIGN` file-integrity verification | `PROPOSED` | Read-only staging + single-open trusted Wryaith wrapper simultaneous SHA-256 + SQL `input_hash` + `outcome='SUCCESS'` gate | **YES** |
| **DEC-CLAM** | ClamAV configuration & archive limits | `PROPOSED` | `StreamMaxLength 105M`, `MaxFileSize 105M`, `AlertExceedsMax yes`, provisional `MaxScanSize 400M`/`250M`, `MaxRecursion 16`, `MaxFiles 10000`, `Limits.Exceeded` → `ERROR`/`PARTIAL` | **YES** |
| **DEC-WIN** | Windows monitoring & privilege model | `PROPOSED` | Keep `LocalService`, defer USN Journal, use `ReadDirectoryChangesW` on local fixed volumes + folder ACLs + startup & overflow reconciliation | **YES** |
| **DEC-P013** | PostgreSQL `search_path` investigation | `DEFERRED` / `NEEDS INVESTIGATION` | Keep `SET search_path` `DEFERRED`; audit extension schema placement (`btree_gist`, `pgcrypto`) and explicit schema qualification (`public.<table>`, `pg_catalog.`) in PG 16 | **NO** (Keep `DEFERRED` until PG 16 audit) |
| **DEC-PGSQL / DEC-REM** | Runtime validation (`PG-01..11`, ClamAV, Win11) | `NOT EXECUTED` | Execute full PG 16 suite as `wryaith_app_user` (plus `wryaith_maint`), live `clamd 1.5`, and Win11 `LocalService` tests before production readiness | **YES** (Execution Gate) |

Detailed 13-field decision packages are provided in the companion Stage 7B documents.

