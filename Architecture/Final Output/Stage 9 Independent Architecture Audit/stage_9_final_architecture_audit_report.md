# Wryaith — Stage 9 Independent Final Architecture Audit & Implementation-Readiness Report

**Date:** 29 November 2026  
**Auditor:** Independent Final Architecture & Security Review  
**Audited Document:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (Version `2.1`)  
**Runtime Validation Status:** **0 tests executed (`NOT EXECUTED`)**

---

## 1. Executive Summary

An independent, read-only audit of `Final Output\architecture.md` (Version `2.1`) against Stage 7D approvals, Stage 8 integration claims, and original reference sources (`Knowledge`, `PRD`, `Problem Register`, `Previous Architecture`) confirms:
- **All 8 Stage 8 approved decisions** (`DEC-2A`, `DEC-2B` Profile B, `DEC-GAP01` Option 2, `DEC-2C`, `DEC-2D`, `DEC-CLAM`, `DEC-WIN`, `DEC-PGSQL`) and **`DEC-XGB`** (Stage 7A) are **accurately and consistently integrated** into `architecture.md`.
- **Both deferred decisions** (`DEC-XGB-THRESH`, `DEC-P013`) remain explicitly **`DEFERRED`**.
- **0 `CRITICAL` defects** remain in the architecture design.
- **1 `HIGH`, 3 `MEDIUM`, 2 `LOW`, and 1 `INFORMATIONAL` findings** were identified (`AUD-01` through `AUD-07`).
- **Overall Readiness Decision:** **`READY WITH CONDITIONS`** (see §9–§10).

---

## 2. Audit Scope & Restrictions

- Read-only inspection only. No edits were made to `architecture.md`, Stage 7D, Stage 8, or original source documents. No code, SQL migrations, Docker configs, or runtime tests were created or executed.

---

## 3. File Integrity & Backup Verification

