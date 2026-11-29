# Wryaith — Stage 4 Independent Review Completion Report

**Date:** 29 November 2026  
**Review Mode:** Read-Only Independent Peer Review (`architecture.md`, original sources, Stage 1, Stage 2, and Stage 3 files untouched)  
**Tests Executed:** **0** (`NOT EXECUTED` — PostgreSQL 16 and Docker unavailable)  
**Any Decision Marked `APPROVED`?:** **No**

---

## 1. Source Files Successfully Reviewed (14 / 14 — 0 Missing)
- **Original Sources (4):** `Knowledge\All knowledge and decision records.md`, `Problem Register\Wryaith_Problem_Register_FINAL.md`, `Previous Architecture\Previous architecture files.md`, `PRD\prd.md`
- **Current Architecture & Stage 1 (3):** `Final Output\architecture.md`, `Final Output\architecture_audit_report.md`, `Final Output\architecture_decision_traceability.md`
- **Stage 2 (4 + backup):** `independent_technical_audit.md`, `problem_register_reconciliation.md`, `architecture_correction_log.md`, `final_approval_readiness.md`
- **Stage 3 (6):** `issue_2_decision_recommendations.md`, `clamav_configuration_resolution.md`, `windows_privilege_resolution.md`, `postgresql_16_validation_plan.md`, `remaining_problem_dependencies.md`, `stage_3_completion_report.md`

## 2. Reviews Completed & Recommendations Changed
- **Rejected:**
  1. Stage 3 `#2A` shortcut coupling `attempt_id` to `worker_leases.lease_id` (`#2A-1`).
  2. Relying solely on scanner-reported `provenance.input_hash` without trusted wrapper streaming (`#2D`).
- **Revised:**
  1. `#2A-2`: Independent `attempt_id UUID` + discovered critical multi-stage `commit_job_results()` lease-release defect (`GAP-01`).
  2. `#2B`: Clarified `REQUIRED` `SKIPPED`/`UNAVAILABLE` never counts as `COMPLETED` and retries retain the original snapshot.
  3. `#2C`: Added `scan_jobs` → `worker_leases` lock-order race handling, cooperative OS process cancel caveat, and quarantine-safe cleanup.
  4. `#2D`: Combined read-only staging + single-open trusted Wryaith wrapper simultaneous SHA-256 + SQL check.
  5. **ClamAV:** Revised `MaxFileSize` to `105M`, `MaxScanSize` to `250M` (benchmarked), added mandatory **`AlertExceedsMax yes`** + `Heuristics.Limits.Exceeded` → `ERROR`/`PARTIAL` rule, and bounded `MaxRecursion`/`MaxFiles`.
  6. **PG 16 Test Plan:** Added `GAP-01` through `GAP-06` and full test preconditions/failure/cleanup specs.
- **Confirmed (with explicit mitigations):**
  - Windows `LocalService` + `ReadDirectoryChangesW` (deferring USN Journal), adding startup + `ERROR_NOTIFY_ENUM_DIR` reconciliation sweeps, folder read ACLs, and local-fixed-volume scope.

## 3. New Architectural Risks Discovered
1. **Multi-Stage `commit_job_results()` Premature Lease Release (`GAP-01`):** Current SQL signature commits one engine and immediately releases the lease, breaking any job with `v_required_stages > 1`.
2. **Silent Archive Truncation under `AlertExceedsMax no`:** ClamAV's default `AlertExceedsMax no` can return `OK` on a partially scanned archive that hits `MaxScanSize`/`MaxRecursion`.
3. **`ReadDirectoryChangesW` Silent Event Drops:** Buffer overflows (`ERROR_NOTIFY_ENUM_DIR`) and service restarts lose events without reconciliation scans.

## 4. Files Created (`D:\Wryaith New\Final Output\Stage 4 Independent Review\`)
- [issue_2_independent_review.md](file:///D:/Wryaith%20New/Final%20Output/Stage%204%20Independent%20Review/issue_2_independent_review.md)
- [clamav_independent_review.md](file:///D:/Wryaith%20New/Final%20Output/Stage%204%20Independent%20Review/clamav_independent_review.md)
- [windows_security_independent_review.md](file:///D:/Wryaith%20New/Final%20Output/Stage%204%20Independent%20Review/windows_security_independent_review.md)
- [postgresql_test_plan_review.md](file:///D:/Wryaith%20New/Final%20Output/Stage%204%20Independent%20Review/postgresql_test_plan_review.md)
- [stage_4_decision_matrix.md](file:///D:/Wryaith%20New/Final%20Output/Stage%204%20Independent%20Review/stage_4_decision_matrix.md)
- [stage_4_completion_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%204%20Independent%20Review/stage_4_completion_report.md)

## 5. Integrity Confirmation & Readiness
- **`architecture.md` modified?:** **No** (LastWriteTime unchanged).
- **Original sources & Stage 1–3 docs modified?:** **No**.
- **Mature for explicit user approval?** Revised Stage 4 `PROPOSED` decisions (`#2A-2`, `#2B`, `#2C`, `#2D`, ClamAV `105M`/`AlertExceedsMax yes`, Windows `LocalService` + `ReadDirectoryChangesW` + reconciliation) are ready for user decision, **after which** `architecture.md` can be updated and PostgreSQL 16 / ClamAV runtime validation executed.
