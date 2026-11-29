# Wryaith — PostgreSQL 16 Runtime Validation Plan

**Date:** 29 November 2026  
**Execution Status:** **NOT EXECUTED** (Neither `psql` nor a running PostgreSQL 16 / Docker daemon is available in the current environment)  
**Target Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) §12–§14, §16

---

## 1. Environment Prerequisites (Required Before Execution)

- **Engine:** PostgreSQL 16.x (isolated test database only, e.g., `wryaith_test`; never run against dev/prod).
- **Extensions:** `btree_gist`, `pgcrypto`.
- **Roles:**
  - `wryaith_owner` (`NOLOGIN`, schema/table owner — **never** used by application runtime).
  - `wryaith_app` (`NOLOGIN`) → `SELECT, INSERT, UPDATE, DELETE` on tenant tables + `USAGE` on `lease_version_seq`.
  - `wryaith_app_user` (`LOGIN`, member of `wryaith_app`, `NOSUPERUSER`, `NOBYPASSRLS`, not table owner).
  - `wryaith_maint` (`NOLOGIN WITH BYPASSRLS`) + `wryaith_maint_user` (`LOGIN`, member of `wryaith_maint`).
- **Execution Runner:** `psql -v ON_ERROR_STOP=1` or `pytest` with `psycopg`/`asyncpg` recording exact `SELECT version();` output and per-case pass/fail logs.

---

## 2. Schema, DDL & Migration Test Plan (`NOT EXECUTED`)

