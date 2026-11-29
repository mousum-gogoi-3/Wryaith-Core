# Wryaith — Stage 11E-1A: Final Schema Contract Completion Report

**Date:** 2026-11-30  
**Workspace Root:** `D:\Wryaith`  
**Stage:** Stage 11E-1A — Final Schema Contract Completion (Documentation & Schema-Contract Work Only)  
**Design Baseline:** `S10-01`–`S10-05` Option A **`APPROVED`** (2026-11-29) | `DEC-P013`, `DEC-XGB-THRESH`, Retention Schema **`DEFERRED`** | Schema, ORM, Migrations & PL/pgSQL **`NOT IMPLEMENTED`** | `PG-01`–`PG-11` **`NOT EXECUTED`**

> [!IMPORTANT]
> **Documentation & Schema-Contract Work Only:** No SQLAlchemy ORM models, Alembic migrations, SQL scripts, database roles, or PostgreSQL objects were created or modified. Execution of `PG-01`–`PG-11` and schema migration readiness remain **`NOT EXECUTED`** until Stage 11E-1B/1C/11F.

---

## 1. Exact DDL Specification for the Seven Supporting Tables

All seven supporting tables below preserve **`APPROVED`** `S10-04` Option A (including Option 1A API-key pre-auth, `users.role_id`, `investigations` 3-col FK, `reports` 3-col FK + Option 4A nullable `investigation_id`, and append-only `audit_events`). Exact column types, nullability, defaults, `CHECK` constraints, and indexes beyond the `S10-04` summary are **`PROPOSED`** for Stage 11E-1B ORM/Alembic authoring; all 7 tables are **`NOT IMPLEMENTED`**.

### 1.1 `roles` (Global System Catalog — No RLS)

```sql
CREATE TABLE roles (
    role_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        TEXT NOT NULL,
    permissions JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT uq_roles_name UNIQUE (name),
    CONSTRAINT chk_roles_name_nonempty CHECK (length(trim(name)) > 0),
    CONSTRAINT chk_roles_permissions_object CHECK (jsonb_typeof(permissions) = 'object')
);
```
- **Tenant Ownership & RLS:** Global system catalog without `tenant_id`; RLS **not enabled**.
- **Permissions (`NOT IMPLEMENTED`):** `GRANT SELECT ON roles TO wryaith_app;` (`SELECT`-only for `wryaith_app_user`; managed via migrations / `wryaith_maint`).

### 1.2 `users` (Tenant-Scoped — `FORCE ROW LEVEL SECURITY`)

```sql
CREATE TABLE users (
    user_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id     UUID NOT NULL,
    role_id       UUID NOT NULL,
    email         TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT uq_users_tenant_email UNIQUE (tenant_id, email),
    CONSTRAINT uq_users_tenant_user UNIQUE (tenant_id, user_id),
    CONSTRAINT chk_users_email_nonempty CHECK (length(trim(email)) > 0),
    CONSTRAINT chk_users_password_hash_nonempty CHECK (length(trim(password_hash)) > 0),
    CONSTRAINT fk_users_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    CONSTRAINT fk_users_role
        FOREIGN KEY (role_id) REFERENCES roles(role_id) ON DELETE RESTRICT
);

CREATE INDEX idx_users_tenant_role ON users(tenant_id, role_id);
```
- **Tenant Ownership & RLS:** `tenant_id` (`FORCE ROW LEVEL SECURITY`, `tenant_isolation` `FOR ALL` using `app.current_tenant`).
- **Permissions (`NOT IMPLEMENTED`):** `SELECT, INSERT, UPDATE, DELETE` for `wryaith_app` (role changes audited to `audit_events`).

### 1.3 `api_keys` (Tenant-Scoped — `FORCE ROW LEVEL SECURITY`, Option 1A)

