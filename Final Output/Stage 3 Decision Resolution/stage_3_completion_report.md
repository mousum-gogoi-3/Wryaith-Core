# Wryaith — Stage 3 Completion Report

**Date:** 29 November 2026  
**Stage:** Stage 3 — Decision Resolution & PostgreSQL 16 Validation Preparation  
**Architecture Modified?:** **No** (`Final Output/architecture.md` was NOT edited during Stage 3 per Section 11 policy)  
**Any Approved Decision Changed?:** **No**  
**PostgreSQL 16 Available?:** **No** (`psql` not installed; Docker daemon not running)  
**Tests Actually Executed:** **0** (`NOT EXECUTED`)

---

## 1. Documents Reviewed
- Current Architecture: [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md)
- Stage 1 Reports: [architecture_audit_report.md](file:///D:/Wryaith%20New/Final%20Output/architecture_audit_report.md), [architecture_decision_traceability.md](file:///D:/Wryaith%20New/Final%20Output/architecture_decision_traceability.md)
- Stage 2 Reports: [independent_technical_audit.md](file:///D:/Wryaith%20New/Final%20Output/Second%20Stage%20Audit/independent_technical_audit.md), [problem_register_reconciliation.md](file:///D:/Wryaith%20New/Final%20Output/Second%20Stage%20Audit/problem_register_reconciliation.md), [architecture_correction_log.md](file:///D:/Wryaith%20New/Final%20Output/Second%20Stage%20Audit/architecture_correction_log.md), [final_approval_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Second%20Stage%20Audit/final_approval_readiness.md)
- Original Sources: [All knowledge and decision records.md](file:///D:/Wryaith%20New/Knowledge/All%20knowledge%20and%20decision%20records.md), [Wryaith_Problem_Register_FINAL.md](file:///D:/Wryaith%20New/Problem%20Register/Wryaith_Problem_Register_FINAL.md), [prd.md](file:///D:/Wryaith%20New/PRD/prd.md), [Previous architecture files.md](file:///D:/Wryaith%20New/Previous%20Architecture/Previous%20architecture%20files.md)

## 2. Decisions Investigated & Recommendations Made (`PROPOSED` Only)
1. **Issue #2A (Retry Attempt Isolation):** Recommended `attempt_id UUID` tied to `worker_leases.lease_id` + `attempt_number`, isolating `completeness` to the current attempt while preserving `MALICIOUS` findings across attempts.
2. **Issue #2B (Required vs. Optional Stages):** Recommended per-job snapshotted `REQUIRED` vs. `OPTIONAL` stage policy + `'SKIPPED'`/`'UNAVAILABLE'` stage statuses, replacing hardcoded `v_required_stages := 1`.
3. **Issue #2C (Cancellation Completeness):** Recommended transactional `cancel_scan_job()` revoking active leases, setting `completed_at`, setting `NOT_APPLICABLE` (pre-scan) or `PARTIAL` (mid-scan), and preserving confirmed `MALICIOUS` verdicts.
4. **Issue #2D (Pre-`BENIGN` File Integrity):** Recommended two-point SHA-256 verification (ingestion `file_hash` + `commit_job_results()` verifying every `REQUIRED` stage's `provenance.input_hash == scan_jobs.file_hash` before `BENIGN`).
5. **ClamAV `50M` vs. `100 MB` (`NEW-10`):** Recommended keeping the approved 100 MiB V1 policy and configuring `StreamMaxLength >= 105M` (`MaxScanSize >= 150M`, `MaxFileSize >= 100M`), with strict `ERROR`/`TIMEOUT` mapping.
6. **Windows `LocalService` vs. USN Journal (`NEW-11`):** Recommended keeping `LocalService` (Option A), deferring USN Journal, and using `ReadDirectoryChangesW` for V1 watched-directory monitoring.

## 3. Remaining Blockers & Readiness
- **Readiness:** **NOT READY FOR FINAL ARCHITECTURE APPROVAL** until:
  1. User reviews and explicitly approves the `PROPOSED` Issue #2A–#2D, ClamAV, and Windows privilege recommendations.
  2. Approved decisions and `PROPOSED` SQL fixes are incorporated into `architecture.md`.
  3. PostgreSQL 16 validation (`DDL-01..04`, `RLS-01..07`, `FN-01..06`, Outcome Scenarios `1..10`) and ClamAV `100 MiB` tests are actually executed.

## 4. Files Generated in `D:\Wryaith New\Final Output\Stage 3 Decision Resolution\`
- [issue_2_decision_recommendations.md](file:///D:/Wryaith%20New/Final%20Output/Stage%203%20Decision%20Resolution/issue_2_decision_recommendations.md)
- [clamav_configuration_resolution.md](file:///D:/Wryaith%20New/Final%20Output/Stage%203%20Decision%20Resolution/clamav_configuration_resolution.md)
- [windows_privilege_resolution.md](file:///D:/Wryaith%20New/Final%20Output/Stage%203%20Decision%20Resolution/windows_privilege_resolution.md)
- [postgresql_16_validation_plan.md](file:///D:/Wryaith%20New/Final%20Output/Stage%203%20Decision%20Resolution/postgresql_16_validation_plan.md)
- [remaining_problem_dependencies.md](file:///D:/Wryaith%20New/Final%20Output/Stage%203%20Decision%20Resolution/remaining_problem_dependencies.md)
- [stage_3_completion_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%203%20Decision%20Resolution/stage_3_completion_report.md)
