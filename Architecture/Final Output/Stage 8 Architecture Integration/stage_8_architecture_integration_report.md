# Wryaith — Stage 8 Architecture Integration Report

**Date:** 29 November 2026  
**Task Type:** Controlled Architecture-Documentation Integration (No Code, No Migrations, `0` Runtime Tests Executed)

---

## 1. Baseline & Post-Edit `architecture.md` Verification
- **Baseline (Pre-Edit):**
  - SHA-256: `8383712B46503148E0A5503DFAAC88B37408C601372FE46B8EF90E93BC70063C`
  - Size: `40,374` bytes
  - LastWriteTime: `2026-11-29 18:48:07`
- **Post-Edit:**
  - SHA-256: `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`
  - Size: `50,228` bytes
  - LastWriteTime: `2026-11-29 20:09:25`

## 2. Backup Locations
- `D:\Wryaith New\Final Output\Stage 8 Architecture Integration\Backups\20261129_2006\architecture.md`
- `D:\Wryaith New\Final Output\Stage 8 Architecture Integration\Backups\20261129_2006\stage_7d_master_decision_package.md`
- `D:\Wryaith New\Final Output\Stage 8 Architecture Integration\Backups\20261129_2006\final_user_approval_sheet.md`
- `D:\Wryaith New\Final Output\Stage 8 Architecture Integration\Backups\20261129_2006\stage_7d_reconciliation_report.md`

## 3. Stage 7D Files Updated (8 Decisions Recorded `APPROVED` on 29 Nov 2026)
- [stage_7d_master_decision_package.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207D%20Critical%20Gap%20Resolution/stage_7d_master_decision_package.md)
- [final_user_approval_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207D%20Critical%20Gap%20Resolution/final_user_approval_sheet.md)
- [stage_7d_reconciliation_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207D%20Critical%20Gap%20Resolution/stage_7d_reconciliation_report.md)