```sql
CREATE TABLE api_keys (
    key_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id  UUID NOT NULL,
    user_id    UUID NOT NULL,
    key_prefix TEXT NOT NULL,
    key_hash   CHAR(64) NOT NULL,
    scopes     TEXT[] NOT NULL DEFAULT '{}',
    expires_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT uq_api_keys_tenant_prefix UNIQUE (tenant_id, key_prefix),
    CONSTRAINT uq_api_keys_hash UNIQUE (key_hash),
    CONSTRAINT chk_api_keys_prefix_nonempty CHECK (length(trim(key_prefix)) > 0),
    CONSTRAINT chk_api_keys_hash_hex CHECK (key_hash ~ '^[0-9a-fA-F]{64}$'),
    CONSTRAINT chk_api_keys_expires_after_created CHECK (expires_at IS NULL OR expires_at > created_at),
    CONSTRAINT chk_api_keys_revoked_after_created CHECK (revoked_at IS NULL OR revoked_at >= created_at),
    CONSTRAINT fk_api_keys_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    CONSTRAINT fk_api_keys_tenant_user
        FOREIGN KEY (tenant_id, user_id) REFERENCES users(tenant_id, user_id) ON DELETE CASCADE
);

CREATE INDEX idx_api_keys_tenant_user ON api_keys(tenant_id, user_id);
CREATE INDEX idx_api_keys_active_prefix ON api_keys(tenant_id, key_prefix) WHERE revoked_at IS NULL;
```
- **Tenant Ownership & RLS:** `tenant_id` (`FORCE ROW LEVEL SECURITY`, `tenant_isolation` `FOR ALL` using `app.current_tenant`). Option 1A (`APPROVED`): `tenant_id` in token/header is an untrusted routing hint; server sets `set_config('app.current_tenant', $1, true)` and queries `(tenant_id, key_prefix)` under `FORCE RLS`.
- **Permissions (`NOT IMPLEMENTED`):** `SELECT, INSERT, UPDATE, DELETE` for `wryaith_app`.

### 1.4 `devices` (Tenant-Scoped — `FORCE ROW LEVEL SECURITY`)

```sql
CREATE TABLE devices (
    device_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id        UUID NOT NULL,
    device_name      TEXT NOT NULL,
    cert_fingerprint TEXT NOT NULL,
    cert_expires_at  TIMESTAMPTZ NOT NULL,
    status           TEXT NOT NULL DEFAULT 'ACTIVE',
    last_seen_at     TIMESTAMPTZ,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT uq_devices_tenant_device UNIQUE (tenant_id, device_id),
    CONSTRAINT uq_devices_tenant_cert UNIQUE (tenant_id, cert_fingerprint),
    CONSTRAINT chk_devices_name_nonempty CHECK (length(trim(device_name)) > 0),
    CONSTRAINT chk_devices_cert_fp_nonempty CHECK (length(trim(cert_fingerprint)) > 0),
    CONSTRAINT chk_devices_status CHECK (status IN ('PENDING', 'ACTIVE', 'REVOKED', 'EXPIRED')),
    CONSTRAINT chk_devices_cert_expires_after_created CHECK (cert_expires_at > created_at),
    CONSTRAINT fk_devices_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id) ON DELETE CASCADE
);

CREATE INDEX idx_devices_tenant_status ON devices(tenant_id, status);
```
- **Tenant Ownership & RLS:** `tenant_id` (`FORCE ROW LEVEL SECURITY`, `tenant_isolation` `FOR ALL` using `app.current_tenant`).
- **Permissions (`NOT IMPLEMENTED`):** `SELECT, INSERT, UPDATE, DELETE` for `wryaith_app`.

### 1.5 `investigations` (Tenant-Scoped — `FORCE ROW LEVEL SECURITY`)

