# Wryaith — Stage 10K: `S10-03` Final Technical Correction Report

**Date:** 2026-11-29  
**Stage:** Stage 10K — `S10-03` Final Technical Correction (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)

---

## 1. Files Inspected

- [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md)
- [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md)
- [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md)
- [stage_10j_s10_02_approval_and_s10_03_review_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10j_s10_02_approval_and_s10_03_review_report.md)
- [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md)
- [prd.md](file:///D:/Wryaith%20New/PRD/prd.md)

---

## 2. Corrections Made

1. **Scan-Job Lifecycle (`A`):** Kept removal of `'DELETED'` from `scan_jobs.lifecycle_state` (and legacy `status` during deprecation) `CHECK` constraint; introduced no new lifecycle states; preserved 3D independence (`lifecycle_state`, `completeness`, `verdict`).
2. **Retention Policy (`B`):** Removed the erroneous assumption that `retention_policies` exists in the core 10-table baseline (`stage_10_implementation_readiness.md` §2.1 corrected to `tenants`, `batches`, `scan_jobs`, `findings`, `scanner_stage_results`, `upload_sessions`, `upload_chunks`, `staging_files`, `worker_leases`, `scan_results_cache`); marked retention-policy schema and implementation **`DEFERRED`** pending separate design and approval.
3. **Staging-File Deletion (`C`):** Verified `staging_files.status` contract (`architecture.md` §13.2 `NEW-05`); defined `'DELETED'` strictly as confirmed successful removal of staged file bytes (never requested, pending, or failed); documented the absence of pending/failed cleanup states as a future gap without inventing states or columns.
4. **Historical Migration (`D` — `Issue #16`):** Added explicit preconditions (evidence-based classification; never auto-map ambiguous rows to `COMPLETED`/`FAILED`/`CANCELLED`; block `CHECK` validation if ambiguous; never fabricate values/timestamps) and rollback considerations (`NOT VALID` / revert without mutating preserved rows or evidence).
5. **API/SDK & Desktop (`E`):** Verified `architecture.md` and `PRD\prd.md` contain no V1 contract exposing `scan_jobs.DELETED`, documented that no V1 compatibility change is currently identified, and added no deletion endpoints.

---

## 3. Evidence Supporting Staging-File Semantics

`architecture.md` §13.2 (`NEW-05`, line 367) defines `staging_files.status CHECK (status IN ('PENDING', 'UPLOADING', 'SCANNED', 'CLEANED', 'QUARANTINED', 'RESTORED', 'EXPIRED', 'DELETED'))`, and §12.1 (line 290) notes that `staging_files.status = 'DELETED'` is defined for file cleanup. Because no `DELETE_PENDING` or `DELETE_FAILED` state exists in that `CHECK` constraint, `'DELETED'` represents confirmed byte removal only, and pending/failed cleanup tracking is recorded as a future gap.

---

## 4. Historical Migration Preconditions & Rollback Considerations (`Issue #16`)

- **Preconditions:** Inspect historical `scan_jobs` rows for `lifecycle_state = 'DELETED'` and legacy `status = 'DELETED'`; preserve all original rows and associated `findings`, `scan_attempts`, `scanner_stage_results`, `investigations`, and `reports`; require evidence-based classification (never auto-mapping ambiguous rows or fabricating timestamps); block `VALIDATE CONSTRAINT` until an explicit operational decision accounts for any ambiguous rows.
- **Rollback:** Apply the tightened `CHECK` constraint as `NOT VALID` first (or drop/revert the tightened `CHECK` on rollback) so preserved rows and security evidence are never altered or deleted.

---

## 5. API/SDK/Desktop Compatibility Findings

Search across `architecture.md` and `PRD\prd.md` confirms no V1 API, SDK, or Desktop contract exposes `scan_jobs.DELETED` (`architecture.md` §12.1 line 290 explicitly marks `scan_jobs.DELETED` `UNSPECIFIED`). No V1 compatibility change is currently identified, and no deletion endpoints are added.

---

## 6. Option A vs. Option B Comparison

| Criterion | Option A (Remove `'DELETED'` from `scan_jobs` — `PROPOSED`) | Option B (Retain `'DELETED'` on `scan_jobs` — `PROPOSED`) |
| :--- | :--- | :--- |
| **Lifecycle Correctness** | High — `COMPLETED`, `FAILED`, `CANCELLED` only | Low — mixes retention/visibility with execution |
| **Evidence Preservation** | High — job deletion cannot imply evidence erasure | Medium/Low — requires strict guards against cascade |
| **Investigations & Reports** | High — `ON DELETE RESTRICT` never conflicts with soft-delete | Medium — requires new conflict/visibility semantics |
| **Tenant Isolation & RLS** | High — existing `FORCE RLS` unchanged | Medium — requires visibility predicates in queries/RLS |
| **Auditability** | High — full immutable job history preserved | Medium — requires `deleted_at`/actor audit rules |
| **Migration Safety** | High with `Issue #16` precondition & `NOT VALID` gate | Medium — requires schema + backfill of `deleted_at` |
| **API/SDK/Desktop Behavior** | No V1 compatibility change identified | Requires new endpoints & UI visibility rules |
| **Operational Complexity** | Low | High |

---

## 7. Recommendation & Remaining Risks

- **Recommendation (`PROPOSED`):** **Option A**. Smallest robust design that protects security evidence and keeps retention policy cleanly **`DEFERRED`**.
- **Remaining Risks:** (1) Historical `'DELETED'` `scan_jobs` rows in existing DBs require evidence-based classification or an explicit operational decision before `CHECK` validation; (2) pending/failed byte-cleanup tracking on `staging_files` remains a documented future gap.

---

## 8. Before / After SHA-256 Hashes & Backup Paths

Backups saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10k\`.

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 37,006 | `B99F7895B3CFB558619E7D079A43BF84BFFD54F068FCAAE7D531A869BA1336E2` | 38,006 | `493DEA2DAE821AC211D91570D4C4B185927F3FFE1BC3C0537F9E8922EA74AF2D` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 16,279 | `3F482BDDB1D69961C9E5D6F8667CD1592BC036F3869EC167E68FE41A3C53F0FD` | 17,007 | `5B6726A4B5758A55F494E741BDC7415E2182AA779157296F1A6D03DF57E5924C` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 9,703 | `D9262681887328295C6488C7C13F02ED89A3732088D205DBBD16C51F9EFC9655` | 9,841 | `3C49DE8CBC60D811D5A449D1BED011C386E586B600589F6EB74BEE5422673BF2` |

---

## 9. Implementation / Test Execution Attestation

No source code, SQL scripts, Alembic migrations, `architecture.md` edits, PRD/knowledge/problem-register edits, or runtime tests (`PG-01`–`PG-11`) were implemented, created, or executed.

---

## 10. Updated Decision Status Table

| Decision ID | Subject | Status | Notes |
| :--- | :--- | :--- | :--- |
| `DEC-GAP01`, `DEC-2A..2D`, `DEC-CLAM`, `DEC-WIN`, `DEC-PGSQL` | Stage 7D/8 Baseline | **`APPROVED`** (Gate/Design) | `PG-01..11` **`NOT EXECUTED`** |
| `DEC-XGB-THRESH`, `DEC-P013`, Retention-Policy Schema | Thresholds, `search_path`, Retention | **`DEFERRED`** | Separate design/approval required |
| **`S10-01`** (`AUD-01`) | Canonical DDL & 5 PL/pgSQL Behavioral Contracts (Option A) | **`APPROVED`** (Design, 2026-11-29) | **`NOT IMPLEMENTED`** / **`NOT CREATED`** / **`NOT EXECUTED`** |
| **`S10-02`** (`AUD-02`) | `findings.stage_result_id` 5-Column Composite FK (Option A) | **`APPROVED`** (Design, 2026-11-29) | **`NOT IMPLEMENTED`** / **`NOT CREATED`** / **`NOT EXECUTED`** |
| **`S10-03`** (`AUD-03`) | Remove `'DELETED'` from `scan_jobs` | **`PROPOSED`** | Ready for explicit user decision |
| **`S10-04`** (`AUD-04`) | Supporting V1 Tables & 16-Table RLS | **`PROPOSED`** | Pending (after `S10-03`) |
| **`S10-05`** (`AUD-05`) | Outcome-to-Status Mapping | **`PROPOSED`** | Pending |

