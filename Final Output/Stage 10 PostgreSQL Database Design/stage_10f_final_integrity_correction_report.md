# Wryaith — Stage 10F: Final `S10-01` Integrity Corrections Report

**Date:** 2026-11-29  
**Stage:** Stage 10F — Final `S10-01` Integrity Corrections (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)  
**Conclusion:** **`READY FOR S10-01 APPROVAL`** (`S10-01` remains `PROPOSED` awaiting explicit user decision)

---

## 1. Backups & Before/After SHA-256 Hashes

Pre-edit backups were saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10f\`.

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 32,917 | `5764B4A18E387241AAB627C171D0B37015BB55CA5D3E2E3D8ED7C675D2CABE0A` | 35,535 | `E9575569A5B7A8E9FBA7F3178FAA4C5580D925406359872D1DC8F1DD850533FE` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 13,652 | `634DEAB5CDA68FCACFE08E43D0AD592EAB1B605B155EE9C8A023A3668C2F8627` | 14,016 | `7903D8896730A22205070B27C6ADED947CC1AC93758DB4B0420EF231952D19BB` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 8,247 | `47FCECC25B251C0A86708EB9845F8154B145975E7C441E38EE9F944D20C9928B` | 8,581 | `33C1F7A2CEFED4E12DF9D3B94D1B749BBCFD21940B9975F3FA79032F3A49ABEF` |

---

## 2. Corrections Applied (`1`–`2`)

1. **Correction 1 — Historical `CANCELLED` Jobs, `accepted_at`, and `BEFORE INSERT OR UPDATE` Immutability Trigger:**
   - *Historical `CANCELLED` Classification (`Issue #16`):*
     1. **Cancelled before acceptance** (`upload_sessions` in `CANCELLED`/`EXPIRED`/`PENDING` without completed upload, `staging_files`, `worker_leases`, or `scanner_stage_results`): keep `accepted_at IS NULL` and `NULL` policy fields.
     2. **Accepted and cancelled before `IN_PROGRESS`** (established by completed `upload_sessions`/`staging_files`, or `worker_leases`/`scanner_stage_results`/`findings` if cancelled during execution — **never** inferred from `started_at`): requires an explicit operational decision and maintenance window without fabricating timestamps or attempts.
     3. **Ambiguous historical `CANCELLED`** (missing/purged upload/staging evidence): safely preserved with `NULL`s across `accepted_at`, `stage_policy_id`, `stage_policy_version`, and `stage_policy` under `chk_scan_jobs_policy_tuple` and `chk_scan_jobs_policy_at_accepted`; `NOT NULL` / `VALIDATE CONSTRAINT` is deferred until historical `ACCEPTED`–`FAILED` and proven post-acceptance `CANCELLED` rows are accounted for.
   - *`BEFORE INSERT OR UPDATE` Trigger on `scan_jobs`:* Because `chk_scan_jobs_policy_at_accepted` permits `'CANCELLED'` with `NULL` policy fields for pre-acceptance cancellations, the trigger blocks any `UPDATE` where `OLD.accepted_at IS NOT NULL` that attempts to clear or modify `accepted_at`, `stage_policy_id`, `stage_policy_version`, or `stage_policy` (`SQLSTATE 'P0001'`), ensuring post-acceptance `CANCELLED`, `RETRY_PENDING`, `FAILED`, and `COMPLETED` states never lose or replace the accepted snapshot while keeping pre-acceptance `SUBMITTED` → `UPLOADING` → `CANCELLED` valid.
2. **Correction 2 — Stage-Specific Finding Replay Isolation (`findings.stage_order`):**
   - *Schema Addition (`S10-01`, decoupled from `S10-02`):* Added `findings.stage_order INTEGER NOT NULL CHECK (stage_order > 0)` with `CONSTRAINT fk_findings_attempt_stage FOREIGN KEY (attempt_id, scanner_engine, stage_order) REFERENCES scanner_stage_results(attempt_id, scanner_engine, stage_order) ON DELETE RESTRICT` and `idx_findings_stage_scope ON findings(tenant_id, attempt_id, scanner_engine, stage_order)`.
   - *Replay Isolation in `record_stage_result()`:* Populates `stage_order = p_stage_order` on insert, and scopes conflict replay comparison strictly by `(tenant_id, attempt_id, scanner_engine, stage_order)` (or `(tenant_id, stage_result_id)` only if `S10-02` is separately approved), preventing findings from another `stage_order` of the same `scanner_engine` in the same attempt from causing false conflicts or participating in replay comparison.
   - *Migration (`Issue #16`):* On existing DBs with historical `findings`, `stage_order` is added nullable first and `NOT NULL` / `fk_findings_attempt_stage` are enforced only after historical rows are accounted for under an explicit operational decision.

---

## 3. Readiness Verdict & Attestation

- **Verdict:** **`READY FOR S10-01 APPROVAL`** (`S10-01` remains `PROPOSED` — not approved on the user's behalf).
- **Execution Attestation:** No `architecture.md`, PRD, knowledge record, problem register, source code, SQL script, Alembic migration, or runtime test changes/executions were performed.