```sql
CREATE TABLE investigations (
    investigation_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id              UUID NOT NULL,
    job_id                 UUID NOT NULL,
    attempt_id             UUID NOT NULL,
    status                 TEXT NOT NULL DEFAULT 'OPEN',
    qwen3_result           JSONB,
    verdict_recommendation TEXT,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    closed_at              TIMESTAMPTZ,

    CONSTRAINT uq_investigations_tenant_job_inv UNIQUE (tenant_id, job_id, investigation_id),
    CONSTRAINT chk_investigations_status CHECK (status IN ('OPEN', 'IN_PROGRESS', 'COMPLETED', 'FAILED', 'CANCELLED')),
    CONSTRAINT chk_investigations_qwen3_object CHECK (qwen3_result IS NULL OR jsonb_typeof(qwen3_result) = 'object'),
    CONSTRAINT chk_investigations_verdict_rec CHECK (
        verdict_recommendation IS NULL OR verdict_recommendation IN ('SUSPICIOUS', 'BENIGN', 'UNKNOWN')
    ),
    CONSTRAINT chk_investigations_closed_after_created CHECK (closed_at IS NULL OR closed_at >= created_at),
    CONSTRAINT fk_investigations_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id) ON DELETE RESTRICT,
    CONSTRAINT fk_investigations_tenant_job_attempt
        FOREIGN KEY (tenant_id, job_id, attempt_id)
        REFERENCES scan_attempts(tenant_id, job_id, attempt_id) ON DELETE RESTRICT
);

CREATE INDEX idx_investigations_tenant_job ON investigations(tenant_id, job_id);
CREATE INDEX idx_investigations_tenant_status ON investigations(tenant_id, status);
```
- **Tenant Ownership & RLS:** `tenant_id` (`FORCE ROW LEVEL SECURITY`, `tenant_isolation` `FOR ALL` using `app.current_tenant`).
- **Permissions (`NOT IMPLEMENTED`):** `GRANT SELECT, INSERT, UPDATE ON investigations TO wryaith_app;` (**no `DELETE`** for `wryaith_app` / `wryaith_app_user` per `S10-04`).

### 1.6 `reports` (Tenant-Scoped — `FORCE ROW LEVEL SECURITY`, Option 4A)

```sql
CREATE TABLE reports (
    report_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id        UUID NOT NULL,
    job_id           UUID NOT NULL,
    investigation_id UUID,
    format           TEXT NOT NULL,
    storage_path     TEXT NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT uq_reports_storage_path UNIQUE (storage_path),
    CONSTRAINT chk_reports_format CHECK (format IN ('JSON', 'PDF', 'HTML', 'MARKDOWN')),
    CONSTRAINT chk_reports_storage_path_nonempty CHECK (length(trim(storage_path)) > 0),
    CONSTRAINT fk_reports_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id) ON DELETE RESTRICT,
    CONSTRAINT fk_reports_tenant_job
        FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id) ON DELETE RESTRICT,
    CONSTRAINT fk_reports_tenant_job_inv
        FOREIGN KEY (tenant_id, job_id, investigation_id)
        REFERENCES investigations(tenant_id, job_id, investigation_id) ON DELETE RESTRICT
);

CREATE INDEX idx_reports_tenant_job ON reports(tenant_id, job_id);
CREATE INDEX idx_reports_tenant_inv ON reports(tenant_id, investigation_id) WHERE investigation_id IS NOT NULL;
```
- **Tenant Ownership & RLS:** `tenant_id` (`FORCE ROW LEVEL SECURITY`, `tenant_isolation` `FOR ALL` using `app.current_tenant`). `investigation_id` is nullable (**Option 4A `APPROVED`**) and `fk_reports_tenant_job_inv` uses PostgreSQL default `MATCH SIMPLE`.
- **Permissions (`NOT IMPLEMENTED`):** `GRANT SELECT, INSERT ON reports TO wryaith_app;` (**immutable** — no `UPDATE`, no `DELETE` for `wryaith_app` / `wryaith_app_user` per `S10-04`).

### 1.7 `audit_events` (Tenant-Scoped — `FORCE ROW LEVEL SECURITY`, Append-Only)

