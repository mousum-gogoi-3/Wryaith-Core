# Wryaith — Stage 10I: `S10-02` Dual-FK Integrity Resolution Report

**Date:** 2026-11-29  
**Stage:** Stage 10I — `S10-02` Dual-FK Integrity Resolution (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)  
**Final Recommendation:** **`READY FOR S10-02 APPROVAL`** (`S10-02` remains `PROPOSED` awaiting explicit user decision)

---

## 1. Exact Final Unique Key & Foreign Key Definitions (`S10-02` Option A — `PROPOSED`)

- **On `scanner_stage_results`:**
  ```sql
  CONSTRAINT uq_stage_results_tenant_stage_composite
      UNIQUE (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)
  ```
- **On `findings`:**
  - Column: `stage_result_id UUID NOT NULL`
  - Single stage-binding composite FK (upgrading/replacing `S10-01`'s 3-column `fk_findings_attempt_stage` when `S10-02` Option A is approved, eliminating duplicate/contradictory FKs while keeping `fk_findings_tenant_attempt` and `fk_findings_tenant_job` intact):
    ```sql
    CONSTRAINT fk_findings_tenant_stage_composite
        FOREIGN KEY (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)
        REFERENCES scanner_stage_results (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)
        ON DELETE RESTRICT
    ```

---

## 2. Proof That Split-Target References Are Impossible

1. In `scanner_stage_results`, `stage_result_id` is `PRIMARY KEY` and `(attempt_id, scanner_engine, stage_order)` is `UNIQUE`, so each row defines a unique 5-tuple `(tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)`.
2. `findings` enforces `fk_findings_tenant_stage_composite` over the entire 5-tuple against `scanner_stage_results` in a single atomic FK check (`MATCH SIMPLE`, with all 5 columns `NOT NULL`).
3. Therefore, PostgreSQL requires all five values (`tenant_id`, `stage_result_id`, `attempt_id`, `scanner_engine`, `stage_order`) on a `findings` row to match **one single row** in `scanner_stage_results`.
4. Even if a permitted SQL writer bypasses `record_stage_result()`, PostgreSQL itself rejects any `INSERT` or `UPDATE` attempting to pair Row A's `stage_result_id` with Row B's `(attempt_id, scanner_engine, stage_order)` or another tenant's `tenant_id` (`SQLSTATE '23503'`).

---

## 3. PostgreSQL 16 Compatibility Assessment

- **Types & Nullability:** Both tables share identical column types and `NOT NULL` constraints across all 5 columns (`tenant_id UUID NOT NULL`, `stage_result_id UUID NOT NULL`, `attempt_id UUID NOT NULL`, `scanner_engine TEXT NOT NULL`, `stage_order INTEGER NOT NULL`).
- **Validity:** A 5-column `UNIQUE` constraint backed by a B-tree index and referenced by a 5-column `FOREIGN KEY ... ON DELETE RESTRICT` is 100% valid in PostgreSQL 16.
- **No Duplicate/Contradictory FKs:** Upgrading `fk_findings_attempt_stage` to `fk_findings_tenant_stage_composite` keeps a single authoritative stage-binding FK while preserving `fk_findings_tenant_attempt` (`scan_attempts`), `fk_findings_tenant_job` (`scan_jobs`), and `idx_findings_stage_scope`.

---

## 4. `record_stage_result()` Review

- **Atomic Population:** `record_stage_result()` obtains `v_stage_result_id` from `INSERT INTO scanner_stage_results ... ON CONFLICT (attempt_id, scanner_engine, stage_order) DO NOTHING RETURNING stage_result_id` (or `FOR UPDATE` on replay) and inserts all `p_findings` rows with `stage_result_id = v_stage_result_id` in the same transaction.
- **Idempotency & Conflict:** Exact replay skips `INSERT INTO findings` and returns `existing.stage_result_id`; conflicting replay raises `SQLSTATE 'P0001'` (`STAGE_RESULT_CONFLICT`) and rolls back atomically.
- **Security Posture:** Preserves `SECURITY INVOKER`, `app.current_tenant`, `FORCE ROW LEVEL SECURITY`, and `wryaith_app_user` (`NOBYPASSRLS`) per approved `S10-01`.

---

## 5. Historical Migration Requirements (`Issue #16`)

- For existing databases with historical `findings`:
  1. Add `findings.stage_result_id UUID` as **nullable** initially.
  2. Do **not** fabricate `scanner_stage_results` rows or provenance.
  3. Require an explicit operational decision and maintenance window to account for/backfill historical rows.
  4. Enforce `NOT NULL` and `fk_findings_tenant_stage_composite` (replacing `fk_findings_attempt_stage`) only after zero `NULL`s and 100% referential match are verified.

---

## 6. Before / After SHA-256 Hashes & Backups

Pre-edit backups were saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10i\`.

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 36,727 | `E70A75B376926CC45F91E25D387F7A048FD2F08743676AAE9D393F9FBD7BAC36` | 37,429 | `0081073F8D89D6D4AFA03C9C0635B67DC78F1A3B94F75CF2AA23B9C325828299` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 16,115 | `7FAA87E384C63FE9AC05B7496039C59944BFF99C4DE05C58A143111CB7E62C99` | 16,291 | `572ADEDC27600D0A7EE824D9DB573EF1F5D8408ACD20A4F9C3181CE877C798FC` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 8,953 | `CB4E35940F2B766B07EA7E8DF8A78929805BE4BD0BE201A058E8EEE1652830EA` | 9,280 | `9B6292702B7CD73CC1A25BAA4DEA5CFA86C25A96A1B9A3FFD8310C8B5EB34273` |

---

## 7. Implementation and Test Execution Attestation

No edits were made to `architecture.md`, PRD, source code, SQL scripts, or Alembic migrations, and no database or runtime tests (`PG-01`–`PG-11`) were executed.

---

## 8. Final Recommendation

**`READY FOR S10-02 APPROVAL`** (`S10-02` remains `PROPOSED` awaiting explicit user decision; `S10-03`–`S10-05` remain `PROPOSED`).

