# Wryaith — Stage 10H: `S10-01` Approval Record & `S10-02` Technical Review Report

**Date:** 2026-11-29  
**Stage:** Stage 10H — Record `S10-01` Approval & Prepare `S10-02` (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)

---

## 1. Files Inspected

- [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md)
- [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md)
- [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md)
- [stage_10g_tenant_integrity_verification_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10g_tenant_integrity_verification_report.md)
- [stage_10f_final_integrity_correction_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10f_final_integrity_correction_report.md)
- [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md)
- [All knowledge and decision records.md](file:///D:/Wryaith%20New/Knowledge/All%20knowledge%20and%20decision%20records.md)

---

## 2. `S10-01` Approval Recorded

- **Decision:** `S10-01` (`AUD-01`) — Canonical DDL & 5 PL/pgSQL Behavioral Contracts (Stage 10A–10G corrected design)
- **Selected Option:** **Option A — Full Contract Adoption**
- **Design Decision Status:** **`APPROVED`** (2026-11-29)
- **Implementation / Migration / Validation Status:**
  - SQL scripts and database schema: **`NOT IMPLEMENTED`**
  - Alembic migrations: **`NOT CREATED`**
  - PostgreSQL validation (`PG-01`–`PG-11`) and runtime tests: **`NOT EXECUTED`**

---

## 3. Files Modified & Backups

Pre-edit backups were saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10h\`.

- Modified:
  - `stage_10_database_contract_report.md`
  - `stage_10_user_decision_sheet.md`
  - `stage_10_implementation_readiness.md`
- Unchanged: `architecture.md`, `prd.md`, `All knowledge and decision records.md`, `Wryaith_Problem_Register_FINAL.md`, Stage 7D/8/9 reports, and all source/migration files.

---

## 4. Before / After SHA-256 Hashes

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 35,535 | `E9575569A5B7A8E9FBA7F3178FAA4C5580D925406359872D1DC8F1DD850533FE` | 36,727 | `E70A75B376926CC45F91E25D387F7A048FD2F08743676AAE9D393F9FBD7BAC36` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 14,016 | `7903D8896730A22205070B27C6ADED947CC1AC93758DB4B0420EF231952D19BB` | 16,115 | `7FAA87E384C63FE9AC05B7496039C59944BFF99C4DE05C58A143111CB7E62C99` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 8,581 | `33C1F7A2CEFED4E12DF9D3B94D1B749BBCFD21940B9975F3FA79032F3A49ABEF` | 8,953 | `CB4E35940F2B766B07EA7E8DF8A78929805BE4BD0BE201A058E8EEE1652830EA` |

---

## 5. `S10-02` Technical Review (`findings.stage_result_id` — `PROPOSED`)

1. **Exact Referenced Key:** `scanner_stage_results` PK is `stage_result_id UUID PRIMARY KEY`; `S10-02` Option A adds `CONSTRAINT uq_stage_results_tenant_stage_result UNIQUE (tenant_id, stage_result_id)`.
2. **Tenant Consistency:** `fk_findings_tenant_stage_result FOREIGN KEY (tenant_id, stage_result_id) REFERENCES scanner_stage_results(tenant_id, stage_result_id) ON DELETE RESTRICT` enforces same-tenant integrity directly at the FK boundary, complementing `S10-01`'s `scan_attempts` transitive proof and `FORCE RLS`.
3. **Nullability & Historical Migration (`Issue #16`):** Fresh installs create `stage_result_id UUID NOT NULL` directly. Existing DBs with historical `findings` (pre-`stage_result_id`) must add `stage_result_id` nullable first and enforce `NOT NULL` only after historical rows are mapped under an explicit operational decision and maintenance window (never fabricating `scanner_stage_results`).
4. **Atomic Population:** `record_stage_result()` obtains `v_stage_result_id` from `INSERT INTO scanner_stage_results ... ON CONFLICT ... RETURNING stage_result_id` (or `FOR UPDATE` on replay) and populates `findings.stage_result_id = v_stage_result_id` atomically in the same transaction.
5. **Interaction with `S10-01` `fk_findings_attempt_stage`:** `S10-01`'s `(attempt_id, scanner_engine, stage_order)` FK already guarantees stage-specific replay isolation and same-tenant provenance. `S10-02` Option A adds a single-UUID surrogate FK for O(1) joins and API/investigation referencing, without conflicting with `S10-01`.
6. **Replay Behavior:** Exact replay skips `INSERT INTO findings` and compares `(tenant_id, stage_result_id)` alongside `(attempt_id, scanner_engine, stage_order)`, raising `SQLSTATE 'P0001'` (`STAGE_RESULT_CONFLICT`) on mismatch.
7. **PostgreSQL 16 Compatibility:** Fully compatible (`UUID`, composite `UNIQUE`, `ON DELETE RESTRICT`).

---

## 6. Remaining Risks

- **Dual-FK Split-Target Risk (Option A):** If a non-function direct SQL `INSERT` into `findings` bypassed `record_stage_result()`, `stage_result_id` and `(attempt_id, scanner_engine, stage_order)` could theoretically reference two different `scanner_stage_results` rows unless `record_stage_result()` is the sole finding write path (or a 5-column composite FK binds them).
- **Historical Migration Backfill (`Issue #16`):** Existing pre-V1 `findings` rows without `stage_order` or `stage_result_id` require an explicit operational decision before `NOT NULL` enforcement.

---

## 7. `S10-02` Recommendation (`PROPOSED`)

- **Recommended Option:** **Option A** (explicit `stage_result_id UUID NOT NULL` + `uq_stage_results_tenant_stage_result` + `fk_findings_tenant_stage_result` `ON DELETE RESTRICT`), with `record_stage_result()` enforced as the sole finding write path.
- **Alternative:** **Option B** (retain `S10-01`'s `(attempt_id, scanner_engine, stage_order)` FK without `stage_result_id`) if minimal schema surface and zero surrogate-FK redundancy are preferred.
- `S10-02` remains **`PROPOSED`** pending explicit user decision.

---

## 8. Implementation and Test Execution Attestation

No source code, SQL scripts, Alembic migrations, `architecture.md` edits, or runtime tests (`PG-01`–`PG-11`) were implemented, created, or executed.

---

## 9. Final Decision Status Table

| Decision ID | Subject | Status | Notes |
| :--- | :--- | :--- | :--- |
| `DEC-GAP01`, `DEC-2A..2D`, `DEC-CLAM`, `DEC-WIN`, `DEC-PGSQL` | Stage 7D/8 Baseline | **`APPROVED`** (Gate/Design) | `PG-01..11` **`NOT EXECUTED`** |
| `DEC-XGB-THRESH`, `DEC-P013` | Thresholds & `search_path` | **`DEFERRED`** | Preserved `DEFERRED` |
| **`S10-01`** (`AUD-01`) | Canonical DDL & 5 PL/pgSQL Behavioral Contracts (Option A) | **`APPROVED`** (Design, 2026-11-29) | **`NOT IMPLEMENTED`** / **`NOT CREATED`** / **`NOT EXECUTED`** |
| **`S10-02`** (`AUD-02`) | `findings.stage_result_id` Provenance | **`PROPOSED`** | Prepared for user decision |
| **`S10-03`** (`AUD-03`) | Remove `'DELETED'` from `scan_jobs` | **`PROPOSED`** | Pending (after `S10-02`) |
| **`S10-04`** (`AUD-04`) | Supporting V1 Tables & 16-Table RLS | **`PROPOSED`** | Pending |
| **`S10-05`** (`AUD-05`) | Outcome-to-Status Mapping | **`PROPOSED`** | Pending |