```sql
CREATE TABLE audit_events (
    event_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id   UUID NOT NULL,
    actor_id    UUID,
    actor_type  TEXT NOT NULL,
    action      TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id   TEXT NOT NULL,
    metadata    JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT chk_audit_events_actor_type CHECK (actor_type IN ('USER', 'API_KEY', 'DEVICE', 'SYSTEM', 'WORKER')),
    CONSTRAINT chk_audit_events_action_nonempty CHECK (length(trim(action)) > 0),
    CONSTRAINT chk_audit_events_target_type_nonempty CHECK (length(trim(target_type)) > 0),
    CONSTRAINT chk_audit_events_target_id_nonempty CHECK (length(trim(target_id)) > 0),
    CONSTRAINT chk_audit_events_metadata_object CHECK (jsonb_typeof(metadata) = 'object'),
    CONSTRAINT fk_audit_events_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id) ON DELETE RESTRICT
);

CREATE INDEX idx_audit_events_tenant_created ON audit_events(tenant_id, created_at DESC);
CREATE INDEX idx_audit_events_tenant_target ON audit_events(tenant_id, target_type, target_id);
```
- **Tenant Ownership & RLS:** `tenant_id` (`FORCE ROW LEVEL SECURITY`, `SELECT` and `INSERT` RLS policies **only** — no `UPDATE`/`DELETE` policies).
- **Append-Only Enforcement (`APPROVED` `S10-04`, `NOT IMPLEMENTED`):**
  1. `GRANT SELECT, INSERT ON audit_events TO wryaith_app;` and `REVOKE UPDATE, DELETE, TRUNCATE ON audit_events FROM wryaith_app, wryaith_app_user, PUBLIC;`.
  2. `BEFORE UPDATE OR DELETE` trigger raising `SQLSTATE '42501'`.

---

## 2. Tenant Status (`tenants.is_active`) Decision and Rationale

- **Decision (`PROPOSED` tightening of baseline DDL):** **`tenants.is_active` is REQUIRED** as `is_active BOOLEAN NOT NULL DEFAULT TRUE`.
- **Rationale:**
  1. `Previous architecture files.md` (lines 635–640) already defines `is_active BOOLEAN DEFAULT TRUE` on `tenants`.
  2. `stage_10_database_contract_report.md` §3.1 requires `claim_worker_leases()` and `recover_expired_leases()` to discover eligible tenants from the non-RLS `tenants` directory without `BYPASSRLS` or `SECURITY DEFINER`, and `stage_10_implementation_readiness.md` §2.B explicitly required confirming the active/status column against canonical `tenants` DDL.
  3. Authentication and API-key validation (`Option 1A`) also require verifying that the target tenant is active before accepting new work.
- **Intended Use:** Worker loops query `SELECT tenant_id FROM tenants WHERE is_active = TRUE` in a separate read-only transaction before opening per-tenant transactions (`SET LOCAL app.current_tenant = '<uuid>'`).

---

## 3. Cancellation Reason (`cancel_scan_job(p_reason)`) Decision and Rationale

- **Decision (`PROPOSED`):** Persist `p_reason TEXT` (nullable) into **`scan_jobs.error_message`** during active-to-`CANCELLED` transitions, preserving existing `cancel_scan_job()` signature `(p_job_id uuid, p_tenant_id uuid, p_reason text DEFAULT NULL)`.
- **Behavior by `scan_jobs.lifecycle_state`:**
  1. **`SUBMITTED`, `UPLOADING`, `ACCEPTED`, `QUEUED`, `IN_PROGRESS`, `RETRY_PENDING`:** Atomically set `lifecycle_state = 'CANCELLED'`, `completed_at = v_now`, and `error_message = COALESCE(p_reason, error_message)` (preserving any prior error text if `p_reason IS NULL`).
  2. **Already `CANCELLED` (Repeated Request):** Return `(lifecycle_state, completeness, verdict)` **idempotently** without modifying `completed_at` or `error_message`.
  3. **`COMPLETED` or `FAILED` (Terminal):** Raise `SQLSTATE 'P0001'` (mapped to HTTP `409 Conflict`) without modifying any row or persisting `p_reason`.
- **Rationale:** Avoids adding an unapproved column to `scan_jobs` while using the existing `error_message TEXT` column (`Previous architecture files.md` line 705). Application-layer audit logging of who cancelled (`actor_id`/`actor_type`) belongs in `audit_events`.

---

## 4. `AUD-06` (`SUSPICIOUS` Verdict) Status

