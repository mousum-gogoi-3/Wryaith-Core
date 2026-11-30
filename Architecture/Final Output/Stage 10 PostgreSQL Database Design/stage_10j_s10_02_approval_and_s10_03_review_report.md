# Wryaith — Stage 10J: `S10-02` Approval Record & `S10-03` Technical Review Report

**Date:** 2026-11-29  
**Stage:** Stage 10J — Record `S10-02` Approval & Prepare `S10-03` (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)

---

## 1. Files Inspected

- [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md)
- [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md)
- [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md)
- [stage_10i_s10_02_dual_fk_integrity_resolution_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10i_s10_02_dual_fk_integrity_resolution_report.md)
- [stage_10h_s10_01_approval_and_s10_02_review_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10h_s10_01_approval_and_s10_02_review_report.md)
- [stage_10g_tenant_integrity_verification_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10g_tenant_integrity_verification_report.md)
- [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md)
- [All knowledge and decision records.md](file:///D:/Wryaith%20New/Knowledge/All%20knowledge%20and%20decision%20records.md)

---

## 2. `S10-02` Approval Recorded

- **Decision:** `S10-02` (`AUD-02`) — Explicit Finding Provenance with Single 5-Column Composite Foreign Key
- **Selected Option:** **Option A**
- **Design Decision Status:** **`APPROVED`** (2026-11-29)
- **Approved Schema Specification:**
  - `scanner_stage_results` unique key: `uq_stage_results_tenant_stage_composite UNIQUE (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)`
  - `findings` column & FK: `stage_result_id UUID NOT NULL` with `fk_findings_tenant_stage_composite FOREIGN KEY (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order) REFERENCES scanner_stage_results(tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order) ON DELETE RESTRICT` (replacing `S10-01`'s 3-column `fk_findings_attempt_stage` on implementation, while preserving `fk_findings_tenant_attempt` and `fk_findings_tenant_job`).
- **Execution Status:** SQL **`NOT IMPLEMENTED`** | Alembic migrations **`NOT CREATED`** | PostgreSQL validation (`PG-01`–`PG-11`) **`NOT EXECUTED`** | Runtime tests **`NOT EXECUTED`**.

---

## 3. Files Modified & Backup Locations

Pre-edit backups were saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10j\`.

- Modified:
  - `stage_10_database_contract_report.md`
  - `stage_10_user_decision_sheet.md`
  - `stage_10_implementation_readiness.md`
- Unchanged: `architecture.md`, `prd.md`, `All knowledge and decision records.md`, `Wryaith_Problem_Register_FINAL.md`, and all source/migration files.

---

## 4. Before / After SHA-256 Hashes

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 37,429 | `0081073F8D89D6D4AFA03C9C0635B67DC78F1A3B94F75CF2AA23B9C325828299` | 37,006 | `B99F7895B3CFB558619E7D079A43BF84BFFD54F068FCAAE7D531A869BA1336E2` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 16,291 | `572ADEDC27600D0A7EE824D9DB573EF1F5D8408ACD20A4F9C3181CE877C798FC` | 16,279 | `3F482BDDB1D69961C9E5D6F8667CD1592BC036F3869EC167E68FE41A3C53F0FD` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 9,280 | `9B6292702B7CD73CC1A25BAA4DEA5CFA86C25A96A1B9A3FFD8310C8B5EB34273` | 9,703 | `D9262681887328295C6488C7C13F02ED89A3732088D205DBBD16C51F9EFC9655` |

---

## 5. `S10-03` Technical Review (`AUD-03` — `PROPOSED`)

- **Option A vs. Option B Across All 10 Criteria:**
  1. *Existing lifecycle states & transitions:* `architecture.md` §12.1 (line 290) flags `scan_jobs.DELETED` as `UNSPECIFIED`; Option A removes it cleanly, leaving `COMPLETED`, `FAILED`, and `CANCELLED` as the only terminal execution states.
  2. *Independent 3D dimensions:* Option A preserves clean separation of `lifecycle_state`, `completeness`, and `verdict`; Option B blurs retention/visibility into `lifecycle_state`.
  3. *Findings, attempts & stage history:* Option A guarantees `scan_jobs` rows are never marked `DELETED` as a side effect of staging cleanup, keeping `findings`, `scan_attempts`, and `scanner_stage_results` intact.
  4. *`investigations` & `reports` references:* Both use `ON DELETE RESTRICT` to `scan_jobs`; Option A avoids soft-delete vs. active-investigation conflicts.
  5. *Tenant isolation & RLS:* Option A requires no extra visibility predicates in `FORCE RLS` policies.
  6. *API/SDK & Desktop behavior:* `CANCELLED` handles user cancellation and `staging_files.status = 'DELETED'` handles file cleanup; Option A avoids inventing new V1 soft-delete endpoints.
  7. *Auditability & retention:* Distinct separation between *soft deletion*, *archival*, *retention expiry* (`retention_policies`), and *physical purge* (`staging_files.status = 'DELETED'`).
  8. *PostgreSQL constraints:* Option A tightens `scan_jobs.lifecycle_state` (and legacy `status` during deprecation) `CHECK` constraint.
  9. *Evidence preservation:* Eliminates risk of job-deletion semantics implying evidence erasure.
  10. *Function consistency:* Keeps `cancel_scan_job()`, `claim_worker_leases()`, `recover_expired_leases()`, and `finalize_job_attempt()` strictly aligned on `COMPLETED`/`FAILED`/`CANCELLED`.

---

## 6. Historical Migration Requirements (`Issue #16`)

- Before validating the tightened `scan_jobs.lifecycle_state CHECK` constraint on an existing DB, inspect `scan_jobs` for any historical rows with `lifecycle_state = 'DELETED'`.
- Never delete or mutate `findings`, `scan_attempts`, `investigations`, or `reports`.
- Require an explicit operational decision and maintenance window to archive/reclassify any historical `'DELETED'` `scan_jobs` rows before validating the `CHECK` constraint.

---

## 7. API/SDK and Data-Retention Implications

- Zero breaking V1 API/SDK or Desktop changes (no V1 endpoint or transition existed for `scan_jobs.DELETED`).
- Future job-record retention/archival is governed by `retention_policies` rather than a job-execution `lifecycle_state`.

---

## 8. Recommendation (`S10-03` — `PROPOSED`)

- **Recommended Option:** **Option A** (remove `'DELETED'` from `scan_jobs.lifecycle_state` CHECK; retain `'DELETED'` exclusively on `staging_files.status`).
- `S10-03` remains **`PROPOSED`** awaiting explicit user decision.

---

## 9. Implementation / Test Execution Attestation

No source code, SQL scripts, Alembic migrations, `architecture.md` edits, or runtime tests (`PG-01`–`PG-11`) were implemented, created, or executed.

---

## 10. Updated Decision Status Table

| Decision ID | Subject | Status | Notes |
| :--- | :--- | :--- | :--- |
| `DEC-GAP01`, `DEC-2A..2D`, `DEC-CLAM`, `DEC-WIN`, `DEC-PGSQL` | Stage 7D/8 Baseline | **`APPROVED`** (Gate/Design) | `PG-01..11` **`NOT EXECUTED`** |
| `DEC-XGB-THRESH`, `DEC-P013` | Thresholds & `search_path` | **`DEFERRED`** | Preserved `DEFERRED` |
| **`S10-01`** (`AUD-01`) | Canonical DDL & 5 PL/pgSQL Behavioral Contracts (Option A) | **`APPROVED`** (Design, 2026-11-29) | **`NOT IMPLEMENTED`** / **`NOT CREATED`** / **`NOT EXECUTED`** |
| **`S10-02`** (`AUD-02`) | `findings.stage_result_id` 5-Column Composite FK (Option A) | **`APPROVED`** (Design, 2026-11-29) | **`NOT IMPLEMENTED`** / **`NOT CREATED`** / **`NOT EXECUTED`** |
| **`S10-03`** (`AUD-03`) | Remove `'DELETED'` from `scan_jobs` | **`PROPOSED`** | Prepared for user decision |
| **`S10-04`** (`AUD-04`) | Supporting V1 Tables & 16-Table RLS | **`PROPOSED`** | Pending (after `S10-03`) |
| **`S10-05`** (`AUD-05`) | Outcome-to-Status Mapping | **`PROPOSED`** | Pending |

