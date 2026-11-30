# Wryaith — Stage 11E-0R: Reconciliation Review and Configuration Verification Report

**Date:** 2026-11-30  
**Workspace Root:** `D:\Wryaith`  
**Stage:** Stage 11E-0R — Reconciliation Review, Configuration Defect Resolution & Pre-11E-1 Validation  
**Design Baseline:** `S10-01`–`S10-05` Option A **`APPROVED`** (2026-11-29) | `DEC-P013`, `DEC-XGB-THRESH`, Retention Schema **`DEFERRED`** | Schema, ORM, Migrations & PL/pgSQL **`NOT IMPLEMENTED`** | `PG-01`–`PG-11` **`NOT EXECUTED`**

---

## 1. Review Findings

A technical review of [stage_11e0_database_design_reconciliation_report.md](file:///D:/Wryaith/Final%20Output/Stage%2011%20Database%20Implementation/stage_11e0_database_design_reconciliation_report.md) against the approved Stage 10 documents ([stage_10_database_contract_report.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md), [stage_10_user_decision_sheet.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md), [stage_10_implementation_readiness.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md)), [architecture.md](file:///D:/Wryaith/Final%20Output/architecture.md) (v2.1), [Previous architecture files.md](file:///D:/Wryaith/Previous%20Architecture/Previous%20architecture%20files.md), and the repository source files confirms:

1. **Stage 11E-0 Inventory & Decisions:** Accurate and consistent with `S10-01`–`S10-05` Option A (**`APPROVED`**).
2. **Cross-Document Discrepancies Confirmed:**
   - [architecture.md](file:///D:/Wryaith/Final%20Output/architecture.md) v2.1 (Stage 8) predates Stage 10 approvals and still reflects: `DELETED` in `scan_jobs.lifecycle_state` (§12.1 line 278, superseded by `S10-03`), `findings` lacking `stage_order` (§12.3 line 333, superseded by `S10-01`/`S10-02`), `TIMEOUT` → `FAILED` (§10.1 line 228, superseded by `S10-05`), and 9 RLS tables (§13.1/§14.2, expanded to 16 by `S10-04`).
   - [Previous architecture files.md](file:///D:/Wryaith/Previous%20Architecture/Previous%20architecture%20files.md) contains pre-Stage 10 DDL and the **`SUPERSEDED`** `commit_job_results()` function (§10.1).
   - [stage_10_database_contract_report.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) retains historical `PROPOSED` markers in §2.4 and §6.2 sub-headings, while its header and [stage_10p_s10_05_approval_and_database_implementation_handoff_report.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10p_s10_05_approval_and_database_implementation_handoff_report.md) confirm `S10-01`–`S10-05` Option A are **`APPROVED`** (2026-11-29).
3. **Configuration Defects Confirmed & Resolved:** Both defects flagged in Stage 11E-0 (`src/wryaith/core/config.py` and `alembic.ini`) were confirmed and corrected in Stage 11E-0R (§4–§6).

---

## 2. Verified Table Inventory and RLS Classification

Reconciled directly against `stage_10_database_contract_report.md` §6.1, `stage_10_implementation_readiness.md` §2.A–B, and `architecture.md` §13.1 (no RLS classification inferred from table names):

### 2.1 Tenant-Scoped Tables Requiring `ENABLE` + `FORCE ROW LEVEL SECURITY` (16 Tables)

All 16 tables carry `tenant_id` and enforce `tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid` under `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`, non-owner).

| # | Table | Baseline / Addition | Design Status | Implementation Status |
|---|---|---|---|---|
| 1 | `scan_jobs` | 9-table RLS baseline | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 2 | `scan_attempts` | 9-table RLS baseline (`DEC-2A`, `S10-01`) | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 3 | `findings` | 9-table RLS baseline | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 4 | `scanner_stage_results` | 9-table RLS baseline | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 5 | `upload_sessions` | 9-table RLS baseline | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 6 | `upload_chunks` | 9-table RLS baseline | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 7 | `staging_files` | 9-table RLS baseline | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 8 | `worker_leases` | 9-table RLS baseline | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 9 | `scan_results_cache` | 9-table RLS baseline | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 10 | `batches` | `S10-04` Option A expansion | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 11 | `users` | `S10-04` Option A expansion | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 12 | `api_keys` | `S10-04` Option A expansion | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 13 | `devices` | `S10-04` Option A expansion | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 14 | `investigations` | `S10-04` Option A expansion | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 15 | `reports` | `S10-04` Option A expansion | **`APPROVED`** | **`NOT IMPLEMENTED`** |
| 16 | `audit_events` | `S10-04` Option A expansion (`SELECT`/`INSERT` RLS policies only) | **`APPROVED`** | **`NOT IMPLEMENTED`** |

### 2.2 Global / Root Tables Excluded from RLS (4 Tables)

| # | Table | Design Status | Implementation Status | Documented Reason for RLS Exclusion |
|---|---|---|---|---|
| 1 | `tenants` | **`APPROVED`** | **`NOT IMPLEMENTED`** | Root tenant directory (`architecture.md` §13.1 line 364, `stage_10_database_contract_report.md` §3.1 & §6.1). Must be readable (`SELECT`-only for `wryaith_app_user`) before `app.current_tenant` is set so workers can discover eligible `tenant_id`s without `BYPASSRLS` or `SECURITY DEFINER`. |
| 2 | `roles` | **`APPROVED`** (`S10-04`) | **`NOT IMPLEMENTED`** | **Explicitly verified:** `roles` (`role_id PK`, `name UNIQUE`, `permissions JSONB`) is a **global system catalog without `tenant_id`** (`stage_10_database_contract_report.md` §6.1–6.2, `stage_10_user_decision_sheet.md` §3 `S10-04`). Granted `SELECT`-only to `wryaith_app_user` (managed via migrations/admin) and referenced by `users.role_id ON DELETE RESTRICT`. |
| 3 | `stage_policy` | **`APPROVED`** (`S10-01`) | **`NOT IMPLEMENTED`** | Global versioned policy catalog without `tenant_id` (`stage_10_database_contract_report.md` §2.1 & §6.1). Immutable content columns; snapshotted into `scan_jobs` at `ACCEPTED`. |
| 4 | `model_versions` | **`APPROVED`** (`S10-01`) | **`NOT IMPLEMENTED`** | Global ML model registry without `tenant_id` (`stage_10_database_contract_report.md` §2.3 & §6.1). Tracks platform-wide XGBoost/ML artifacts and activation state. |

*(Deferred / Proposed non-baseline entities: `rule_versions`, `jwt_revoked_tokens`, and retention-policy tables remain **`PROPOSED`** / **`DEFERRED`** and **`NOT IMPLEMENTED`**.)*

---

## 3. Function-Contract Completeness

All 5 PL/pgSQL functions are **`APPROVED`** as behavioral contracts (`S10-01`, `S10-02`, `S10-05`) and **`NOT IMPLEMENTED`** as executable SQL bodies. All 5 use **`SECURITY INVOKER`** (no `search_path` clause while `DEC-P013` is **`DEFERRED`**) and enforce global lock order **`scan_jobs → upload_sessions → scan_attempts → worker_leases`**.

### 3.1 `record_stage_result()`
- **Inputs & Outputs:** `(p_job_id uuid, p_tenant_id uuid, p_attempt_id uuid, p_lease_id uuid, p_worker_id text, p_lease_version bigint, p_scanner_engine text, p_stage_order integer, p_results_data jsonb, p_findings jsonb, p_staging_id uuid DEFAULT NULL) RETURNS uuid` (`stage_result_id`).
- **Transaction & Locking:** Runs inside caller transaction; locks `scan_jobs` (`lifecycle_state = 'IN_PROGRESS'`, `FOR UPDATE`) → `scan_attempts` (`status = 'IN_PROGRESS'`, `FOR UPDATE`) → `worker_leases` (`ACTIVE`, `lease_version`, `worker_id`, `attempt_id`, `lease_expiry > clock_timestamp()`, `FOR UPDATE`). Does **not** release lease or finalize job.
- **Tenant Isolation:** Verifies `p_tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid` (`SQLSTATE '42501'`), plus `FORCE RLS`.
- **Error & Replay Behavior:** Rejects null params, non-array `p_findings`, or duplicate `evidence_id`s (`22023`), `qwen3` engine, and naive `provenance.emitted_at`. Maps `SUCCESS`/`ERROR`/`TIMEOUT` → `COMPLETED`/`FAILED`/`TIMED_OUT`. Uses `ON CONFLICT (attempt_id, scanner_engine, stage_order) DO NOTHING`; on conflict, locks existing row `FOR UPDATE`, compares `result_data`, `staging_id`, and exact 1-to-1 `findings` set scoped to `(tenant_id, attempt_id, scanner_engine, stage_order)` via `IS NOT DISTINCT FROM`: returns existing `stage_result_id` on exact match, or raises `P0001` (`STAGE_RESULT_CONFLICT`) on mismatch.
- **Required Constraints & Indexes:** `UNIQUE (attempt_id, scanner_engine, stage_order)`, `uq_stage_results_tenant_stage_composite`, `fk_findings_tenant_stage_composite`, `idx_findings_stage_scope`.
- **Unresolved:** Executable PL/pgSQL body **`NOT IMPLEMENTED`**.

### 3.2 `finalize_job_attempt()`
- **Inputs & Outputs:** `(p_job_id uuid, p_tenant_id uuid, p_attempt_id uuid, p_lease_id uuid, p_worker_id text, p_lease_version bigint) RETURNS TABLE(lifecycle_state text, completeness text, verdict text)`.
- **Transaction & Locking:** Caller transaction; locks `scan_jobs` (`IN_PROGRESS`, `FOR UPDATE`) → `scan_attempts` (`IN_PROGRESS`, `FOR UPDATE`) → `worker_leases` (`ACTIVE`, `lease_version`, `worker_id`, `lease_expiry > clock_timestamp()`, `FOR UPDATE`).
- **Tenant Isolation:** Verifies `app.current_tenant = p_tenant_id` (`42501`) + `FORCE RLS`.
- **Error & Verdict Behavior:** Rejects inactive/abandoned/stale attempt or fenced/expired lease (`P0001`). Evaluates `v_has_high_or_critical` across **all** attempts for `job_id`. Evaluates `completeness` over current `p_attempt_id` against `scan_jobs.stage_policy`: `REQUIRED` stages must have `status = 'COMPLETED'`, `input_hash = scan_jobs.file_hash`, `outcome = 'SUCCESS'` before `BENIGN`; `OPTIONAL` failures (`FAILED`/`TIMED_OUT`) do not block `COMPLETE`. Asserts `ROW_COUNT = 1` on `scan_attempts`, `scan_jobs`, and `worker_leases` (`RELEASED`).
- **Required Constraints & Indexes:** `scan_jobs.stage_policy`, `scanner_stage_results(attempt_id, scanner_engine, stage_order)`, `findings(tenant_id, job_id)`.
- **Unresolved:** Executable PL/pgSQL body **`NOT IMPLEMENTED`**; `SUSPICIOUS` SQL assignment path **`UNRESOLVED`** (`AUD-06` / Detection Policy Layer).

### 3.3 `cancel_scan_job()`
- **Inputs & Outputs:** `(p_job_id uuid, p_tenant_id uuid, p_reason text DEFAULT NULL) RETURNS TABLE(lifecycle_state text, completeness text, verdict text)`.
- **Transaction & Locking:** Caller transaction; locks `scan_jobs` (`FOR UPDATE`) → `upload_sessions` (if `SUBMITTED`/`UPLOADING`, `FOR UPDATE`) → `scan_attempts` (if `IN_PROGRESS`/`RETRY_PENDING`, `FOR UPDATE`) → `worker_leases` (if `IN_PROGRESS`/`RETRY_PENDING`, `FOR UPDATE`).
- **Tenant Isolation:** Verifies `app.current_tenant = p_tenant_id` (`42501`) + `FORCE RLS`.
- **Error & State Behavior:** Missing job or terminal `COMPLETED`/`FAILED` raises `P0001`. Already `CANCELLED` returns current state idempotently without altering `completed_at`. `SUBMITTED`/`UPLOADING` cancels `upload_sessions` and sets `CANCELLED`/`NOT_APPLICABLE`/`UNKNOWN`; `ACCEPTED`/`QUEUED` sets `CANCELLED`/`NOT_APPLICABLE`/`UNKNOWN`; `IN_PROGRESS`/`RETRY_PENDING` sets `CANCELLED`/`PARTIAL`, preserves `MALICIOUS` if confirmed findings exist (else `UNKNOWN`), marks open `scan_attempts` `CANCELLED` and active `worker_leases` `RECLAIMED`.
- **Required Constraints & Indexes:** `scan_jobs(tenant_id, job_id)`, `upload_sessions(tenant_id, job_id)`, `scan_attempts(tenant_id, job_id)`, `worker_leases(tenant_id, job_id)`.
- **Unresolved:** Executable PL/pgSQL body **`NOT IMPLEMENTED`**; exact persistence/storage of `p_reason` (e.g., `scan_jobs.error_message` vs `audit_events`) **`UNRESOLVED`** in Stage 10 contract.

### 3.4 `claim_worker_leases()`
- **Inputs & Outputs:** `(p_tenant_id uuid, num_jobs integer DEFAULT 1, p_worker_id text DEFAULT NULL, p_worker_node text DEFAULT NULL, lease_duration interval DEFAULT INTERVAL '5 minutes') RETURNS SETOF worker_leases`.
- **Transaction & Locking:** Per-tenant transaction; locks eligible `scan_jobs` (`tenant_id = p_tenant_id`, `lifecycle_state IN ('QUEUED','RETRY_PENDING')`, no `ACTIVE` lease, `FOR UPDATE OF j SKIP LOCKED`).
- **Tenant Isolation:** Verifies `p_tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid` (`42501`) + `FORCE RLS`. Worker discovers eligible tenants from non-RLS `tenants` in a separate read-only transaction.
- **Error & Retry Behavior:** Validates `num_jobs >= 1` and non-null worker params (`22023`). Updates `scan_jobs` (`IN_PROGRESS`, `completed_at = NULL`), inserts new `scan_attempts` (`attempt_number = retry_count + 1`, `status = 'IN_PROGRESS'`), inserts `worker_leases` (no `error_message` `NEW-01`, `timestamptz` `NEW-04`), asserting `ROW_COUNT = 1` on each.
- **Required Constraints & Indexes:** `idx_scan_jobs_tenant_lifecycle`, `uq_scan_attempts_one_in_progress`, `unique_active_lease_idx`.
- **Unresolved:** Executable PL/pgSQL body **`NOT IMPLEMENTED`**; `tenants.is_active` column confirmation for worker tenant discovery **`UNRESOLVED`** (`stage_10_implementation_readiness.md` §2.B).

### 3.5 `recover_expired_leases()`
- **Inputs & Outputs:** `(p_tenant_id uuid, p_max_retries integer DEFAULT 3) RETURNS SETOF text`.
- **Transaction & Locking:** Per-tenant transaction; locks `scan_jobs` (`IN_PROGRESS`, `FOR UPDATE OF j SKIP LOCKED`) → `scan_attempts` (`FOR UPDATE`) → `worker_leases` (`ACTIVE`, `lease_expiry < clock_timestamp()`, `FOR UPDATE`).
- **Tenant Isolation:** Verifies `p_tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid` (`42501`) + `FORCE RLS`.
- **Error & Retry Behavior:** Validates `p_max_retries >= 0` (`22023`). Re-checks state/expiry post-lock; marks lease `RECLAIMED`, closes open attempt `ABANDONED` (`ended_at = v_now`, never overwrites finalized attempts), updates `scan_jobs` (`RETRY_PENDING` + `retry_count + 1` + `completed_at = NULL` if `retry_count < p_max_retries`; else `FAILED`/`PARTIAL`, preserving `MALICIOUS` if findings exist, `completed_at = v_now`), asserting `ROW_COUNT = 1` on each. Returns job IDs via `RETURN NEXT` (`NEW-02`).
- **Required Constraints & Indexes:** `idx_worker_leases_expiry`, `idx_scan_jobs_tenant_lifecycle`, `uq_scan_attempts_one_in_progress`.
- **Unresolved:** Executable PL/pgSQL body **`NOT IMPLEMENTED`**; `tenants.is_active` lifecycle filter confirmation **`UNRESOLVED`**.

---

## 4. Configuration Defects Confirmed or Rejected

| File | Finding | Status | Resolution |
|---|---|---|---|
| `src/wryaith/core/config.py` | Duplicate `Settings` docstring, duplicate `Settings` fields (5 with defaults + 5 without defaults), and early `return Settings()` at line 44 making `_load_dotenv_if_present()` unreachable. | **CONFIRMED** | Removed duplicate docstring, duplicate field declarations, and dead `return Settings()`. `get_settings()` now loads `.env` and applies `os.getenv(name) or dotenv.get(name, default)` so OS environment variables take precedence over `.env`. |
| `alembic.ini` | Duplicate `prepend_sys_path` (`= .` then `= src`) and duplicate `sqlalchemy.url` (`= driver://user:pass@localhost/dbname` then blank `=`). | **CONFIRMED** | Removed `prepend_sys_path = .` (kept `prepend_sys_path = src`) and removed `sqlalchemy.url = driver://user:pass@localhost/dbname` (kept blank `sqlalchemy.url =` so `alembic/env.py` configures it dynamically). |
| `alembic/env.py` | Line 28 has `target_metadata = None` immediately overwritten by `target_metadata = Base.metadata` on line 29. | **CONFIRMED (Harmless)** | Left untouched; `Base.metadata` is active and valid. |

---

## 5. Exact Files Changed and Reasons

1. [config.py](file:///D:/Wryaith/src/wryaith/core/config.py) (**`IMPLEMENTED` & `TESTED`**): Removed duplicate `Settings` fields/docstring and early `return Settings()` so `get_settings()` properly loads `.env` with OS environment-variable precedence.
2. [alembic.ini](file:///D:/Wryaith/alembic.ini) (**`IMPLEMENTED` & `TESTED`**): Removed redundant `prepend_sys_path = .` and placeholder `sqlalchemy.url = driver://user:pass@localhost/dbname`, preserving dynamic URL configuration in `alembic/env.py`.
3. [stage_11e0r_reconciliation_review_report.md](file:///D:/Wryaith/Final%20Output/Stage%2011%20Database%20Implementation/stage_11e0r_reconciliation_review_report.md) (**`IMPLEMENTED`**): This Stage 11E-0R review report.

*(Zero SQL scripts, ORM models, Alembic migrations, Docker configs, or PostgreSQL objects were created or modified.)*

---

## 6. Test and Validation Results

All checks were executed after the final edits to `config.py` and `alembic.ini` using `D:\Wryaith\.venv\Scripts\python.exe` (note: sandboxed TCP to `127.0.0.1:5432` and `anyio` socketpair were blocked by the Windows sandbox, so DB/pytest commands were executed outside the sandbox without modifying any DB state):

| Check | Command | Observed Result | Status |
|---|---|---|---|
| **Pytest Suite** | `D:\Wryaith\.venv\Scripts\python.exe -m pytest D:\Wryaith\tests -v` | `tests/test_health.py::test_app_import_and_health_route PASSED`, `1 passed in 0.22s` | **`TESTED` (PASS)** |
| **Alembic CLI** | `python -m alembic current`, `heads`, `history` | `Context impl PostgresqlImpl.`, `Will assume transactional DDL.`, empty `heads` and `history` | **`TESTED` (PASS)** |
| **SQLAlchemy Connectivity & DB State** | `build_engine(get_settings()).connect()` + `SHOW server_version` + `SELECT count(1) FROM information_schema.tables WHERE table_schema = current_schema()` | `masked_url: postgresql+psycopg://wryaith_admin:***@127.0.0.1:5432/wryaith_dev`, `pg_version: 16.16`, `public_tables: 0` | **`TESTED` (PASS, DB Unchanged)** |
| **Env Precedence** | `$env:WRYAITH_ENV='staging'` + `get_settings()` | `env_override: staging`, `has_db_url: True` (zero secrets printed) | **`TESTED` (PASS)** |

---

## 7. Remaining Unresolved Requirements

1. **Supporting Tables Full `CREATE TABLE` DDL (`NOT IMPLEMENTED`):** Exact column types, nullability, and `CHECK` constraints for `roles`, `users`, `api_keys`, `devices`, `investigations`, `reports`, and `audit_events` must be finalized before ORM/migration authoring.
2. **Executable PL/pgSQL Function Bodies (`NOT IMPLEMENTED`):** Behavioral contracts for the 5 functions must be translated into executable PL/pgSQL.
3. **`tenants.is_active` Confirmation (`UNVERIFIED`):** Confirm `is_active BOOLEAN NOT NULL DEFAULT TRUE` on `tenants` for worker tenant discovery (`Previous architecture files.md` line 639 vs `architecture.md` §13.1).
4. **`cancel_scan_job(p_reason)` Storage (`UNRESOLVED`):** Confirm whether `p_reason` is persisted to `scan_jobs.error_message` or `audit_events`.
5. **Non-Superuser Role Provisioning (`NOT IMPLEMENTED`):** Provision `wryaith_app`, `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`, non-owner), `wryaith_maint`, and `wryaith_maint_user`.
6. **Deferred Items (`DEFERRED`):** `DEC-P013`, `DEC-XGB-THRESH`, retention-policy schema, `AUD-06` (`SUSPICIOUS` Detection Policy Layer), `AUD-07`.

---

## 8. Explicit Readiness Recommendation for Stage 11E-1

**Status: `READY FOR STAGE 11E-1` (Controlled Schema & ORM Authoring)**

The repository configuration (`config.py`, `alembic.ini`, `alembic/env.py`, `base.py`, `session.py`), virtual environment (`D:\Wryaith\.venv`), and PostgreSQL `16.16` instance are verified and clean. Stage 11E-1 should proceed in order:
1. Provision `wryaith_app` / `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`) and `wryaith_maint` roles.
2. Lock exact column types/`CHECK`s for the 7 supporting tables and `tenants.is_active`.
3. Implement SQLAlchemy 2.x ORM models and ordered Phase 1 Alembic migration(s) for all 20 tables, triggers, and 16-table `FORCE RLS` policies, followed by Phase 2 PL/pgSQL functions and the `PG-01`–`PG-11` validation gate.