- **Status:** **`DEFERRED` / `NOT IMPLEMENTED`** (no SQL assignment path in `finalize_job_attempt()`).
- **Required Future Contract Before Implementation:**
  1. A **Detection Policy Layer** specification (sitting between Evidence Normalization and `finalize_job_attempt()`) defining per-tenant/per-profile rules and finding-level `classification` values.
  2. Resolution of **`DEC-XGB-THRESH`** (calibrated numeric thresholds from held-out XGBoost evaluation).
  3. Formal `finalize_job_attempt()` contract update preserving the invariants that confirmed `HIGH`/`CRITICAL` findings yield `MALICIOUS` and `completeness != 'COMPLETE'` never yields `BENIGN`.

---

## 5. Complete Table & RLS Classification (20 Tables — All `NOT IMPLEMENTED`)

| # | Table | Classification | `ENABLE` & `FORCE RLS` | RLS Policies | Baseline / Decision |
|---|---|---|---|---|---|
| 1 | `tenants` | Root directory | No | None (`SELECT`-only for `wryaith_app_user`) | Baseline + `is_active` |
| 2 | `roles` | Global catalog | No | None (`SELECT`-only for `wryaith_app_user`) | `S10-04` (`APPROVED`) |
| 3 | `stage_policy` | Global catalog | No | None | `S10-01` (`APPROVED`) |
| 4 | `model_versions` | Global ML registry | No | None | `S10-01` (`APPROVED`) |
| 5 | `batches` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | `S10-04` (`APPROVED`) |
| 6 | `users` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | `S10-04` (`APPROVED`) |
| 7 | `api_keys` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | `S10-04` (`APPROVED`) |
| 8 | `devices` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | `S10-04` (`APPROVED`) |
| 9 | `scan_jobs` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | Baseline + `S10-01`/`S10-03` |
| 10 | `scan_attempts` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | `S10-01` + `S10-04` (`APPROVED`) |
| 11 | `upload_sessions` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | Baseline (`APPROVED`) |
| 12 | `upload_chunks` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | Baseline + Issue #20 |
| 13 | `worker_leases` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | Baseline + `S10-01` |
| 14 | `staging_files` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | Baseline + `NEW-05` |
| 15 | `scanner_stage_results` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | Baseline + `S10-01`/`02`/`05` |
| 16 | `findings` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | Baseline + `S10-01`/`02` |
| 17 | `investigations` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | `S10-04` (`APPROVED`) |
| 18 | `reports` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | `S10-04` (`APPROVED`) |
| 19 | `scan_results_cache` | Tenant-scoped | Yes | `FOR ALL` (`app.current_tenant`) | Baseline (`APPROVED`) |
| 20 | `audit_events` | Tenant-scoped | Yes | `SELECT` & `INSERT` only (`app.current_tenant`) | `S10-04` (`APPROVED`) |

---

## 6. Foreign-Key and Index Inventory (Cross-Table Consistency)

All Stage 10 composite FKs (`S10-02` 5-column `fk_findings_tenant_stage_composite`, `S10-04` 3-column `fk_investigations_tenant_job_attempt` and `fk_reports_tenant_job_inv`, and column-specific `ON DELETE SET NULL (col)` FKs) are preserved without contradiction.

### 6.1 Cascade Interaction Identified (Do Not Silently Alter)
- **`scan_jobs` → `scanner_stage_results` (`ON DELETE CASCADE`) vs. `scanner_stage_results` → `findings` (`ON DELETE RESTRICT`):** Under `S10-02` (`APPROVED`), `fk_findings_tenant_stage_composite` uses `ON DELETE RESTRICT` while `findings.fk_findings_tenant_job` and `scanner_stage_results.fk_stage_results_tenant_job` use `ON DELETE CASCADE`. Deleting a `scan_jobs` row that still has `scanner_stage_results` and `findings` will be **blocked** by `fk_findings_tenant_stage_composite` (`ON DELETE RESTRICT`) unless `findings` rows are deleted first. This aligns with evidence-preservation guarantees (`investigations` and `reports` also use `ON DELETE RESTRICT` against `scan_jobs`/`scan_attempts`) and is documented as expected behavior rather than silently changed.

