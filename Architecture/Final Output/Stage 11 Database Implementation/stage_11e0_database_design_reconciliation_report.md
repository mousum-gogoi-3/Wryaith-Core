# Wryaith — Stage 11E-0: Database Design Reconciliation Report

**Date:** 2026-11-30  
**Workspace Root:** `D:\Wryaith`  
**Stage:** Stage 11E-0 — Pre-Implementation Database Design Reconciliation (Documentation & Technical Review Only)  
**Overall Design Baseline:** `S10-01`–`S10-05` Option A **`APPROVED`** (2026-11-29) | Schema, ORM, Migrations & PL/pgSQL **`NOT IMPLEMENTED`** | `PG-01`–`PG-11` **`NOT EXECUTED`**

> [!IMPORTANT]
> This is a **documentation and technical review** deliverable only. No SQL files, Alembic migrations, ORM models, Python application code, or PostgreSQL database objects were created or modified during Stage 11E-0.

---

## 1. Documents Reviewed and Exact Paths

All source documents and repository configuration files were read directly under `D:\Wryaith`:

| Category | Document / File | Exact Path |
|---|---|---|
| **Architecture Baseline** | Consolidated System Architecture (v2.1) | [architecture.md](file:///D:/Wryaith/Final%20Output/architecture.md) |
| **Stage 9 Audit** | Independent Final Architecture Audit Report | [stage_9_final_architecture_audit_report.md](file:///D:/Wryaith/Final%20Output/Stage%209%20Independent%20Architecture%20Audit/stage_9_final_architecture_audit_report.md) |
| **Stage 10 Contract** | PostgreSQL 16 Database Contract Design & Gap Resolution | [stage_10_database_contract_report.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) |
| **Stage 10 Readiness** | Implementation Readiness & Pre-Implementation Handoff | [stage_10_implementation_readiness.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) |
| **Stage 10 Decisions** | Stage 10 User Decision Sheet (`S10-01`–`S10-05`) | [stage_10_user_decision_sheet.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) |
| **Stage 10M / 10N / 10P** | `S10-04` Technical Resolution, Integrity Corrections & `S10-05` Handoff | [stage_10m_s10_04_technical_resolution_report.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10m_s10_04_technical_resolution_report.md), [stage_10n_s10_04_integrity_correction_report.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10n_s10_04_integrity_correction_report.md), [stage_10p_s10_05_approval_and_database_implementation_handoff_report.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10p_s10_05_approval_and_database_implementation_handoff_report.md) |
| **Stage 11A–11D** | Environment Audit, Repo Bootstrap, PG 16 Setup, Alembic Init | [stage_11a_environment_and_repository_audit.md](file:///D:/Wryaith/Final%20Output/Stage%2011%20Database%20Implementation/stage_11a_environment_and_repository_audit.md), [stage_11b_repository_and_environment_bootstrap_report.md](file:///D:/Wryaith/Final%20Output/Stage%2011%20Database%20Implementation/stage_11b_repository_and_environment_bootstrap_report.md), [stage_11c_postgresql_environment_setup_report.md](file:///D:/Wryaith/Final%20Output/Stage%2011%20Database%20Implementation/stage_11c_postgresql_environment_setup_report.md), [stage_11d_alembic_initialization_report.md](file:///D:/Wryaith/Final%20Output/Stage%2011%20Database%20Implementation/stage_11d_alembic_initialization_report.md) |
| **PRD & Baseline DDL** | Product Requirements Document & Previous Architecture DDL | [prd.md](file:///D:/Wryaith/PRD/prd.md), [Previous architecture files.md](file:///D:/Wryaith/Previous%20Architecture/Previous%20architecture%20files.md) |
| **Repo & Alembic Config** | Alembic, SQLAlchemy Metadata, Settings, Compose, App, Tests | [alembic.ini](file:///D:/Wryaith/alembic.ini), [env.py](file:///D:/Wryaith/alembic/env.py), [base.py](file:///D:/Wryaith/src/wryaith/database/base.py), [session.py](file:///D:/Wryaith/src/wryaith/database/session.py), [config.py](file:///D:/Wryaith/src/wryaith/core/config.py), [pyproject.toml](file:///D:/Wryaith/pyproject.toml), [docker-compose.yml](file:///D:/Wryaith/docker-compose.yml), [app.py](file:///D:/Wryaith/src/wryaith/api/app.py), [test_health.py](file:///D:/Wryaith/tests/test_health.py) |

*(Note: Stage 10 and Stage 11A–11D reports reference `D:\Wryaith New` in their internal text; all documentation and application source files are consolidated under `D:\Wryaith`.)*

---

## 2. Approved Decisions Verification

### 2.1 Stage 10 Decisions (`S10-01`–`S10-05`) & Prior Locked Baseline

| Decision / Rule | Design Status | Implementation Status | Consistency Verification |
|---|---|---|---|
| **`S10-01` (`AUD-01`) — Option A: Full Contract Adoption** | **`APPROVED`** | **`NOT IMPLEMENTED`** | Verified consistent across `stage_10_database_contract_report.md` (§2–§3), `stage_10_user_decision_sheet.md` (§3), and `stage_10_implementation_readiness.md` (§2.A). |
| **`S10-02` (`AUD-02`) — Option A: Explicit Finding Provenance (5-Col Composite FK)** | **`APPROVED`** | **`NOT IMPLEMENTED`** | `fk_findings_tenant_stage_composite` `(tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order) -> scanner_stage_results` (`ON DELETE RESTRICT`) replaces `S10-01`'s 3-column `fk_findings_attempt_stage` on implementation. Consistent across all Stage 10 docs. |
| **`S10-03` (`AUD-03`) — Option A: Remove `DELETED` from `scan_jobs` Lifecycle** | **`APPROVED`** | **`NOT IMPLEMENTED`** | `'DELETED'` removed from `scan_jobs.lifecycle_state` (and deprecated `scan_jobs.status`), retained only on `staging_files.status`. Supersedes `architecture.md` v2.1 §12.1 line 278. |
| **`S10-04` (`AUD-04`) — Option A: Full Supporting-Table Adoption (9 → 16 RLS Tables)** | **`APPROVED`** | **`NOT IMPLEMENTED`** | Expands `FORCE ROW LEVEL SECURITY` to 16 tenant tables + global `SELECT`-only `roles`; includes Option 1A API-key pre-auth, `users.role_id`, `investigations` 3-col FK, `reports` 3-col FK + Option 4A nullable `investigation_id`, append-only `audit_events`. |
| **`S10-05` (`AUD-05`) — Option A: Explicit Scanner Outcome Mapping** | **`APPROVED`** | **`NOT IMPLEMENTED`** | `SUCCESS` → `COMPLETED`, `ERROR` → `FAILED`, `TIMEOUT` → `TIMED_OUT`. Resolves conflict between `architecture.md` §10.1 (`TIMEOUT` → `FAILED`) and §14.3 (`TIMEOUT` → `TIMED_OUT`). |
| **Tenant Context (`app.current_tenant`)** | **`APPROVED`** | **`NOT IMPLEMENTED`** (DB) / Placeholder in `session.py` | Transaction-local `SET LOCAL app.current_tenant` / `set_config('app.current_tenant', :tenant_id, true)` with `NULLIF(current_setting('app.current_tenant', true), '')::uuid`. Verified in `architecture.md` §14.1, Stage 10 docs, and `session.py` (`TENANT_GUC_NAME = "app.current_tenant"`). |
| **`FORCE ROW LEVEL SECURITY` & Non-Privileged Role** | **`APPROVED`** | **`NOT IMPLEMENTED`** | Application role (`wryaith_app_user`) must be `NOSUPERUSER`, `NOBYPASSRLS`, non-owner. Currently only `wryaith_admin` superuser exists in local PG 16 (Stage 11C). |
| **Prior Stage 8 / 7A Baseline (`DEC-2A..2D`, `DEC-GAP01`, `DEC-CLAM`, `DEC-WIN`, `DEC-PGSQL`, `DEC-XGB`)** | **`APPROVED`** | **`NOT IMPLEMENTED`** / **`NOT EXECUTED`** | Preserved intact; `commit_job_results()` remains `SUPERSEDED`. |
| **`DEC-P013`, `DEC-XGB-THRESH`, Retention Schema** | **`DEFERRED`** | **`NOT IMPLEMENTED`** | Explicitly preserved as `DEFERRED`. |

### 2.2 Cross-Document Discrepancies Identified (No Contradictions to Approved Decisions)

1. **`architecture.md` v2.1 Predates Stage 10 Approvals:** `architecture.md` v2.1 (Stage 8) still lists `DELETED` in `scan_jobs.lifecycle_state` (§12.1), states `findings` lacks `stage_order` (§12.3), maps `TIMEOUT` → `FAILED` (§10.1), and counts 9 RLS tables (§13.1/§14.2). Stage 10 `S10-01`–`S10-05` (`APPROVED`) formally supersede those specific points.
2. **Legacy DDL in `Previous architecture files.md`:** Contains pre-Stage 10 table DDL (including `DELETED` on `scan_jobs`, single-column `REFERENCES staging_files(staging_id)` / `upload_sessions(session_id)`, and `SUPERSEDED` `commit_job_results()`). Must **not** be copied verbatim without applying Stage 10 corrections.
3. **Historical `PROPOSED` Labels in `stage_10_database_contract_report.md`:** Sub-headings in §2.4 and §6.2 retain historical `PROPOSED` markers from Stage 10A/10B, while the document header and `stage_10p` confirm `S10-01`–`S10-05` Option A are **`APPROVED`** (2026-11-29).
4. **Repository Configuration Hygiene (`Stage 11D`):** `src/wryaith/core/config.py` contains duplicate `Settings` dataclass fields and an early `return Settings()` at line 44 that bypasses `_load_dotenv_if_present()`; `alembic.ini` contains duplicate `prepend_sys_path` and `sqlalchemy.url` keys. (Observed during read-only inspection; not modified.)

---

## 3. Canonical Table Inventory

All **20** canonical V1 tables (**16** RLS-protected tenant-scoped tables + **4** non-RLS global/root tables) are **`NOT IMPLEMENTED`** in PostgreSQL 16 and have **`NOT CREATED`** SQLAlchemy ORM models or Alembic migrations.

| # | Table Name | Scope / RLS | Design Status | Implementation Status | DDL Source & Key Notes |
|---|---|---|---|---|---|
| 1 | `tenants` | Root directory (No RLS) | **`APPROVED`** | **`NOT IMPLEMENTED`** | `Previous architecture files.md` (lines 635–640). Note: `is_active` column confirmation needed for worker discovery (see §8). |
| 2 | `roles` | Global catalog (No RLS) | **`APPROVED`** (`S10-04` Opt A) | **`NOT IMPLEMENTED`** | Column spec in `stage_10_database_contract_report.md` §6.2; `SELECT`-only for `wryaith_app_user`; full `CREATE TABLE` DDL needed (§8). |
| 3 | `stage_policy` | Global catalog (No RLS) | **`APPROVED`** (`S10-01` Opt A) | **`NOT IMPLEMENTED`** | Full DDL in `stage_10_database_contract_report.md` §2.1. |
| 4 | `model_versions` | Global ML registry (No RLS) | **`APPROVED`** (`S10-01` Opt A) | **`NOT IMPLEMENTED`** | Full DDL in `stage_10_database_contract_report.md` §2.3. |
| 5 | `batches` | Tenant (`FORCE RLS`) | **`APPROVED`** (`S10-04` Opt A) | **`NOT IMPLEMENTED`** | Baseline DDL in `Previous architecture files.md` (lines 642–653) + `FORCE RLS` (`S10-04`). |
| 6 | `users` | Tenant (`FORCE RLS`) | **`APPROVED`** (`S10-04` Opt A) | **`NOT IMPLEMENTED`** | Column/FK spec in Stage 10 §6.2–6.3 (`role_id` FK `ON DELETE RESTRICT`); full `CREATE TABLE` DDL needed (§8). |
| 7 | `api_keys` | Tenant (`FORCE RLS`) | **`APPROVED`** (`S10-04` Opt A, Opt 1A) | **`NOT IMPLEMENTED`** | Column/constraint spec in Stage 10 §6.2–6.3 (`UNIQUE (tenant_id, key_prefix)`, `key_hash CHAR(64)`); full `CREATE TABLE` DDL needed (§8). |
| 8 | `devices` | Tenant (`FORCE RLS`) | **`APPROVED`** (`S10-04` Opt A) | **`NOT IMPLEMENTED`** | Column spec in Stage 10 §6.2; full `CREATE TABLE` DDL needed (§8). |
| 9 | `scan_jobs` | Tenant (`FORCE RLS`) | **`APPROVED`** (Baseline + `S10-01` + `S10-03`) | **`NOT IMPLEMENTED`** | Baseline DDL + `accepted_at`, `stage_policy_id`, `stage_policy_version`, `stage_policy`, `chk_scan_jobs_policy_*`, remove `'DELETED'`, `NEW-07` indexes. |
| 10 | `scan_attempts` | Tenant (`FORCE RLS`) | **`APPROVED`** (`S10-01` + `S10-04`) | **`NOT IMPLEMENTED`** | Full DDL in Stage 10 §2.2 + `uq_scan_attempts_tenant_job_attempt` (`S10-04`). |
| 11 | `upload_sessions` | Tenant (`FORCE RLS`) | **`APPROVED`** (Baseline) | **`NOT IMPLEMENTED`** | Baseline DDL in `Previous architecture files.md` (lines 810–833). |
| 12 | `upload_chunks` | Tenant (`FORCE RLS`) | **`APPROVED`** (Baseline + Issue #20) | **`NOT IMPLEMENTED`** | Baseline DDL minus redundant single-column `REFERENCES upload_sessions(session_id)`; requires `btree_gist`. |
| 13 | `worker_leases` | Tenant (`FORCE RLS`) | **`APPROVED`** (Baseline + `S10-01`) | **`NOT IMPLEMENTED`** | Baseline DDL + `attempt_id UUID NOT NULL` FK `(tenant_id, attempt_id) -> scan_attempts`. |
| 14 | `staging_files` | Tenant (`FORCE RLS`) | **`APPROVED`** (Baseline + `NEW-05`) | **`NOT IMPLEMENTED`** | Baseline DDL + `'RESTORED'` in `status CHECK`. |
| 15 | `scanner_stage_results` | Tenant (`FORCE RLS`) | **`APPROVED`** (Baseline + `S10-01`/`S10-02`/`S10-05`) | **`NOT IMPLEMENTED`** | Baseline DDL + `attempt_id`, `UNIQUE (attempt_id, scanner_engine, stage_order)`, `uq_stage_results_tenant_stage_composite`, extended `status CHECK` (`TIMED_OUT`, `SKIPPED`, `UNAVAILABLE`), `ON DELETE SET NULL (staging_id)`, remove single-col `staging_id` FK. |
| 16 | `findings` | Tenant (`FORCE RLS`) | **`APPROVED`** (Baseline + `S10-01`/`S10-02`) | **`NOT IMPLEMENTED`** | Baseline DDL + `attempt_id`, `stage_order`, `stage_result_id`, 5-col `fk_findings_tenant_stage_composite` (`ON DELETE RESTRICT`), `ON DELETE SET NULL (staging_id)`. |
| 17 | `investigations` | Tenant (`FORCE RLS`) | **`APPROVED`** (`S10-04` Opt A) | **`NOT IMPLEMENTED`** | Spec in Stage 10 §6.2–6.3 (`fk_investigations_tenant_job_attempt`, `uq_investigations_tenant_job_inv`); full `CREATE TABLE` DDL needed (§8). |
| 18 | `reports` | Tenant (`FORCE RLS`) | **`APPROVED`** (`S10-04` Opt A, Opt 4A) | **`NOT IMPLEMENTED`** | Spec in Stage 10 §6.2–6.3 (`investigation_id UUID NULL`, `fk_reports_tenant_job`, `fk_reports_tenant_job_inv`); full `CREATE TABLE` DDL needed (§8). |
| 19 | `scan_results_cache` | Tenant (`FORCE RLS`) | **`APPROVED`** (Baseline) | **`NOT IMPLEMENTED`** | Baseline DDL in `Previous architecture files.md` (lines 731–749). |
| 20 | `audit_events` | Tenant (`FORCE RLS`) | **`APPROVED`** (`S10-04` Opt A) | **`NOT IMPLEMENTED`** | Spec in Stage 10 §6.2–6.3 (append-only); full `CREATE TABLE` DDL needed (§8). |

*Deferred / Out-of-Scope Tables:* `rule_versions` (PRD §15.1, `PROPOSED`), `jwt_revoked_tokens` (`architecture.md` §15.3, `PROPOSED`), and retention-policy tables (`DEFERRED`) are not part of the 20-table Stage 10 baseline.

---

## 4. Canonical Function and Trigger Inventory

### 4.1 PL/pgSQL Functions

| Object | Design Status | Implementation Status | Security & Locking Contract |
|---|---|---|---|
| `record_stage_result(...) RETURNS uuid` | **`APPROVED`** (Behavioral Contract, `S10-01`/`S10-02`/`S10-05`) | **`NOT IMPLEMENTED`** (No executable SQL body) | `SECURITY INVOKER`; `app.current_tenant = p_tenant_id` (`42501`); lock `scan_jobs -> scan_attempts -> worker_leases`; validate Structure A/B, dup `evidence_id` (`22023`), `ON CONFLICT DO NOTHING`, exhaustive `IS NOT DISTINCT FROM` replay check scoped to `(tenant_id, attempt_id, scanner_engine, stage_order)`, `P0001` on conflict; maps `SUCCESS/ERROR/TIMEOUT` → `COMPLETED/FAILED/TIMED_OUT`. |
| `finalize_job_attempt(...) RETURNS TABLE(lifecycle_state, completeness, verdict)` | **`APPROVED`** (Behavioral Contract, `S10-01`/`S10-05`) | **`NOT IMPLEMENTED`** (No executable SQL body) | `SECURITY INVOKER`; `app.current_tenant = p_tenant_id` (`42501`); lock `scan_jobs -> scan_attempts -> worker_leases`; `v_has_high_or_critical` across all attempts; `completeness` over current `attempt_id` (`REQUIRED` stages `COMPLETED`, `input_hash = file_hash`, `outcome = 'SUCCESS'`); `ROW_COUNT = 1` on `scan_attempts`, `scan_jobs`, `worker_leases` (`RELEASED`). |
| `cancel_scan_job(...) RETURNS TABLE(lifecycle_state, completeness, verdict)` | **`APPROVED`** (Behavioral Contract, `S10-01`) | **`NOT IMPLEMENTED`** (No executable SQL body) | `SECURITY INVOKER`; `app.current_tenant = p_tenant_id` (`42501`); lock `scan_jobs -> upload_sessions -> scan_attempts -> worker_leases`; idempotent on `CANCELLED`; `P0001` on `COMPLETED`/`FAILED`; preserves `MALICIOUS` if findings exist. |
| `claim_worker_leases(...) RETURNS SETOF worker_leases` | **`APPROVED`** (Behavioral Contract, `S10-01`) | **`NOT IMPLEMENTED`** (No executable SQL body) | `SECURITY INVOKER`; per-tenant `p_tenant_id` (`42501`); `FOR UPDATE OF j SKIP LOCKED`; updates `scan_jobs` (`IN_PROGRESS`, `completed_at = NULL`), inserts new `scan_attempts`, inserts `worker_leases` (no `error_message` `NEW-01`, `timestamptz` `NEW-04`); `ROW_COUNT = 1` assertions. |
| `recover_expired_leases(...) RETURNS SETOF text` | **`APPROVED`** (Behavioral Contract, `S10-01`) | **`NOT IMPLEMENTED`** (No executable SQL body) | `SECURITY INVOKER`; per-tenant `p_tenant_id` (`42501`); `FOR UPDATE OF j SKIP LOCKED` → `scan_attempts` → `worker_leases`; lease `RECLAIMED`, attempt `ABANDONED`, job `RETRY_PENDING` or `FAILED`/`PARTIAL`; `RETURN NEXT` (`NEW-02`). |
| `commit_job_results(...)` | **SUPERSEDED** (`DEC-GAP01`) | Do not implement | Replaced by `record_stage_result()` + `finalize_job_attempt()`. |

### 4.2 Triggers

| Trigger | Table | Timing / Event | Design Status | Implementation Status | Purpose |
|---|---|---|---|---|---|
| `stage_policy` immutability trigger | `stage_policy` | `BEFORE UPDATE` | **`APPROVED`** (`S10-01`) | **`NOT IMPLEMENTED`** | Rejects mutations to `policy_id`, `policy_version`, `policy_name`, `required_engines`, `optional_engines`, `disabled_engines`, `created_at`; allows `is_active` updates only. |
| `scan_jobs` post-acceptance trigger | `scan_jobs` | `BEFORE INSERT OR UPDATE` | **`APPROVED`** (`S10-01`) | **`NOT IMPLEMENTED`** | Enforces `chk_scan_jobs_policy_tuple` / `chk_scan_jobs_policy_at_accepted`; raises `P0001` if `OLD.accepted_at IS NOT NULL` and `accepted_at`, `stage_policy_id`, `stage_policy_version`, or `stage_policy` is modified. |
| `audit_events` append-only trigger | `audit_events` | `BEFORE UPDATE OR DELETE` | **`APPROVED`** (`S10-04`) | **`NOT IMPLEMENTED`** | Raises `SQLSTATE '42501'` to enforce append-only immutability at DB layer. |

---

## 5. Constraints and Index Requirements

All constraints and indexes below are **`APPROVED`** (design) and **`NOT IMPLEMENTED`**:

- **Extensions & Sequences:** `CREATE EXTENSION IF NOT EXISTS btree_gist;`, `CREATE EXTENSION IF NOT EXISTS pgcrypto;`, `CREATE SEQUENCE lease_version_seq START 1;`.
- **Composite Unique Keys (Supporting FKs & Idempotency):**
  - `batches`: `UNIQUE (tenant_id, batch_id)`
  - `scan_jobs`: `UNIQUE (tenant_id, job_id)`, `UNIQUE (tenant_id, idempotency_key)`
  - `scan_attempts`: `UNIQUE (job_id, attempt_number)`, `UNIQUE (tenant_id, attempt_id)`, `uq_scan_attempts_tenant_job_attempt UNIQUE (tenant_id, job_id, attempt_id)`
  - `scanner_stage_results`: `UNIQUE (attempt_id, scanner_engine, stage_order)`, `uq_stage_results_tenant_stage_composite UNIQUE (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)`
  - `upload_sessions`: `UNIQUE (tenant_id, session_id)`
  - `upload_chunks`: `UNIQUE (session_id, chunk_index)` + GiST `EXCLUDE USING gist (session_id WITH =, int8range(chunk_offset, chunk_offset + chunk_size, '[)') WITH &&)`
  - `stage_policy`: `PRIMARY KEY (policy_id, policy_version)`, `UNIQUE (policy_name, policy_version)`
  - `model_versions`: `UNIQUE (model_name, model_version)`
  - `users`: `UNIQUE (tenant_id, email)`, `UNIQUE (tenant_id, user_id)`
  - `api_keys`: `UNIQUE (tenant_id, key_prefix)`, `UNIQUE (key_hash)`
  - `devices`: `UNIQUE (tenant_id, device_id)`
  - `investigations`: `uq_investigations_tenant_job_inv UNIQUE (tenant_id, job_id, investigation_id)`
- **Critical Composite Foreign Keys:**
  - `scan_jobs(stage_policy_id, stage_policy_version)` → `stage_policy` (`ON DELETE RESTRICT`)
  - `scan_jobs(tenant_id, batch_id)` → `batches` (`ON DELETE SET NULL (batch_id)`)
  - `scan_attempts(tenant_id, job_id)` → `scan_jobs` (`ON DELETE CASCADE`)
  - `worker_leases(tenant_id, attempt_id)` → `scan_attempts` & `(tenant_id, job_id)` → `scan_jobs` (`ON DELETE CASCADE`)
  - `scanner_stage_results(tenant_id, attempt_id)` → `scan_attempts`, `(tenant_id, job_id)` → `scan_jobs` (`ON DELETE CASCADE`), `(tenant_id, staging_id)` → `staging_files` (`ON DELETE SET NULL (staging_id)`)
  - `findings(tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)` → `scanner_stage_results` (`ON DELETE RESTRICT`), `(tenant_id, attempt_id)` → `scan_attempts`, `(tenant_id, job_id)` → `scan_jobs`, `(tenant_id, staging_id)` → `staging_files` (`ON DELETE SET NULL (staging_id)`)
  - `investigations(tenant_id, job_id, attempt_id)` → `scan_attempts` (`ON DELETE RESTRICT`)
  - `reports(tenant_id, job_id)` → `scan_jobs` (`ON DELETE RESTRICT`) & `(tenant_id, job_id, investigation_id)` → `investigations` (`ON DELETE RESTRICT`, `MATCH SIMPLE`)
  - `api_keys(tenant_id, user_id)` → `users`; `users(role_id)` → `roles` (`ON DELETE RESTRICT`)
- **Required Indexes:**
  - Partial unique indexes: `uq_scan_attempts_one_in_progress ON scan_attempts(job_id) WHERE status = 'IN_PROGRESS'`; `idx_model_versions_one_active ON model_versions(model_name) WHERE deployment_status = 'ACTIVE'`; `unique_active_lease_idx ON worker_leases(job_id) WHERE lease_status = 'ACTIVE'`.
  - Query/performance indexes: `idx_scan_jobs_tenant_lifecycle ON scan_jobs(tenant_id, lifecycle_state)`; `idx_scan_jobs_idem_lifecycle ON scan_jobs(tenant_id, idempotency_key) WHERE lifecycle_state IN ('SUBMITTED','UPLOADING','ACCEPTED','QUEUED')`; `idx_findings_stage_scope ON findings(tenant_id, attempt_id, scanner_engine, stage_order)`; `audit_events(tenant_id, created_at DESC)`; plus baseline indexes from `Previous architecture files.md` (lines 939–950).

---

## 6. RLS and Permission Requirements

- **16 RLS-Protected Tenant Tables (`APPROVED` `S10-04`, `NOT IMPLEMENTED`):** `scan_jobs`, `scan_attempts`, `findings`, `scanner_stage_results`, `upload_sessions`, `upload_chunks`, `staging_files`, `worker_leases`, `scan_results_cache`, `batches`, `users`, `api_keys`, `devices`, `investigations`, `reports`, `audit_events`.
  - All 16 must have `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY`.
  - Policy predicate: `tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid`.
  - `audit_events` uses `SELECT` and `INSERT` RLS policies only (no `UPDATE`/`DELETE` policies). All other 15 use `FOR ALL` (`USING` + `WITH CHECK`). Never add `USING (true)` policies.
- **4 Non-RLS Tables:** `tenants`, `roles`, `stage_policy`, `model_versions`.
- **Role & Privilege Separation (`APPROVED`, `NOT IMPLEMENTED`):**
  - `wryaith_app` (`NOLOGIN`) + `wryaith_app_user` (`LOGIN`, member of `wryaith_app`, **`NOSUPERUSER`**, **`NOBYPASSRLS`**, **not table owner**).
  - `wryaith_maint` (`NOLOGIN WITH BYPASSRLS`) + `wryaith_maint_user` (activated only via `SET ROLE wryaith_maint;` for maintenance).
  - Table-specific restrictions for `wryaith_app`/`wryaith_app_user`: `SELECT`-only on `tenants` and `roles`; `SELECT, INSERT` (`REVOKE UPDATE, DELETE, TRUNCATE`) on `audit_events`; `SELECT, INSERT` on `reports`; `SELECT, INSERT, UPDATE` (no `DELETE`) on `investigations`.

---

## 7. Migration Dependency Order

For a fresh PostgreSQL 16 installation via Alembic (`NOT CREATED`):

1. **Roles & Privileges Bootstrap (DBA / Init):** Provision `wryaith_app`, `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`), `wryaith_maint`, `wryaith_maint_user` (table/schema owner separate from `wryaith_app_user`).
2. **Extensions & Sequences:** `btree_gist`, `pgcrypto`, `lease_version_seq`.
3. **Non-RLS Root & Global Catalog Tables:** `tenants`, `roles`, `stage_policy`, `model_versions`.
4. **Tier-1 Tenant Tables:** `batches`, `users` (depends on `tenants`, `roles`), `devices` (depends on `tenants`).
5. **Tier-2 Tenant Tables:** `api_keys` (depends on `users`), `scan_jobs` (depends on `tenants`, `batches`, `stage_policy`), `scan_results_cache` (depends on `tenants`).
6. **Tier-3 Tenant Tables:** `scan_attempts` (depends on `scan_jobs`), `upload_sessions` (depends on `scan_jobs`).
7. **Tier-4 Tenant Tables:** `upload_chunks` (depends on `upload_sessions`), `worker_leases` (depends on `scan_jobs`, `scan_attempts`).
8. **Tier-5 Tenant Tables:** `staging_files` (depends on `upload_sessions`, `scan_jobs`, `worker_leases`).
9. **Tier-6 Tenant Tables:** `scanner_stage_results` (depends on `scan_jobs`, `scan_attempts`, `staging_files`).
10. **Tier-7 Tenant Tables:** `findings` (depends on `scanner_stage_results`, `scan_attempts`, `scan_jobs`, `staging_files`).
11. **Tier-8 Tenant Tables:** `investigations` (depends on `scan_attempts`), `reports` (depends on `scan_jobs`, `investigations`), `audit_events` (depends on `tenants`).
12. **Triggers, RLS (`ENABLE` + `FORCE` + `CREATE POLICY`), Grants/Revokes & Indexes:** Applied across all 16 RLS tables and 4 global tables.
13. **PL/pgSQL Functions:** `record_stage_result()`, `finalize_job_attempt()`, `cancel_scan_job()`, `claim_worker_leases()`, `recover_expired_leases()`.
14. **Initial Seed Data:** Baseline `roles` rows and initial `stage_policy` Profile B version.

*(Note: Historical non-empty databases require `Issue #16` nullable-first backfill gates before `SET NOT NULL` and `VALIDATE CONSTRAINT`.)*

---

## 8. Unresolved Technical Gaps

1. **Supporting Tables Full `CREATE TABLE` DDL (`NOT IMPLEMENTED` / Incomplete Detail):** `stage_10_database_contract_report.md` §6.2 specifies key columns, FKs, and constraints for `users`, `roles`, `api_keys`, `devices`, `investigations`, `reports`, and `audit_events`, but does **not** provide full `CREATE TABLE` DDL (e.g., exact `CHECK` enum values for `devices.status`, `investigations.status`, `reports.format`, `audit_events.actor_type`, and exact column nullability/defaults). *Recommendation:* Finalize exact DDL for all 7 tables in Stage 11E-1 before generating ORM models/migrations.
2. **Executable PL/pgSQL Function Bodies (`NOT IMPLEMENTED`):** Stage 10 §3.2 provides behavioral contracts, signatures, lock orders, and `SQLSTATE` rules, not executable PL/pgSQL bodies. *Recommendation:* Author and unit-test executable PL/pgSQL functions in Phase 2 after Phase 1 DDL.
3. **`tenants` Active/Status Column Confirmation (`UNVERIFIED`):** `stage_10_implementation_readiness.md` §2.B notes that worker tenant discovery must confirm lifecycle/status filtering against canonical `tenants` DDL (`Previous architecture files.md` line 639 defines `is_active BOOLEAN DEFAULT TRUE`, whereas `architecture.md` §13.1 only names `name`). *Recommendation:* Explicitly adopt `is_active BOOLEAN NOT NULL DEFAULT TRUE` on `tenants` in Stage 11E-1.
4. **Stage 11B/11D Config Bugs (`config.py` & `alembic.ini`):** `src/wryaith/core/config.py` has duplicate `Settings` fields and an early `return Settings()` at line 44 before `_load_dotenv_if_present()`; `alembic.ini` has duplicate `prepend_sys_path` and `sqlalchemy.url` keys. *Recommendation:* Clean up both files at the start of Stage 11E-1 before running Alembic migrations.
5. **Non-Superuser Role Provisioning (`NOT IMPLEMENTED`):** Local PostgreSQL 16 (Stage 11C) currently only has `wryaith_admin` (superuser). `wryaith_app`, `wryaith_app_user`, `wryaith_maint`, and `wryaith_maint_user` must be provisioned before `PG-01`–`PG-11` testing.
6. **Deferred Items (`DEFERRED` / Out of Scope):** `DEC-P013`, `DEC-XGB-THRESH`, retention-policy schema, `rule_versions`, `jwt_revoked_tokens`, `AUD-06`, and `AUD-07` remain deferred/unimplemented.

---

## 9. `AUD-01` Resolution Status

`AUD-01` is **`APPROVED` at the design level (`S10-01` Option A, 2026-11-29)** and **`NOT IMPLEMENTED` / `NOT EXECUTED` at the database level**:

| `AUD-01` Component | Design Contract Status | DDL / PL/pgSQL Body Status | Missing Gap & Resolution |
|---|---|---|---|
| `scan_attempts` | **`APPROVED`** (`S10-01` + `S10-04`) | **`NOT IMPLEMENTED`** | Canonical DDL exists in Stage 10 §2.2 (+ `uq_scan_attempts_tenant_job_attempt` from `S10-04`). Ready for Stage 11E-1 ORM/Alembic authoring. |
| `stage_policy` | **`APPROVED`** (`S10-01`) | **`NOT IMPLEMENTED`** | Canonical DDL + `scan_jobs` additions + trigger spec exist in Stage 10 §2.1. Ready for Stage 11E-1 authoring. |
| `model_versions` | **`APPROVED`** (`S10-01`) | **`NOT IMPLEMENTED`** | Canonical DDL exists in Stage 10 §2.3. Ready for Stage 11E-1 authoring. |
| `record_stage_result()` | **`APPROVED`** (Behavioral Contract) | **`NOT IMPLEMENTED`** | Signature & behavioral contract complete in Stage 10 §3.2 (with `S10-02` `stage_result_id` & `S10-05` status mapping). Executable PL/pgSQL body must be authored in Phase 2. |
| `finalize_job_attempt()` | **`APPROVED`** (Behavioral Contract) | **`NOT IMPLEMENTED`** | Signature & behavioral contract complete in Stage 10 §3.2 (`S10-05` aligned). Executable PL/pgSQL body must be authored in Phase 2. |
| `cancel_scan_job()` | **`APPROVED`** (Behavioral Contract) | **`NOT IMPLEMENTED`** | Signature & behavioral contract complete in Stage 10 §3.2. Executable PL/pgSQL body must be authored in Phase 2. |
| `claim_worker_leases()` | **`APPROVED`** (Behavioral Contract) | **`NOT IMPLEMENTED`** | Signature & behavioral contract complete in Stage 10 §3.2 (`NEW-01`, `NEW-04`, per-tenant `p_tenant_id`). Executable PL/pgSQL body must be authored in Phase 2; confirm `tenants.is_active` for discovery. |
| `recover_expired_leases()` | **`APPROVED`** (Behavioral Contract) | **`NOT IMPLEMENTED`** | Signature & behavioral contract complete in Stage 10 §3.2 (`NEW-02`, `NEW-04`, per-tenant `p_tenant_id`). Executable PL/pgSQL body must be authored in Phase 2. |

---

## 10. Recommended Stage 11E-1 Implementation Plan

1. **Stage 11E-1a — Config Hygiene & Role Provisioning:** Fix `src/wryaith/core/config.py` (remove duplicate fields and early `return Settings()`) and `alembic.ini` duplicate keys; provision `wryaith_app`, `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`), `wryaith_maint`, and `wryaith_maint_user` in local PostgreSQL 16.
2. **Stage 11E-1b — Finalize Supporting-Table DDL:** Lock exact column types, nullability, and `CHECK` constraints for `roles`, `users`, `api_keys`, `devices`, `investigations`, `reports`, and `audit_events` (and confirm `tenants.is_active`).
3. **Stage 11E-1c — SQLAlchemy 2.x Models & Phase 1 Alembic Migration:** Implement ORM models under `src/wryaith/database/` using `Base.metadata`, and author ordered Alembic migrations for all 20 tables, constraints, indexes, 3 triggers, 16-table `FORCE RLS` policies, privileges, and initial `roles`/`stage_policy` seed data.
4. **Stage 11E-2 — Phase 2 PL/pgSQL Functions:** Author Alembic migration(s) implementing the 5 executable `SECURITY INVOKER` PL/pgSQL functions per `S10-01`, `S10-02`, and `S10-05`.
5. **Stage 11F — `PG-01`–`PG-11` Runtime Validation Gate:** Execute the full PostgreSQL 16 validation suite as `wryaith_app_user` (plus `DEC-P013` live `search_path`/extension inspection) before declaring database readiness.