| Artifact | Verified Value | Matches Stage 8 Report? |
|---|---|---|
| Current `Final Output\architecture.md` SHA-256 | `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056` | **Yes** |
| Current `Final Output\architecture.md` Size & Timestamp | `50,228` bytes; `2026-11-29 20:09:25` | **Yes** |
| Stage 8 Backup `architecture.md` SHA-256 | `8383712B46503148E0A5503DFAAC88B37408C601372FE46B8EF90E93BC70063C` (`40,374` bytes) | **Yes** (exact pre-edit baseline) |
| Stage 8 Backup Stage 7D Files (`20261129_2006\`) | `stage_7d_master_decision_package.md` (`7,503` B), `final_user_approval_sheet.md` (`3,989` B), `stage_7d_reconciliation_report.md` (`3,665` B) | **Yes** |

---

## 4. Stage 8 Claim Verification

- **Verified Accurate:** Stage 8 accurately updated `architecture.md` in place, recorded all 8 approvals in the 3 Stage 7D files, replaced single-stage `commit_job_results()` with `record_stage_result()` + `finalize_job_attempt()` (marking `commit_job_results()` `SUPERSEDED`), updated RLS table count from 8 to 9 (`scan_attempts` added), and kept `DEC-XGB-THRESH` and `DEC-P013` `DEFERRED`.

---

## 5. Eight-Decision Verification Matrix

| Decision ID | Verified in `architecture.md`? | Exact Sections | Verification Notes |
|---|---|---|---|
| **DEC-2A** (Option A) | **Fully Verified** | §12.2, §13.1–13.2, §14.4 | Independent `attempt_id` (`scan_attempts`), new ID per retry, `ABANDONED` closure on recovery, fresh `evidence_id`, ownership/lock-order/post-lock expiry recheck, `MALICIOUS` preserved. |
| **DEC-2B** (Profile B) | **Fully Verified** | §6.2–6.3, §10.3, §12.2 | `ClamAV`+`YARA` `REQUIRED`, `XGBoost` `OPTIONAL` (enabled & invoked by default); `raw_score` separation; schema-compat rejection; zero-overlap split; separate P/R/FPR/FNR; no auto-promotion to Profile A. |
| **DEC-GAP01** (Option 2) | **Fully Verified** | §6.1, §12.2–12.3, §14.3 | `record_stage_result()` + `finalize_job_attempt()` primary; `commit_job_results()` marked `SUPERSEDED`; Issue #6A rules preserved; exact-1-row lease release. *(Note: `AUD-01` flags SQL signatures still need authoring.)* |
| **DEC-2C** (Option A) | **Fully Verified** | §12.2, §14.3–14.4 | Global lock order `scan_jobs → upload_sessions → scan_attempts → worker_leases` verified consistent across all functions; upload/chunk checks; cooperative OS stop before cleanup; `MALICIOUS`/quarantine preserved. |
| **DEC-2D** (Option A) | **Fully Verified** | §10.2, §12.2 | Small-file `data=` vs large-file read-only `filepath=`; explicit residual TOCTOU caveat; pre/post hashing ≠ mathematical proof; configurable threshold; bounded RAM; no compromised-host claim; `outcome='SUCCESS'` gate. |
| **DEC-CLAM** (Option A) | **Fully Verified** | §10.1 | `100 MiB` (`104,857,600` B) policy preserved; `StreamMaxLength 105M`, `MaxFileSize 105M`, `AlertExceedsMax yes`; provisional `MaxScanSize 400M`, `MaxRecursion 16`, `MaxFiles 10000`, `MaxThreads 10`, `MaxQueue 50`; `M`=MiB; non-`BENIGN` invariant. |
| **DEC-WIN** (Option A) | **Fully Verified** | §7.1, §7.3 | `LocalService` + `ReadDirectoryChangesW` on local fixed volumes; ACLs; startup/overflow reconciliation; `CancelIoEx` (`ERROR_OPERATION_ABORTED`, `ERROR_NOT_FOUND` ≠ complete, no premature free); GUI responsive; temp failures don't remove watch; durability limits stated. |
| **DEC-PGSQL** (Gate) | **Fully Verified** | §16, §18 | `PG-01..11` as `wryaith_app_user`, RLS/privileges, live ClamAV 1.5, Win11 `LocalService`, XGBoost benchmarks required; explicitly **`NOT EXECUTED`**. |

---

## 6. Deferred-Decision Verification

- **`DEC-XGB-THRESH` (`DEFERRED`):** Verified preserved as `DEFERRED` in §10.3 & §18, retaining provenance, label-quality, zero-overlap split, and separate P/R/FPR/FNR requirements.
- **`DEC-P013` (`DEFERRED`):** Verified preserved as `DEFERRED` in §14.3 & §18; no arbitrary `search_path` added.

---

## 7. Cross-Section Technical Audit (25 Areas)

All 25 areas (scope, modular monolith, SDK/API contracts, device identity/CNG, Windows GUI/agent separation, named pipe `\\.\pipe\wryaith_agent`, RLS across 9 tables, composite FKs, job/attempt/lease/stage lifecycles, 3D outcome independence, malicious preservation, cancellation/shutdown, upload/staging, hashing/integrity, ClamAV, YARA, XGBoost, resource/queueing, quarantine, logging/audit, error recovery, secrets/config, and testing/readiness) are internally consistent in `architecture.md`, subject to the 7 findings in §8 below.

---

## 8. Detailed Findings Register

| ID | Severity | Section | Decision | Evidence & Technical Explanation | Consequence | Recommended Correction | Blocks Impl. Readiness? |
|---|---|---|---|---|---|---|---|
| **AUD-01** | **HIGH** | §13.1–13.2, §14.3–14.4 | `DEC-2A`, `DEC-2B`, `DEC-GAP01`, `DEC-2C` | `architecture.md` specifies `scan_attempts`, `stage_policy`, `model_versions`, `record_stage_result()`, `finalize_job_attempt()`, and `cancel_scan_job()` in prose, without canonical SQL DDL/PL/pgSQL signatures (`Previous architecture files.md` §10.1 still holds superseded single-stage SQL). | Implementers could diverge on parameter order, `ON CONFLICT` targets, or `CHECK` constraints. | Author canonical PostgreSQL 16 DDL & PL/pgSQL signatures/migrations before DB coding begins. | **Conditional** (must resolve at DB milestone start) |
| **AUD-02** | **MEDIUM** | §12.3 | `DEC-GAP01` | `§12.3`: *"findings table has no `execution_id` or `stage_order` columns."* | Ambiguity correlating a `findings` row to its exact `scanner_stage_results` row across retries. | Add `stage_result_id` FK (or `execution_id`) to `findings`, or standardize `execution_id` in `detection_data`. | No (resolve before DB migration) |
| **AUD-03** | **MEDIUM** | §12.1 | Issue #3 | `§12.1`: *"DELETED on scan_jobs has no defined transition or completed_at rule (UNSPECIFIED)."* | Unused/ambiguous enum state on `scan_jobs`. | Remove `DELETED` from `scan_jobs.lifecycle_state` (keep on `staging_files.status`) or define retention transition. | No |
| **AUD-04** | **MEDIUM** | §9, §13.1 | `NEW-08` | Supporting V1 tables (`api_keys`, `users`, `roles`, `devices`, `investigations`, `reports`, `audit_events`) and `batches` RLS are `PROPOSED` without DDL. | Auth/device/investigation modules need DDL before coding. | Define DDL + RLS policies for these tables in Alembic Phase 1/2 migrations. | No |
| **AUD-05** | **LOW** | §10.1, §14.3 | `DEC-CLAM`, `NEW-03` | `§10.1` maps `TIMEOUT` → `status = 'FAILED'`, while `§14.3` writes `('ERROR'/'TIMEOUT' → 'FAILED'/'TIMED_OUT')`. | Minor status-string inconsistency (`'FAILED'` vs `'TIMED_OUT'`). | Standardize on `'TIMED_OUT'` for `TIMEOUT` (or `'FAILED'` for both) across §10.1 and §14.3. | No |
| **AUD-06** | **LOW** | §6.3, §12.1 | Issue #4 | `SUSPICIOUS` verdict has no SQL assignment path until future Detection Policy Layer. | Expected V1 limitation; documented transparently. | Implement in Detection Policy Layer milestone. | No |
| **AUD-07** | **INFORMATIONAL** | §10.4, §10.5, §15.3 | `NEW-09`, `NEW-13` | Archive bomb bounds, URL SSRF module, and JWT quarantine restoration remain `PROPOSED`. | Expected; must be bounded when those modules are built. | Finalize concrete limits during File/URL/Quarantine implementation. | No |

---

## 9. Implementation-Readiness Decision

### **READY WITH CONDITIONS**

- **Finding Counts:** `CRITICAL`: **0** | `HIGH`: **1** (`AUD-01`) | `MEDIUM`: **3** (`AUD-02`–`AUD-04`) | `LOW`: **2** (`AUD-05`–`AUD-06`) | `INFORMATIONAL`: **1** (`AUD-07`).
- **Approved Decisions:** **8 / 8** Stage 8 approvals + `DEC-XGB` (Stage 7A) **fully verified** in `architecture.md` (0 not integrated).
- **Deferred Decisions:** **2 / 2** (`DEC-XGB-THRESH`, `DEC-P013`) correctly preserved as **`DEFERRED`**.
- **Runtime Validation:** **0 tests executed** — PostgreSQL 16 (`PG-01..11`), ClamAV 1.5, Windows 11 `LocalService`, and XGBoost evaluation/benchmarks remain **`NOT EXECUTED`**.

---

## 10. Mandatory Pre-Implementation Conditions & Next Step

1. **Before Coding DB / Persistence (`AUD-01`–`AUD-04`):** Author canonical PostgreSQL 16 DDL and PL/pgSQL functions (`scan_attempts`, `stage_policy`, `model_versions`, `record_stage_result()`, `finalize_job_attempt()`, `cancel_scan_job()`, updated `claim_worker_leases()`/`recover_expired_leases()`).
2. **Before Production Sign-Off (`DEC-PGSQL`):** Execute `PG-01..11` as `wryaith_app_user` on live PostgreSQL 16 (plus `DEC-P013` schema audit), live ClamAV 1.5 (`100 MiB` + archive-bomb), Windows 11 `LocalService` + `ReadDirectoryChangesW` + `CancelIoEx`, and XGBoost held-out evaluation (`DEC-XGB-THRESH`).
3. **Safely Deferred:** `DEC-XGB-THRESH` (exact numeric thresholds), `DEC-P013` (`search_path`), Wryaith Web, Cloud Relay, Redis/Arq, LightGBM, Qwen3 fine-tuning, and USN Journal.