### 6.2 Supporting-Table Indexes Added (`PROPOSED`, `NOT IMPLEMENTED`)
- `users`: `idx_users_tenant_role (tenant_id, role_id)`
- `api_keys`: `idx_api_keys_tenant_user (tenant_id, user_id)`, `idx_api_keys_active_prefix (tenant_id, key_prefix) WHERE revoked_at IS NULL`
- `devices`: `idx_devices_tenant_status (tenant_id, status)`
- `investigations`: `idx_investigations_tenant_job (tenant_id, job_id)`, `idx_investigations_tenant_status (tenant_id, status)`
- `reports`: `idx_reports_tenant_job (tenant_id, job_id)`, `idx_reports_tenant_inv (tenant_id, investigation_id) WHERE investigation_id IS NOT NULL`
- `audit_events`: `idx_audit_events_tenant_created (tenant_id, created_at DESC)`, `idx_audit_events_tenant_target (tenant_id, target_type, target_id)`

---

## 7. Unresolved Issues

1. **Executable PL/pgSQL Bodies (`NOT IMPLEMENTED`):** The 5 `SECURITY INVOKER` functions remain behavioral contracts until Phase 2 migration authoring.
2. **Non-Superuser Role Provisioning (`NOT IMPLEMENTED`):** `wryaith_app`, `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`), `wryaith_maint`, and `wryaith_maint_user` are not yet provisioned in local PostgreSQL 16.
3. **`Issue #16` Historical-DB Backfill:** Applies only if migrating a non-empty pre-V1 database (local `wryaith_dev` currently has `0` tables).
4. **Deferred Items (`DEFERRED`):** `DEC-P013`, `DEC-XGB-THRESH`, retention-policy schema, `AUD-06`, `AUD-07`, `rule_versions`, `jwt_revoked_tokens`.

---

## 8. Exact Documents Inspected and Files Changed

- **Documents Inspected:**
  - [stage_11e0_database_design_reconciliation_report.md](file:///D:/Wryaith/Final%20Output/Stage%2011%20Database%20Implementation/stage_11e0_database_design_reconciliation_report.md)
  - [stage_11e0r_reconciliation_review_report.md](file:///D:/Wryaith/Final%20Output/Stage%2011%20Database%20Implementation/stage_11e0r_reconciliation_review_report.md)
  - [stage_10_database_contract_report.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md)
  - [stage_10_implementation_readiness.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md)
  - [stage_10_user_decision_sheet.md](file:///D:/Wryaith/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md)
  - [gap_7c_04_cancellation_resolution.md](file:///D:/Wryaith/Final%20Output/Stage%207D%20Critical%20Gap%20Resolution/gap_7c_04_cancellation_resolution.md)
  - [architecture.md](file:///D:/Wryaith/docs/architecture.md) and [architecture.md](file:///D:/Wryaith/Final%20Output/architecture.md) (v2.1)
  - [prd.md](file:///D:/Wryaith/PRD/prd.md)
  - [Previous architecture files.md](file:///D:/Wryaith/Previous%20Architecture/Previous%20architecture%20files.md)
- **Files Changed:**
  - Created [stage_11e1a_schema_contract_completion_report.md](file:///D:/Wryaith/Final%20Output/Stage%2011%20Database%20Implementation/stage_11e1a_schema_contract_completion_report.md) only. Zero code, ORM, migration, Docker, or database changes were made.

---

## 9. Readiness Recommendation for Stage 11E-1B

**Status: `READY FOR STAGE 11E-1B` (Schema & ORM Authoring Design Complete; Runtime DB Migration Readiness `NOT EXECUTED`)**

All 20 tables now have complete PostgreSQL 16 DDL specifications consistent with `S10-01`–`S10-05`. Stage 11E-1B may proceed to:
1. Provision `wryaith_app`, `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`), `wryaith_maint`, and `wryaith_maint_user`.
2. Author SQLAlchemy 2.x ORM models under `src/wryaith/database/` and ordered Phase 1 Alembic migration(s) (tables, triggers, `FORCE RLS`, grants/revokes, indexes, and initial `roles`/`stage_policy` seed data).
3. Author Phase 2 PL/pgSQL functions and execute `PG-01`–`PG-11` (`NOT EXECUTED`) before declaring database readiness.

