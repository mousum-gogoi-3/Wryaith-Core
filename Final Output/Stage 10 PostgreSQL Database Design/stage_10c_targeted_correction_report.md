# Wryaith — Stage 10C: `S10-01` Targeted Technical Correction Report

**Date:** 2026-11-29  
**Stage:** Stage 10C — `S10-01` Targeted Technical Correction (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)

---

## 1. Files Changed, Files Unchanged & SHA-256 Hashes

Pre-edit backups were saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10c\`.

| File | Pre-Edit Size (B) | Pre-Edit SHA-256 | Post-Edit Size (B) | Post-Edit SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 23,577 | `6CEB16C7D9D8D7ACA0E0405B67AEAAAFEB3CC7F4FB2F56911F8D0E20FCD0E544` | 28,285 | `27265DBA2B60013E9177614288819DB063C09436592F2A1DFB689A75734C0034` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 11,747 | `D10A8D2A58C94665D817C141724AB5F4050963EFA58E5E36F0487AC047F3D51D` | 12,919 | `BF9CF50C3A91C9B1451604D839757E45C73DF837F08DAAD70E6F4A6FFF384D9A` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 7,089 | `669A9B5B7385B0BDB0C32616EB246759A46913C923B1BA7EB9F112E179851B90` | 7,540 | `7F2662EA530F323FB0187F452A7762768D46E3CA45D9380031634DC9F000B24F` |

- **Files Not Changed:** `Final Output\architecture.md`, `PRD\prd.md`, `Knowledge\All knowledge and decision records.md`, `Problem Register\Wryaith_Problem_Register_FINAL.md`, Stage 7D/8/9 reports, and all source/migration files.

---

## 2. Issues Found & Corrections Applied (`A`–`F`)

1. **Issue A — Worker Claiming & Lease Recovery Under `FORCE RLS` (`SECURITY INVOKER`):**
   - *Finding:* `claim_worker_leases()` and `recover_expired_leases()` lacked an explicit `p_tenant_id` parameter while running as `SECURITY INVOKER` under `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`) against `FORCE ROW LEVEL SECURITY` tables (`app.current_tenant`). Without `app.current_tenant`, RLS silently filters out all rows.
   - *Correction:* Added explicit `p_tenant_id uuid` to both functions, requiring `SET LOCAL app.current_tenant = '<tenant_uuid>'` per transaction (`SQLSTATE '42501'` on mismatch/unset). Documented the per-tenant worker/scheduler iteration model over active `tenants` without weakening RLS, adding `BYPASSRLS`, or switching to `SECURITY DEFINER`.
2. **Issue B — `record_stage_result()` Idempotency & Duplicate Findings:**
   - *Finding:* `ON CONFLICT DO NOTHING` alone did not distinguish a legitimate retry from conflicting duplicate payloads or prevent duplicate `findings` inserts on replay.
   - *Correction:* Specified two-branch handling on `UNIQUE (attempt_id, scanner_engine, stage_order)`: new insert (`v_stage_result_id IS NOT NULL`) atomically inserts `p_findings` and returns `v_stage_result_id`; conflict (`NULL`) locks the existing row (`FOR UPDATE`), compares `result_data` and `p_findings` against persisted records, returns existing `stage_result_id` **without re-inserting `findings`** on exact match, and raises **`SQLSTATE '23505'`** (atomic rollback) on conflicting data.
3. **Issue C — Separating `S10-02` from `S10-01`:**
   - *Finding:* `S10-01` (`§2.4` and `§3`) previously assumed `findings.stage_result_id NOT NULL` and `uq_stage_results_tenant_stage_result`, implicitly coupling `S10-02` into `S10-01`.
   - *Correction:* Restricted `S10-01` to the `DEC-2A` attempt-level `findings.attempt_id` relationship. Marked `uq_stage_results_tenant_stage_result`, `findings.stage_result_id UUID NOT NULL`, `fk_findings_tenant_stage_result`, and `stage_result_id`-populated `record_stage_result()` fields as **explicitly conditional on separate `S10-02` approval**.
4. **Issue D — `stage_policy` Catalog & Snapshot Integrity:**
   - *Finding:* `stage_policy` lacked engine-allowlist/disjoint-set constraints, immutability rules, and an explicit catalog FK from `scan_jobs`.
   - *Correction:* Added `uq_stage_policy_name_ver`, supported-engine `<@` allowlist `CHECK` (`clamav`, `yara`, `xgboost`, `lightgbm`, `isolation_forest`, excluding `qwen3`), disjoint-set `CHECK`, published-version immutability, `fk_scan_jobs_stage_policy` (`ON DELETE RESTRICT`), `is_active = TRUE` validation + snapshot at `ACCEPTED`, and retry preservation via `scan_jobs.stage_policy`.
5. **Issue E — Complete Behavioral Function Contracts:**
   - *Finding:* Function table lacked explicit `SQLSTATE` error codes, `ROW_COUNT` assertions across all mutating functions, and clear labeling as behavioral contracts rather than executable SQL.
   - *Correction:* Labeled §3 explicitly as **behavioral contracts** (not executable PL/pgSQL bodies) and added `SQLSTATE` (`22023`, `23505`, `42501`, `P0001`), `ROW_COUNT = 1` assertions, locking predicates (`FOR UPDATE` / `FOR UPDATE OF j SKIP LOCKED`), fencing checks, and rollback atomicity across all 5 functions while preserving `scan_jobs → upload_sessions → scan_attempts → worker_leases`.
6. **Issue F — DDL Constraint Review:**
   - *Finding:* `scan_attempts` lacked `ended_at >= started_at` and single-`IN_PROGRESS` protection; `model_versions` lacked hex-format SHA-256 check and `ACTIVE` → `APPROVED` guard.
   - *Correction:* Added `chk_scan_attempts_ended_after_start`, `uq_scan_attempts_one_in_progress`, `chk_model_sha256_hex` (`^[0-9a-fA-F]{64}$`), and `chk_model_active_requires_approved`.

---

## 3. Remaining Unresolved Issues & Governance

- **`S10-01` Approval Recommendation:** **`PROPOSED` — Ready for User Review (Option A recommended).** User must decide `S10-01` before proceeding to `S10-02`–`S10-05`.
- **Recorded `UNRESOLVED` Details (Non-Invented):**
  1. `scan_jobs.stage_policy` nullability prior to `ACCEPTED` (`NULL` at `SUBMITTED`/`UPLOADING` vs. default policy at `SUBMITTED`).
  2. `Issue #16` backfill strategy if migrating an existing pre-`scan_attempts` database before applying `NOT NULL`.
- **Preserved Governance:** `S10-01`–`S10-05` remain `PROPOSED`; `DEC-XGB-THRESH` and `DEC-P013` remain `DEFERRED`; all Stage 7D/8 decisions remain `APPROVED`.

---

## 4. Execution Attestation

No `architecture.md` edits, source code changes, SQL DDL scripts, Alembic migrations, package installations, or runtime tests were created or executed during Stage 10C.

