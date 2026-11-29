# Wryaith — Stage 7D Reconciliation Report

**Date:** 29 November 2026  
**Task Type:** Documentation-Only Final Decision Reconciliation (`architecture.md` & source files untouched; `0` tests executed)

---

## 1. Files Inspected
- `Final Output\architecture.md` (pre-edit SHA-256: `8383712B46503148E0A5503DFAAC88B37408C601372FE46B8EF90E93BC70063C`, `40,374` bytes, `2026-11-29 18:48:07`)
- `Final Output\Stage 7D Critical Gap Resolution\stage_7d_master_decision_package.md`
- `Final Output\Stage 7D Critical Gap Resolution\final_user_approval_sheet.md`
- Companion Stage 7D gap files (`gap_7c_01` through `gap_7c_06`), Stage 7A–7C records, and original sources (`Knowledge`, `PRD`, `Problem Register`, `Previous Architecture`)

## 2. Files Modified & Backups Created
- **Backups Created:** `D:\Wryaith New\Final Output\Stage 7D Critical Gap Resolution\Backups\20261129_1955\`
  - `stage_7d_master_decision_package.md`
  - `final_user_approval_sheet.md`
- **Files Updated (Targeted Reconciliation):**
  - [stage_7d_master_decision_package.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207D%20Critical%20Gap%20Resolution/stage_7d_master_decision_package.md)
  - [final_user_approval_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207D%20Critical%20Gap%20Resolution/final_user_approval_sheet.md)
- **File Created:**
  - [stage_7d_reconciliation_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207D%20Critical%20Gap%20Resolution/stage_7d_reconciliation_report.md)

## 3. Conflicts Discovered & Reconciled
1. **ClamAV `MaxScanSize` (`250M` vs. `400M`):** Earlier Stage 4–7D drafts mentioned both `400M` (upstream ClamAV default) and `250M`. Reconciled to **`400M` initial candidate (`PROVISIONAL`)** requiring live benchmark validation, and removed any implication that rough temporary-disk estimates are verified requirements.
2. **YARA `16 MiB` Threshold:** `gap_7c_05_yara_integrity_resolution.md` gave `16 MiB` as an example threshold for `data=` vs `filepath=`. Reconciled in the master package & approval sheet to clarify that any threshold is **configurable and benchmark-dependent, not an approved permanent value**, and that pre/post hashing on `filepath=` is **not** mathematical proof against TOCTOU.
3. **Global Lock Order Consistency (`DEC-2C` vs. `DEC-2A`/`DEC-GAP01`):** Unified all multi-table functions (`claim_worker_leases`, `recover_expired_leases`, `record_stage_result`, `finalize_job_attempt`, `cancel_scan_job`) on the single partial order: **`scan_jobs → upload_sessions → scan_attempts → worker_leases`** (skipping tables a given function does not touch), eliminating any lock-inversion deadlock risk.

## 4. Items Still Unresolved / Awaiting User Approval
- **`DEC-2B`** (`UNDECIDED` — user choice of Profile A, B, or C; Profile B `PROPOSED` for V1 launch).
- **`DEC-GAP01`** (`PROPOSED` — Option 2 vs. Option 1).
- **`DEC-2A`**, **`DEC-2C`**, **`DEC-2D`**, **`DEC-CLAM`**, **`DEC-WIN`** (`PROPOSED` — awaiting explicit user approval).
- **`DEC-XGB-THRESH`** (`DEFERRED` / `UNDECIDED` — dataset provenance & numeric thresholds).
- **`DEC-P013`** (`DEFERRED` — `search_path` pending PG 16 inspection).
- **`DEC-PGSQL`** (`NOT EXECUTED` — `PG-01..11`, ClamAV 1.5, Win11 `LocalService`, and XGBoost eval/benchmarks).

## 5. Architecture Integrity Verification & Test Status
- **`Final Output\architecture.md`:** Completely untouched (SHA-256 `8383712B46503148E0A5503DFAAC88B37408C601372FE46B8EF90E93BC70063C`, `40,374` bytes, `2026-11-29 18:48:07` verified before and after).
- **Runtime Tests Executed:** **0** (`NOT EXECUTED` — no PostgreSQL, ClamAV, Windows-agent, or XGBoost tests were run).