## 4. `architecture.md` Sections Changed & Summary of 8 Approvals Incorporated
- **Header:** Updated to Version `2.1 (Approved Baseline — Stage 8 Integration)`.
- **`§6.1–6.3`, `§10.3` (`DEC-2B` Profile B, `DEC-XGB`):** Recorded Profile B (`ClamAV` `REQUIRED`, `YARA` `REQUIRED`, `XGBoost` `OPTIONAL` enabled & invoked by default when eligible), `REQUIRED`/`OPTIONAL`/`DISABLED` definitions, no auto-promotion to Profile A, `model_version` + `feature_schema_version` compatibility, `raw_score` separation, dataset provenance/label quality/zero-overlap split, and separate P/R/FPR/FNR measurement.
- **`§7.1` (`DEC-WIN` Option A):** Recorded `LocalService` + `ReadDirectoryChangesW` on local fixed volumes, explicit directory ACLs, startup & overflow reconciliation, `CancelIoEx` async completion rules (`ERROR_OPERATION_ABORTED`, `ERROR_NOT_FOUND` ≠ complete, never free `OVERLAPPED`/buffer early, keep GUI responsive), error classification (temporary failures don't remove watch), and durability limits.
- **`§10.1` (`DEC-CLAM` Option A):** Recorded `StreamMaxLength 105M`, `MaxFileSize 105M`, `AlertExceedsMax yes`, provisional `MaxScanSize 400M` / `MaxRecursion 16` / `MaxFiles 10000` / `MaxThreads 10` / `MaxQueue 50`, `M` = MiB, `zINSTREAM` cumulative limit, and non-`BENIGN` invariant for `Heuristics.Limits.Exceeded FOUND` and errors/timeouts.
- **`§10.2`, `§12.2` (`DEC-2D` Option A):** Recorded small-file `data=` vs. large-file read-only `filepath=` YARA scanning, explicit residual TOCTOU caveat (pre/post hashing ≠ mathematical proof; configurable benchmark-dependent threshold; bounded RAM/concurrency; no compromised-host protection), and `outcome = 'SUCCESS'` gate.
- **`§12.1–12.3`, `§13.1–13.2`, `§14.3–14.4` (`DEC-2A` Option A, `DEC-GAP01` Option 2, `DEC-2C` Option A):** Added `scan_attempts` (RLS-protected, composite FK), `attempt_id` independent of `lease_id`, fresh `evidence_id` per execution, `recover_expired_leases()` closing `ABANDONED` attempts, `record_stage_result()` + `finalize_job_attempt()` superseding single-stage `commit_job_results()`, global lock order `scan_jobs → upload_sessions → scan_attempts → worker_leases`, `cancel_scan_job()` + cooperative OS process stop + upload session/chunk checks + quarantine preservation.
- **`§14.2`, `§15`:** Updated RLS table count from 8 to 9 (`scan_attempts` added to the 8 original RLS tables).
- **`§16`, `§18` (`DEC-PGSQL`):** Incorporated mandatory pre-production validation gate (`PG-01..11` as `wryaith_app_user`, live ClamAV 1.5, Win11 `LocalService`, XGBoost eval/benchmarks — all **`NOT EXECUTED`**).

## 5. Deferred Decisions & Contradictions Handled
- **Deferred Decisions Preserved:**
  - `DEC-XGB-THRESH` (`DEFERRED` until held-out evaluation; requires provenance, zero-overlap split, and separate P/R/FPR/FNR metrics).
  - `DEC-P013` (`DEFERRED` pending live PG 16 extension-schema & object-resolution inspection; no `search_path` added).
  - Scope/stack deferrals (`Wryaith Web`, `Cloud Relay`, `Redis/Arq`, `LightGBM`, `Qwen3 fine-tuning`, `USN Journal`).
- **Contradictions Resolved:** Replaced single-stage `commit_job_results()` as primary persistence with `record_stage_result()` + `finalize_job_attempt()` (marking `commit_job_results()` `SUPERSEDED`); aligned RLS table count (8 → 9 with `scan_attempts`) across `§13.1`, `§14.2`, and `§15`; moved the 8 approved decisions out of `§18` Deferred table.
- **Remaining Unresolved Items:** `findings` lacks `execution_id`/`stage_order` columns (§12.3); `scan_jobs.DELETED` transition/timestamp is `UNSPECIFIED` (§12.1); `SUSPICIOUS` awaits future Detection Policy Layer (§6.3, §12.1).

## 6. Integrity & Execution Confirmations
- **Files Inspected:** `architecture.md`, Stage 7D decision package, and reference sources.
- **Files Modified:** Only `Final Output\architecture.md` and the 3 Stage 7D files (`stage_7d_master_decision_package.md`, `final_user_approval_sheet.md`, `stage_7d_reconciliation_report.md`).
- **Original Sources & Stage 1–7C Docs:** Untouched.
- **Code or Migrations Changed:** **None** (0 code/SQL migrations modified).
- **Runtime Tests Executed:** **0** (`NOT EXECUTED`).

## 7. Recommended Next Implementation-Readiness Tasks
1. Independent Stage 9 final architecture audit and implementation-readiness sign-off.
2. Author Alembic schema migrations (`scan_attempts`, `stage_policy`, `model_versions`, `NEW-01..07` fixes) and PL/pgSQL functions (`record_stage_result()`, `finalize_job_attempt()`, `cancel_scan_job()`, updated `claim_worker_leases()`/`recover_expired_leases()`).
3. Stand up isolated PostgreSQL 16 + `clamav/clamav:1.5` Docker test environment and execute `PG-01..11` (plus `DEC-P013` schema audit) and ClamAV 100 MiB / archive-bomb tests.
4. Execute Windows 11 `LocalService` + `ReadDirectoryChangesW` + `CancelIoEx` lifecycle tests and XGBoost held-out evaluation (`DEC-XGB-THRESH`).

