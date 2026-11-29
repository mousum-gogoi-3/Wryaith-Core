# Wryaith — Stage 10D: Final `S10-01` Clarification Report

**Date:** 2026-11-29  
**Stage:** Stage 10D — Final `S10-01` Clarification (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)  
**Conclusion:** **`READY FOR S10-01 APPROVAL`** (`S10-01` remains `PROPOSED` awaiting explicit user decision)

---

## 1. Backups & Before/After SHA-256 Hashes

Pre-edit backups were saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10d\`.

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 28,285 | `27265DBA2B60013E9177614288819DB063C09436592F2A1DFB689A75734C0034` | 31,146 | `0B636E98E4033BA49960D9968350E63CF8D8BCFDCFFCD43B3CAADF1108299DE8` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 12,919 | `BF9CF50C3A91C9B1451604D839757E45C73DF837F08DAAD70E6F4A6FFF384D9A` | 13,151 | `53D125C08D2A721E2632BD438979328FDB6F5C11713D84D835EA7AB7204EF09F` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 7,540 | `7F2662EA530F323FB0187F452A7762768D46E3CA45D9380031634DC9F000B24F` | 7,835 | `301FE00630B40E766D0CDA03CE41797054CD2EFC2134E7A95805FA818CE86DAA` |

---

## 2. Clarifications Completed (`1`–`6`)

1. **`stage_policy` Nullability (`SUBMITTED → UPLOADING → ACCEPTED → QUEUED`):**
   - `stage_policy_id`, `stage_policy_version`, and `stage_policy` remain `NULL` during `SUBMITTED` and `UPLOADING` (and if cancelled prior to `ACCEPTED`), and become mandatory atomically at `ACCEPTED` via `chk_scan_jobs_policy_at_accepted`:
     `lifecycle_state IN ('SUBMITTED', 'UPLOADING', 'CANCELLED') OR (stage_policy_id IS NOT NULL AND stage_policy_version IS NOT NULL AND stage_policy IS NOT NULL)`.
   - Retries (`claim_worker_leases()`, `finalize_job_attempt()`) read `scan_jobs.stage_policy` and never overwrite or re-fetch from `stage_policy`.
2. **`Issue #16` Migration Paths (Fresh vs. Historical DBs):**
   - *Fresh install:* Canonical `CREATE TABLE` with `attempt_id NOT NULL`, `chk_scan_jobs_policy_at_accepted`, and `FORCE ROW LEVEL SECURITY`.
   - *Existing DB with historical `scan_jobs`:* Add policy columns as nullable initially; do not fabricate snapshots for `SUBMITTED`/`UPLOADING` rows or validate `chk_scan_jobs_policy_at_accepted` until historical `ACCEPTED`–`FAILED` rows are mapped under an explicit operational decision.
   - *Existing DB with historical `findings` / `scanner_stage_results`:* Add `attempt_id` as nullable initially; **never** fabricate `scan_attempts`, `findings`, or `scanner_stage_results`. Accounting for pre-`scan_attempts` historical execution rows requires an explicit operational decision and maintenance window before `SET NOT NULL`.
3. **`record_stage_result()` Idempotency & Replay Comparison:**
   - Uses `INSERT INTO scanner_stage_results ... ON CONFLICT (attempt_id, scanner_engine, stage_order) DO NOTHING RETURNING stage_result_id`.
   - On new insert (`v_stage_result_id IS NOT NULL`), atomically inserts `p_findings`.
   - On conflict (`NULL`), locks the existing `scanner_stage_results` row (`FOR UPDATE`) and verifies: (a) `existing.result_data IS NOT DISTINCT FROM p_results_data` and `existing.staging_id IS NOT DISTINCT FROM p_staging_id`, and (b) existing `findings` count and every submitted element's `(evidence_id, finding_type, severity, description, confidence_score, file_offset, bytes_affected, detection_data)` match `findings.finding_id = (item->>'evidence_id')::uuid`. Exact replay returns `existing.stage_result_id` without re-inserting `findings`; any mismatch raises `SQLSTATE '23505'` (atomic rollback).
4. **Worker Tenant Discovery Under `SECURITY INVOKER` + `FORCE RLS`:**
   - `tenants` is the non-RLS root tenant directory (`architecture.md` §13.1). The worker/scheduler queries eligible `tenant_id`s from `tenants` in a read-only transaction (`wryaith_app_user` `SELECT`-only on `tenants`, no `BYPASSRLS`, no `SECURITY DEFINER`), then invokes `claim_worker_leases(p_tenant_id, ...)` or `recover_expired_leases(p_tenant_id, ...)` in a separate per-tenant transaction with `SET LOCAL app.current_tenant = '<tenant_uuid>'`.
   - *Note:* `tenants` column schema beyond `name` and `tenant_id` (e.g., an explicit `status` column if active/inactive filtering is desired) is not yet specified in `architecture.md` §13.1 and should be confirmed in `tenants` DDL.
5. **Policy Immutability vs. Mutable Activation Metadata:**
   - Published content columns (`policy_id`, `policy_version`, `policy_name`, `required_engines`, `optional_engines`, `disabled_engines`, `created_at`) are immutable (`BEFORE UPDATE` trigger rejects content mutations; changes require a new `policy_version`). Only `is_active` is mutable.
   - At `ACCEPTED`, the transaction locks `(policy_id, policy_version)` with `SELECT ... WHERE is_active = TRUE FOR SHARE` and snapshots `scan_jobs.stage_policy` atomically, isolating accepted jobs and retries from later `is_active = FALSE` updates.
6. **Concurrent Function Behavior Review (`record_stage_result()`, `finalize_job_attempt()`, `cancel_scan_job()`, `claim_worker_leases()`, `recover_expired_leases()`):**
   - All 5 behavioral contracts preserve `scan_jobs → upload_sessions → scan_attempts → worker_leases`, `ROW_COUNT = 1` assertions, lease fencing, rollback atomicity, and `SKIP LOCKED` claim/recovery.
   - *Non-DB / external boundary noted:* `cancel_scan_job()` atomically reclaims the DB lease so in-flight workers fail fencing on commit, while stopping the OS scanner process itself relies on the cooperative worker signal (`DEC-2C`).

---

## 3. Readiness Verdict & Attestation

- **Verdict:** **`READY FOR S10-01 APPROVAL`** (`S10-01` remains `PROPOSED` — not approved on the user's behalf).
- **Execution Attestation:** No `architecture.md`, PRD, source code, SQL script, Alembic migration, or runtime test changes/executions were performed.

