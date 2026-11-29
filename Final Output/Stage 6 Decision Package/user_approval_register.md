# Wryaith — User Approval Register

**Date:** 29 November 2026  
**Instructions:** Review and approve/reject each decision **individually** (do not approve as a single unexamined bundle). Group 1 decisions are independent; Group 2 decisions depend on earlier choices as noted.

---

## Group 1 — Independent Decisions (Can Be Approved Independently)

| Decision ID | Recommended Choice | Alternatives | Consequences | Simple Approval or Extra Input? |
|---|---|---|---|---|
| **DEC-2A** | Independent `scan_attempts` / `attempt_id UUID` decoupled from `worker_leases.lease_id` | `attempt_id = lease_id` (`REJECTED`) | Isolates stage `completeness` per attempt; preserves `MALICIOUS` across attempts; enables `DEC-GAP01` | **Simple Approval** |
| **DEC-2C** | Transactional `cancel_scan_job()` locking `scan_jobs` → `worker_leases` (`NOT_APPLICABLE` pre-scan / `PARTIAL` mid-scan, preserves `MALICIOUS`) | Soft-cancel flag only | Prevents cancel/commit races; sets `completed_at` once; requires cooperative worker cancel | **Simple Approval** |
| **DEC-2D** | Read-only staging + single-open trusted Wryaith wrapper simultaneous SHA-256 + SQL `input_hash` + `outcome='SUCCESS'` gate | Trust scanner hash (`REJECTED`); post-scan disk re-hash only | Ties `BENIGN` to exact bytes + complete scan; residual Windows `FILE_SHARE_WRITE` endpoint TOCTOU caveat | **Simple Approval** |
| **DEC-CLAM** | `StreamMaxLength 105M`, `MaxFileSize 105M`, `AlertExceedsMax yes`, provisional `MaxScanSize 400M`/`250M`, `Limits.Exceeded` → `ERROR`/`PARTIAL` | Reduce app limit to 50M (violates approved 100 MiB policy) | Supports full `100 MiB` V1 policy; eliminates silent archive truncation under `AlertExceedsMax no` | **Simple Approval** (benchmark `MaxScanSize` later) |
| **DEC-WIN** | Keep `LocalService`, defer USN Journal, use `ReadDirectoryChangesW` on local fixed volumes + folder ACLs + startup/overflow reconciliation | `LocalSystem` (`REJECTED`); separate helper service | Preserves least privilege; **cannot** guarantee transient offline/overflow event history | **Simple Approval** |
| **DEC-P013** | Keep `search_path` `DEFERRED` until schema/role/extension audit in PG 16 | Blindly add `SET search_path = public` | Prevents broken `btree_gist`/`pgcrypto` resolution | **Keep `DEFERRED`** (no action needed yet) |
| **DEC-XGB** | **APPROVED:** Train XGBoost, build V1 training/eval pipeline & integrate into V1 (`"train"`). **UNDECIDED:** `REQUIRED` vs `OPTIONAL` stage status (`DEC-2B`) | Defer training (`REJECTED` by user) | Requires dataset provenance, `feature_schema_version` compatibility, train/val/test split, precision/recall/FPR/FNR eval, `model_versions` activation/rollback, CPU/RAM/latency limits, and separating ML `raw_score` from confirmed `MALICIOUS` | **Training/V1 Integration: `APPROVED`**. **Scan-Stage Requirement: `UNDECIDED`** (choose in `DEC-2B` below); eval thresholds & dataset provenance: **`NEEDS DECISION`** |

---

## Group 2 — Dependent Decisions (Depend on `DEC-2A` / User Choice)

| Decision ID | Depends On | Recommended Choice | Alternatives | Consequences | Simple Approval or Extra Input? |
|---|---|---|---|---|---|
| **DEC-2B** | `DEC-2A` | Hybrid immutable versioned `stage_policy` snapshot on `scan_jobs` + `SKIPPED`/`UNAVAILABLE` blocking `BENIGN` on `REQUIRED` stages | Global mutable list; inline-only | Retries inherit original snapshot; **cannot finalize without V1 `REQUIRED` engine list** | **Extra User Input Required:** Choose **Profile A** (`ClamAV+YARA+XGBoost` req), **Profile B** (`ClamAV+YARA` req, `XGBoost` opt), or **Profile C** (`ClamAV` req) |
| **DEC-GAP01** | `DEC-2A`, `DEC-2B` | **Option 2:** `record_stage_result()` + `finalize_job_attempt()` | **Option 1:** Single batched multi-stage `commit_job_results()` | Option 2 persists Stage 1 `MALICIOUS` immediately before Stage 2 runs; Option 1 is 1 SQL function | **User Choice Required:** **Option 2** (recommended) or **Option 1** |
| **DEC-PGSQL** | `DEC-GAP01`, `DEC-2A..2D` | Apply DDL/PLpgSQL fixes (`NEW-01..07`) & execute `PG-01..11` on isolated PG 16 as `wryaith_app_user` | Superuser-only tests (`REJECTED`) | Required gate before final architecture sign-off | **Execution Gate** (requires PG 16 environment) |