| Test ID | Scope | Verification Checks | Expected Result | Status |
|---|---|---|---|---|
| **DDL-01** | Fresh Schema Creation | Execute canonical DDL for `tenants`, `batches`, and all 8 tenant tables + `lease_version_seq` + indexes (`NEW-07` `lifecycle_state` indexes). | Zero errors; all PKs, `UNIQUE(tenant_id, job_id)`, `UNIQUE(tenant_id, batch_id)`, `UNIQUE(tenant_id, session_id)` created. | **NOT EXECUTED** |
| **DDL-02** | Composite FKs & `ON DELETE` (Issue #20) | Delete a `staging_files` row referenced by `findings` and `scanner_stage_results`; attempt cross-tenant `(tenant_A, job_B)` insert into `findings`, `worker_leases`, `upload_sessions`. | `ON DELETE SET NULL (staging_id)` nulls only `staging_id` (preserves `tenant_id`); cross-tenant FK insert fails with SQLSTATE `23503`. | **NOT EXECUTED** |
| **DDL-03** | CHECK & Exclusion Constraints | Test `staging_files.status = 'RESTORED'` (`NEW-05`), `findings` `confidence_score` (`0`, `1`, `-0.01`, `1.01`), `file_offset`/`bytes_affected` (`0`, `-1`), `detection_data` (`{}` vs `[]`), `upload_chunks` overlapping `int8range` (`no_overlapping_ranges`). | `'RESTORED'`, `0`, `1`, `{}` succeed; `-0.01`, `1.01`, `-1`, `[]`, and overlapping byte ranges fail (`23514` / `23P01`). | **NOT EXECUTED** |
| **DDL-04** | Migration Backfill & Idempotency (Issues #16–#19) | Seed legacy-shaped DB without `tenant_id` on `findings`/`scanner_stage_results`/`upload_chunks`; run orphan/mismatch check (`WHERE j.job_id IS NULL`), backfill, composite FK, `NOT NULL`; rerun migration. | Zero orphan/mismatch leaks; rerun is idempotent without duplicate constraints, indexes, or policies. | **NOT EXECUTED** |

---

## 3. RLS & Tenant Isolation Test Plan (All 8 Tenant Tables — `NOT EXECUTED`)

Execute as `wryaith_app_user` inside a single outer transaction with `SAVEPOINT` / `ROLLBACK TO SAVEPOINT` (Issue #21), after verifying `rolsuper = false`, `rolbypassrls = false`, `CURRENT_USER != tableowner`, and `has_table_privilege` for all 8 tables (Issue #23):

**Tables Covered:** `scan_jobs`, `findings`, `scanner_stage_results`, `upload_sessions`, `upload_chunks`, `staging_files`, `worker_leases`, `scan_results_cache` (Issues #14, #24, #25).

| Test ID | Scenario | Expected Result | Status |
|---|---|---|---|
| **RLS-01** | `SET LOCAL app.current_tenant = '<tenant_A>'` → `SELECT` across all 8 tables | Returns only Tenant A rows; `0` Tenant B rows visible. | **NOT EXECUTED** |
| **RLS-02** | Under Tenant A context → `INSERT` row with `tenant_id = tenant_B` on each of the 8 tables | Rejected with SQLSTATE `42501` (RLS `WITH CHECK` violation). | **NOT EXECUTED** |
| **RLS-03** | Under Tenant A context → `UPDATE` own row to `tenant_id = tenant_B` and `UPDATE`/`DELETE` Tenant B's UUID | `UPDATE` to `tenant_B` fails `42501`; `UPDATE`/`DELETE` targeting Tenant B affects `0` rows. | **NOT EXECUTED** |
| **RLS-04** | `RESET app.current_tenant` and `SET LOCAL app.current_tenant = ''` (empty string) | All 8 tables return `0` rows; `NULLIF(..., '')::uuid` prevents cast errors. | **NOT EXECUTED** |
| **RLS-05** | Invalid UUID in `app.current_tenant = 'not-a-uuid'` | Fails safely with SQLSTATE `22P02` (invalid text representation for UUID); no data leaked. | **NOT EXECUTED** |
| **RLS-06** | Connection-pool simulation: txn 1 sets `SET LOCAL app.current_tenant = '<A>'` + `COMMIT`; txn 2 runs without setting context | Txn 2 sees `0` rows (no session leakage). | **NOT EXECUTED** |
| **RLS-07** | Role & `FORCE RLS` check: `wryaith_maint_user` without `SET ROLE` vs with `SET ROLE wryaith_maint` | Without `SET ROLE`, sees `0` rows; with `SET ROLE wryaith_maint`, sees both tenants (`BYPASSRLS` active). | **NOT EXECUTED** |

---

## 4. PL/pgSQL & Issue #6A Test Plan (`NOT EXECUTED`)

| Test ID | Function / Rule | Test Cases | Expected Result | Status |
|---|---|---|---|---|
| **FN-01** | `claim_worker_leases()` (`NEW-01`, `NEW-04`) | Claim `QUEUED` and `RETRY_PENDING` jobs; concurrent 2-worker claim (`FOR UPDATE SKIP LOCKED`); attempt claim when `ACTIVE` lease exists. | Succeeds without `error_message` column error; sets `IN_PROGRESS`, `completed_at = NULL`, monotonic `lease_version`; concurrent workers claim disjoint jobs. | **NOT EXECUTED** |
| **FN-02** | Lease Renewal (Heartbeat) | Renew `ACTIVE` lease matching `worker_id` & `lease_version`; attempt renew after expiry or by wrong worker. | Matching active lease extends `lease_expiry`; expired/wrong-worker update affects `0` rows. | **NOT EXECUTED** |
| **FN-03** | `recover_expired_leases()` (`NEW-02`, `NEW-04`) | Expired `ACTIVE` lease with `retry_count < max_retries`; expired lease with `retry_count >= max_retries`. | Compiles and returns `SETOF text` rows via `RETURN NEXT`; transitions to `RETRY_PENDING` (`retry_count + 1`, `completed_at = NULL`) or `FAILED` (`PARTIAL`, `UNKNOWN`, `completed_at` set); lease marked `RECLAIMED`. | **NOT EXECUTED** |
| **FN-04** | `commit_job_results()` Issue #6A Validations | Test: `SECURITY INVOKER` under `wryaith_app_user`; lifecycle `!= 'IN_PROGRESS'` (rejected); `provenance.emitted_at` with `Z`, `+05:30`, `-04:00` (accepted & mapped to `discovered_at`) vs naive/missing (rejected, no `NOW()`); `p_findings` `[]` (accepted) vs SQL `NULL` / JSON `null` / `{}` (rejected); Structure B missing required fields, `confidence` outside `[0,1]`, negative `file_offset`/`bytes_affected`, `detection_data` non-object (all rejected). | All valid inputs commit atomically; all invalid inputs raise exception and roll back entire transaction. | **NOT EXECUTED** |
| **FN-05** | `commit_job_results()` Fencing & Exact-1-Row Release (Issues #6, #7) | Stale `lease_version`, wrong `worker_id`, expired `lease_expiry`, wrong `p_tenant_id`, duplicate commit after lease `RELEASED`. | Raises exception, rolls back findings/stage results, leaves lease/job unchanged. | **NOT EXECUTED** |
| **FN-06** | `commit_job_results()` `NEW-03` & `NEW-06` | Pass `outcome = 'ERROR'` / `'TIMEOUT'` and `scan_duration_ms = 1250`; pass `p_scanner_engine = 'qwen3'`. | `ERROR`/`TIMEOUT` persists `scanner_stage_results.status = 'FAILED'` and `execution_time_ms = 1250`; `'qwen3'` is rejected. | **NOT EXECUTED** |

---

## 5. Outcome-Model Test Matrix (10 Scenarios — `NOT EXECUTED`)

*(Scenarios 4, 5, 6, 9, 10 test **PROPOSED** Issue #2 policies and must not be treated as approved requirements until user sign-off.)*

| # | Scenario | Expected `lifecycle_state` | Expected `completeness` | Expected `verdict` | Persisted `findings` | Scanner-Stage History |
|---|---|---|---|---|---|---|
| 1 | All required scanners complete, no malicious evidence, integrity verified | `COMPLETED` | `COMPLETE` | `BENIGN` | `0` rows (or `LOW`/`MEDIUM` per policy) | All `REQUIRED` stages `COMPLETED` |
| 2 | Scanner A reports `MALICIOUS` (`HIGH`/`CRITICAL`), Scanner B fails (`ERROR`) | `FAILED` | `PARTIAL` | `MALICIOUS` | Scanner A findings preserved | Stage A `COMPLETED`, Stage B `FAILED` |
| 3 | Required scanner fails (`ERROR`/`TIMEOUT`), no malicious evidence | `FAILED` | `PARTIAL` | `UNKNOWN` | Any non-malicious findings preserved | Failed stage `FAILED` |
| 4 | Optional scanner fails (`PROPOSED` #2B), all required complete, no malware | `COMPLETED` | `COMPLETE` | `BENIGN` | Preserved | Required `COMPLETED`, Optional `FAILED` |
| 5 | Cancelled after malicious evidence discovered (`PROPOSED` #2C) | `CANCELLED` | `PARTIAL` | `MALICIOUS` | Confirmed malicious findings preserved | Prior stages preserved; active lease revoked |
| 6 | Retry occurs after partial scanner execution (`PROPOSED` #2A `attempt_id`) | `IN_PROGRESS` → `COMPLETED`/`FAILED` | Computed from **current** `attempt_id` only | `MALICIOUS` if any attempt confirmed; else from current attempt | All attempts' findings preserved | All attempts' stage rows preserved |
| 7 | Worker lease expires while scanning | `RETRY_PENDING` (or `FAILED` if exhausted) | `PARTIAL` | `UNKNOWN` (or `MALICIOUS` if prior attempt committed) | Prior committed findings preserved | Lease `RECLAIMED` |
| 8 | Stale worker attempts to commit after lease expired/reclaimed | Unchanged (commit fails) | Unchanged | Unchanged | Stale worker findings rolled back | Stale stage row rolled back |
| 9 | File changes between `ACCEPTED` and scanning (`PROPOSED` #2D) | `FAILED` | `PARTIAL` | `UNKNOWN` (never `BENIGN`) | Preserved (if any) | Recorded with mismatched `input_hash` |
| 10 | File integrity cannot be established (`input_hash` missing — `PROPOSED` #2D) | `FAILED` | `PARTIAL` | `UNKNOWN` (never `BENIGN`) | Preserved (if any) | Recorded with missing `input_hash` |

---

## 6. Required Test Evidence Format

For any future run to transition from `NOT EXECUTED` to `TESTED`, record:
1. Exact `SELECT version();` output confirming PostgreSQL 16.x.
2. Exact command/script run and exit code.
3. Unedited pass/fail counts for `DDL-01..04`, `RLS-01..07`, `FN-01..06`, and Outcome Scenarios `1..10`.

