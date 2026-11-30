# Wryaith — Stage 7C Completion Report

**Date:** 29 November 2026  
**Stage:** Stage 7C — Independent Architectural Decision Audit  
**Architecture Modified?:** **No** (`architecture.md` SHA-256 `8383712B46503148E0A5503DFAAC88B37408C601372FE46B8EF90E93BC70063C`, LastWriteTime `2026-11-29 18:48:07` unchanged)  
**Original Sources & Stage 1–7B Docs Modified?:** **No**  
**Tests Executed:** **0** (`NOT EXECUTED`)

---

## 1. Audit Summary
- **All 9 Stage 7B documents, Stage 6, Stage 7A, Stage 4/5, Problem Register, and Previous Architecture** were audited.
- **XGBoost Direction Verified:** Training, evaluation pipeline, and V1 integration remain **`APPROVED`**; `REQUIRED` vs. `OPTIONAL`, dataset acceptance criteria, and metric thresholds remain **`UNDECIDED`** / **`NEEDS DECISION`**.
- **6 Critical Implementation-Level Gaps Found (`GAP-7C-01` through `GAP-7C-06`):**
  1. `GAP-7C-01`: Must distinguish `OPTIONAL` (invoked by default in V1, graceful degradation) from `DISABLED` so Profile B never skips approved V1 XGBoost inference.
  2. `GAP-7C-02`: `recover_expired_leases()` must close abandoned `scan_attempts` rows (`status = 'ABANDONED'`).
  3. `GAP-7C-03`: Enforce `p_attempt_id = worker_leases.attempt_id`, 3-table lock order (`scan_jobs` → `scan_attempts` → `worker_leases`), and fresh `evidence_id` per attempt.
  4. `GAP-7C-04`: `cancel_scan_job()` must also lock & cancel `upload_sessions` during `SUBMITTED`/`UPLOADING`.
  5. `GAP-7C-05`: Clarify `pyYARA` 100 MiB memory vs. handle-read trade-off under `DEC-2D`.
  6. `GAP-7C-06`: Handle Windows `ReadDirectoryChangesW` folder-lock UX via clean `CancelIoEx` + `CloseHandle` IPC.
- **Runtime Tests Still `NOT EXECUTED`:** All PostgreSQL 16 (`PG-01..11`), ClamAV `100 MiB`, Windows 11 `LocalService`, and XGBoost evaluation tests.

## 2. Exact Output Paths (`D:\Wryaith New\Final Output\Stage 7C Independent Decision Audit\`)
1. [stage_7c_independent_audit_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207C%20Independent%20Decision%20Audit/stage_7c_independent_audit_report.md)
2. [critical_architecture_gaps.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207C%20Independent%20Decision%20Audit/critical_architecture_gaps.md)
3. [final_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207C%20Independent%20Decision%20Audit/final_user_decision_sheet.md)
4. [decision_dependency_order.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207C%20Independent%20Decision%20Audit/decision_dependency_order.md)
5. [stage_7c_completion_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207C%20Independent%20Decision%20Audit/stage_7c_completion_report.md)

