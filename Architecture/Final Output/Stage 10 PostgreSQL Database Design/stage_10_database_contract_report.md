# Wryaith — Stage 10 PostgreSQL 16 Database Contract Design & Gap Resolution

**Date:** 29 November 2026  
**Status:** **`S10-01`–`S10-05` Option A `APPROVED` (Design Decisions, 2026-11-29) | Retention Schema / `DEC-P013` / `DEC-XGB-THRESH` `DEFERRED` | SQL & Schema `NOT IMPLEMENTED` | Alembic Migrations `NOT CREATED` | `PG-01`–`PG-11` & Runtime Tests `NOT EXECUTED`**  
**Primary Authority:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1) & [stage_9_final_architecture_audit_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%209%20Independent%20Architecture%20Audit/stage_9_final_architecture_audit_report.md)

> [!NOTE]
> **Approved Tenant Context Convention (`app.current_tenant`):** The approved architecture ([architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) v2.1 §14.1, `DEC-2A`, `All knowledge and decision records.md` §7/§14, `Problem Register` P-008) mandates transaction-scoped **`app.current_tenant`** (`SET LOCAL app.current_tenant`, `NULLIF(current_setting('app.current_tenant', true), '')::uuid`) — never `app.tenant_id`. An earlier `app.tenant_id` reference in the Stage 10 prompt was a prompt inconsistency and has been corrected without changing the **`APPROVED`** baseline.

---

## 1. Canonical Database Baseline Inventory

| Category | Objects | Status | Notes |
|---|---|---|---|
| **Existing Approved Core Tables (8 + 2)** | `tenants`, `batches`, `scan_jobs`, `findings`, `scanner_stage_results`, `upload_sessions`, `upload_chunks`, `staging_files`, `worker_leases`, `scan_results_cache` | **APPROVED** (Design) / **NOT EXECUTED** | Require `NEW-05` (`'RESTORED'`), `NEW-07` (`lifecycle_state` indexes), Issue #20 (`ON DELETE SET NULL (staging_id)`), and `DEC-2A`/`DEC-2B` columns. |
| **Prose-Only Approved Additions (`S10-01`)** | `scan_attempts`, `stage_policy` (on `scan_jobs` + policy table), `model_versions`, `record_stage_result()`, `finalize_job_attempt()`, `cancel_scan_job()` | **`APPROVED`** (Design, `S10-01` Option A, 2026-11-29) / **`NOT IMPLEMENTED`** / **`NOT CREATED`** / **`NOT EXECUTED`** | Canonical Stage 10A–10G SQL contracts in §2–§3 (`AUD-01`) approved as design; Alembic migrations not created and `PG-01..11` not executed. |
| **Superseded / Conflicting Legacy Objects** | Single-stage `commit_job_results()`, `claim_worker_leases()` (`error_message` bug `NEW-01`), `recover_expired_leases()` (`RETURN` bug `NEW-02`) | **SUPERSEDED** / **`APPROVED`** (Design, `S10-01` Option A) / **`NOT IMPLEMENTED`** | `commit_job_results()` is **SUPERSEDED** as primary V1 persistence; `claim_worker_leases()` & `recover_expired_leases()` updated in §3. |
| **Incomplete / Missing DDL (`AUD-04`)** | `api_keys`, `users`, `roles`, `devices`, `investigations`, `reports`, `audit_events` | **PROPOSED** | Required by PRD §15.1; DDL & RLS expansion proposed in §6. |
| **Safe to Implement Without New Approval** | `NEW-01..07`, Issue #20 FK fixes, `scan_attempts`, `record_stage_result()`, `finalize_job_attempt()`, `cancel_scan_job()` | **APPROVED** (Direction) / **NOT EXECUTED** | Once SQL contracts in §2–§3 are reviewed; `PG-01..11` gate remains **`NOT EXECUTED`**. |

---

## 2. `AUD-01` — `S10-01` PostgreSQL 16 Table Contracts (`APPROVED` Design, 2026-11-29 — `NOT IMPLEMENTED` — `NOT EXECUTED`)

### 2.1 `stage_policy` (Versioned Policy Catalog — `DEC-2B` `APPROVED` / DDL `PROPOSED`)
```sql
CREATE TABLE stage_policy (
    policy_id        UUID NOT NULL DEFAULT gen_random_uuid(),
    policy_version   INTEGER NOT NULL CHECK (policy_version > 0),
    policy_name      TEXT NOT NULL,
    required_engines TEXT[] NOT NULL,
    optional_engines TEXT[] NOT NULL DEFAULT '{}',
    disabled_engines TEXT[] NOT NULL DEFAULT '{}',
    is_active        BOOLEAN NOT NULL DEFAULT TRUE,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (policy_id, policy_version),
    CONSTRAINT uq_stage_policy_name_ver UNIQUE (policy_name, policy_version),
    CONSTRAINT chk_stage_policy_nonempty_req CHECK (cardinality(required_engines) >= 1),
    CONSTRAINT chk_stage_policy_allowed_engines CHECK (
        required_engines <@ ARRAY['clamav','yara','xgboost','lightgbm','isolation_forest']::text[]
        AND optional_engines <@ ARRAY['clamav','yara','xgboost','lightgbm','isolation_forest']::text[]
        AND disabled_engines <@ ARRAY['clamav','yara','xgboost','lightgbm','isolation_forest']::text[]
    ),
    CONSTRAINT chk_stage_policy_disjoint_engines CHECK (
        NOT (required_engines && optional_engines)
        AND NOT (required_engines && disabled_engines)
        AND NOT (optional_engines && disabled_engines)
    )
);
```
- **Policy Immutability vs. Mutable Activation Metadata:** Published `(policy_id, policy_version)` content columns (`policy_id`, `policy_version`, `policy_name`, `required_engines`, `optional_engines`, `disabled_engines`, `created_at`) are **immutable** (enforced via `BEFORE UPDATE` trigger rejecting content mutations; engine changes require a new `policy_version`). Only `is_active` is mutable to activate/deactivate a version for future acceptances.
- **Job Lifecycle Nullability, Acceptance Marker & Post-Acceptance Retention (`scan_jobs` addition):** `scan_jobs` currently has `submitted_at`, `started_at`, and `completed_at`, but **no acceptance marker** (`started_at` is only set at `IN_PROGRESS`, so a job cancelled at `ACCEPTED` or `QUEUED` has `started_at IS NULL`). To distinguish pre-acceptance cancellation from post-acceptance cancellation without inventing hidden behavior, `S10-01` proposes adding **`accepted_at TIMESTAMPTZ`** alongside `stage_policy_id UUID`, `stage_policy_version INTEGER`, and `stage_policy JSONB` with `CONSTRAINT fk_scan_jobs_stage_policy FOREIGN KEY (stage_policy_id, stage_policy_version) REFERENCES stage_policy(policy_id, policy_version) ON DELETE RESTRICT`, plus:
  ```sql
  CONSTRAINT chk_scan_jobs_policy_tuple CHECK (
      (stage_policy_id IS NULL AND stage_policy_version IS NULL AND stage_policy IS NULL AND accepted_at IS NULL)
      OR (stage_policy_id IS NOT NULL AND stage_policy_version IS NOT NULL AND stage_policy IS NOT NULL AND accepted_at IS NOT NULL)
  ),
  CONSTRAINT chk_scan_jobs_policy_at_accepted CHECK (
      lifecycle_state IN ('SUBMITTED', 'UPLOADING', 'CANCELLED')
      OR accepted_at IS NOT NULL
  )
  ```
  - **Lifecycle Guarantees:** `SUBMITTED` and `UPLOADING` jobs (and jobs cancelled *before* `ACCEPTED`) have `accepted_at IS NULL` and `NULL` policy fields. At the atomic transition to `ACCEPTED`, the acceptance transaction locks the catalog row (`SELECT ... FROM stage_policy WHERE policy_id = $1 AND policy_version = $2 AND is_active = TRUE FOR SHARE`) and sets `accepted_at = clock_timestamp()` + `(stage_policy_id, stage_policy_version, stage_policy)` in the same `UPDATE`.
  - **Post-Acceptance Immutability (`BEFORE INSERT OR UPDATE` Trigger on `scan_jobs`):** Because `chk_scan_jobs_policy_at_accepted` alone permits `'CANCELLED'` with `NULL` policy fields (needed for pre-acceptance cancellations), a `CHECK` constraint cannot prevent a direct `UPDATE` from clearing `accepted_at` and policy fields when transitioning an accepted job to `'CANCELLED'` or replacing `stage_policy` on `'RETRY_PENDING'`. Therefore, `S10-01` adds a **`BEFORE INSERT OR UPDATE` trigger on `scan_jobs`**:
    - On `INSERT`: enforces `chk_scan_jobs_policy_tuple` and `chk_scan_jobs_policy_at_accepted` (allowing `CANCELLED` with `accepted_at IS NULL` only for pre-acceptance cancellation).
    - On `UPDATE`: whenever `OLD.accepted_at IS NOT NULL`, raises `SQLSTATE 'P0001'` if `accepted_at`, `stage_policy_id`, `stage_policy_version`, or `stage_policy` is modified (`IS DISTINCT FROM`) — regardless of target `lifecycle_state` (preserving `accepted_at` and the policy snapshot across post-acceptance `CANCELLED`, `RETRY_PENDING`, `FAILED`, and `COMPLETED`). Pre-acceptance transitions (`SUBMITTED` → `UPLOADING` → `CANCELLED` with `OLD.accepted_at IS NULL` and `NEW.accepted_at IS NULL`) remain valid.
  - **Historical `scan_jobs` & `CANCELLED` Migration (`Issue #16`):**
    1. *Cancelled before acceptance* (e.g., `upload_sessions` in `CANCELLED`/`EXPIRED`/`PENDING` without completed upload, `staging_files`, `worker_leases`, or `scanner_stage_results`): keep `accepted_at IS NULL` and `NULL` policy fields.
    2. *Accepted and subsequently cancelled before `IN_PROGRESS`* (established by completed `upload_sessions` / `staging_files`, or `worker_leases`/`scanner_stage_results`/`findings` if cancelled during execution — **never** inferred from `started_at`, which is `NULL` before `IN_PROGRESS`): requires an explicit operational decision and maintenance window (e.g., mapping to a documented legacy migration policy) without fabricating timestamps or attempts.
    3. *Historical `CANCELLED` whose acceptance status cannot be reliably established* (ambiguous rows where upload/staging records are absent): **never** fabricate `accepted_at`, policy snapshots, or `scan_attempts`; `chk_scan_jobs_policy_at_accepted` and `chk_scan_jobs_policy_tuple` safely preserve these rows with all four columns `NULL`, and `NOT NULL` / `VALIDATE CONSTRAINT` is deferred until historical `ACCEPTED`–`FAILED` and proven post-acceptance `CANCELLED` rows are accounted for.

### 2.2 `scan_attempts` (`DEC-2A` `APPROVED` / DDL `PROPOSED` — 9th RLS Table)
```sql
CREATE TABLE scan_attempts (
    attempt_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id      UUID NOT NULL REFERENCES tenants(tenant_id),
    job_id         UUID NOT NULL,
    attempt_number INTEGER NOT NULL CHECK (attempt_number > 0),
    status         TEXT NOT NULL DEFAULT 'IN_PROGRESS'
                       CHECK (status IN ('IN_PROGRESS', 'COMPLETED', 'FAILED', 'ABANDONED', 'CANCELLED')),
    started_at     TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    ended_at       TIMESTAMPTZ,
    CONSTRAINT uq_scan_attempts_job_num UNIQUE (job_id, attempt_number),
    CONSTRAINT uq_scan_attempts_tenant_attempt UNIQUE (tenant_id, attempt_id),
    -- Note (S10-04 PROPOSED): add uq_scan_attempts_tenant_job_attempt UNIQUE (tenant_id, job_id, attempt_id) if S10-04 is approved
    CONSTRAINT chk_scan_attempts_ended_after_start CHECK (ended_at IS NULL OR ended_at >= started_at),
    CONSTRAINT fk_scan_attempts_tenant_job
        FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX uq_scan_attempts_one_in_progress
    ON scan_attempts(job_id) WHERE status = 'IN_PROGRESS';
ALTER TABLE scan_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE scan_attempts FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON scan_attempts FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
```

### 2.3 `model_versions` (`DEC-XGB` `APPROVED` / DDL `PROPOSED`)
```sql
CREATE TABLE model_versions (
    model_version_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_name             TEXT NOT NULL,
    model_version          TEXT NOT NULL,
    feature_schema_version TEXT NOT NULL,
    training_dataset       TEXT NOT NULL,
    dataset_provenance     JSONB NOT NULL CHECK (jsonb_typeof(dataset_provenance) = 'object'),
    evaluation_metrics     JSONB NOT NULL CHECK (jsonb_typeof(evaluation_metrics) = 'object'),
    artifact_path          TEXT NOT NULL,
    artifact_sha256        TEXT NOT NULL CHECK (artifact_sha256 ~ '^[0-9a-fA-F]{64}$'),
    approval_status        TEXT NOT NULL DEFAULT 'PENDING' CHECK (approval_status IN ('PENDING', 'APPROVED', 'REJECTED', 'RETIRED')),
    deployment_status      TEXT NOT NULL DEFAULT 'INACTIVE' CHECK (deployment_status IN ('INACTIVE', 'ACTIVE', 'ROLLED_BACK')),
    created_at             TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT uq_model_name_ver UNIQUE (model_name, model_version),
    CONSTRAINT chk_model_active_requires_approved CHECK (deployment_status != 'ACTIVE' OR approval_status = 'APPROVED')
);
CREATE UNIQUE INDEX idx_model_versions_one_active ON model_versions(model_name) WHERE deployment_status = 'ACTIVE';
```

### 2.4 Core Table Adjustments (`PROPOSED` — `NOT EXECUTED`)
- `worker_leases`: add `attempt_id UUID NOT NULL` with `FOREIGN KEY (tenant_id, attempt_id) REFERENCES scan_attempts(tenant_id, attempt_id)`.
- `scanner_stage_results`: add `attempt_id UUID NOT NULL` (`FOREIGN KEY (tenant_id, attempt_id) REFERENCES scan_attempts(tenant_id, attempt_id)`), `UNIQUE (attempt_id, scanner_engine, stage_order)`, `CONSTRAINT uq_stage_results_tenant_stage_composite UNIQUE (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)` (`S10-02` Option A `APPROVED`, 2026-11-29), extend `status CHECK` to `('PENDING','RUNNING','COMPLETED','FAILED','TIMED_OUT','SKIPPED','UNAVAILABLE','CANCELLED')`, remove invalid single-column `REFERENCES staging_files(staging_id)`, and fix `fk_stage_results_staging` to `ON DELETE SET NULL (staging_id)`.
- `findings`: add `attempt_id UUID NOT NULL` (`FOREIGN KEY (tenant_id, attempt_id) REFERENCES scan_attempts(tenant_id, attempt_id)`), `stage_order INTEGER NOT NULL CHECK (stage_order > 0)`, `stage_result_id UUID NOT NULL` (`S10-02` Option A `APPROVED`, 2026-11-29), `idx_findings_stage_scope ON findings(tenant_id, attempt_id, scanner_engine, stage_order)`, and the single 5-column composite FK `CONSTRAINT fk_findings_tenant_stage_composite FOREIGN KEY (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order) REFERENCES scanner_stage_results(tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order) ON DELETE RESTRICT` (replacing `S10-01`'s 3-column `fk_findings_attempt_stage` on implementation while preserving `fk_findings_tenant_attempt` and `fk_findings_tenant_job`), and fix `fk_findings_staging` to `ON DELETE SET NULL (staging_id)`.
- `upload_chunks`: remove redundant single-column `REFERENCES upload_sessions(session_id)`.
- `staging_files`: add `'RESTORED'` to `status CHECK`.
- `scan_jobs`: add `idx_scan_jobs_tenant_lifecycle ON scan_jobs(tenant_id, lifecycle_state)` and `idx_scan_jobs_idem_lifecycle ON scan_jobs(tenant_id, idempotency_key) WHERE lifecycle_state IN ('SUBMITTED','UPLOADING','ACCEPTED','QUEUED')`.
- **Issue #16 Migration Paths (Fresh DB vs. Existing DB — `PROPOSED`):**
  1. **Fresh Database Installation:** Execute canonical `CREATE TABLE` with `attempt_id UUID NOT NULL`, `chk_scan_jobs_policy_at_accepted`, `ENABLE/FORCE ROW LEVEL SECURITY`, and `CREATE POLICY` directly.
  2. **Existing DB with Historical `scan_jobs`:** Add `accepted_at`, `stage_policy_id`, `stage_policy_version`, and `stage_policy` as nullable initially; do **not** fabricate `accepted_at` or synthetic policy snapshots for `SUBMITTED`/`UPLOADING` or ambiguous historical `CANCELLED` rows (which are safely preserved with `NULL`s under `chk_scan_jobs_policy_at_accepted`), and do **not** validate constraints until historical `ACCEPTED`–`FAILED` and proven post-acceptance `CANCELLED` rows are accounted for under an explicit operational decision and maintenance window.
  3. **Existing DB with Historical `findings` and `scanner_stage_results`:** Add `attempt_id UUID` and `findings.stage_order INTEGER` as **nullable** initially — do **not** enforce `NOT NULL` or `fk_findings_attempt_stage` and do **not** fabricate `scan_attempts`, `findings`, or `scanner_stage_results`. Accounting for pre-`scan_attempts` / pre-`stage_order` historical execution rows requires an explicit operational decision and maintenance window and verifying zero `NULL`s before `SET NOT NULL`.

---

## 3. `AUD-01` — `S10-01` PL/pgSQL Behavioral Function Contracts (`APPROVED` Design, 2026-11-29 — `NOT IMPLEMENTED` — `NOT EXECUTED`)

> [!NOTE]
> **Behavioral Contract vs. Executable SQL:** The specifications below are **behavioral and interface contracts**, not executable PL/pgSQL function bodies. All 5 functions use PostgreSQL's default **`SECURITY INVOKER`** (Issue #6A / P-012) and omit `search_path` (`DEC-P013` `DEFERRED`). All multi-table functions enforce the global lock order: **`scan_jobs → upload_sessions → scan_attempts → worker_leases`**.

### 3.1 Per-Tenant RLS Execution & Tenant Discovery Model for Worker Claim & Lease Recovery
Because `claim_worker_leases()` and `recover_expired_leases()` execute as `SECURITY INVOKER` under `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`, non-owner) against `FORCE ROW LEVEL SECURITY` tables (`app.current_tenant`), **a single invocation cannot securely process multiple tenants**. Both functions require an explicit `p_tenant_id uuid` parameter and verify `p_tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid` (`SQLSTATE '42501'` if unset or mismatched).
- **Worker Tenant Discovery (No `BYPASSRLS`, No `SECURITY DEFINER`):** Per `architecture.md` §13.1 (line 364), `tenants` is the non-RLS root tenant directory. The worker/scheduler (using `wryaith_app_user` with `SELECT`-only access on `tenants`, or a control-plane tenant list) reads eligible `tenant_id`s from `tenants` in a separate read-only transaction, then executes each `claim_worker_leases(p_tenant_id, ...)` or `recover_expired_leases(p_tenant_id, ...)` call in its own per-tenant transaction preceded by `SET LOCAL app.current_tenant = '<tenant_uuid>'`. *(Note: Any tenant lifecycle/status filtering must be confirmed against canonical `tenants` DDL — do not invent `tenants.status` or introduce RLS bypasses.)*

### 3.2 Behavioral Contracts

| Function | Exact Proposed Signature & Return | Lock Order, RLS & Fencing Checks | Idempotency, Validation, State Transitions, `SQLSTATE` & `ROW_COUNT` |
|---|---|---|---|
| **`record_stage_result()`** | `(p_job_id uuid, p_tenant_id uuid, p_attempt_id uuid, p_lease_id uuid, p_worker_id text, p_lease_version bigint, p_scanner_engine text, p_stage_order integer, p_results_data jsonb, p_findings jsonb, p_staging_id uuid DEFAULT NULL) RETURNS uuid` (`stage_result_id`) | Verifies `p_tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid` (`42501`). Locks `scan_jobs` (`lifecycle_state = 'IN_PROGRESS'`, `tenant_id = p_tenant_id`, `FOR UPDATE`) → `scan_attempts` (`attempt_id = p_attempt_id`, `status = 'IN_PROGRESS'`, `FOR UPDATE`) → `worker_leases` (`lease_id = p_lease_id`, `attempt_id = p_attempt_id`, `lease_status = 'ACTIVE'`, `lease_version = p_lease_version`, `worker_id = p_worker_id`, `lease_expiry > clock_timestamp()`, `FOR UPDATE`). | Validates non-null params (`22023`), Structure A object, `provenance.emitted_at` explicit TZ, `p_scanner_engine IN ('clamav','yara','xgboost','lightgbm','isolation_forest')` (reject `qwen3`), `outcome IN ('SUCCESS','ERROR','TIMEOUT')`, `p_findings` JSONB array (`[]` valid; SQL `NULL`/non-array → `22023`), and **no duplicate `evidence_id`s within `p_findings`** (`COUNT(DISTINCT evidence_id) = jsonb_array_length(p_findings)`, else `22023`). **Atomic Idempotency & Exhaustive Replay Comparison:** Attempts `INSERT INTO scanner_stage_results ... ON CONFLICT (attempt_id, scanner_engine, stage_order) DO NOTHING RETURNING stage_result_id`. **New insert (`v_stage_result_id IS NOT NULL`):** atomically inserts all `p_findings` with `stage_order = p_stage_order` (conditional `S10-02`: also populates `stage_result_id`) and returns `v_stage_result_id`. **Conflict (`NULL` — existing row):** locks existing `scanner_stage_results` row (`FOR UPDATE`) and distinguishes **exact idempotent replay** vs. **conflicting replay payload** (separate from genuine PostgreSQL unique-constraint violations `23505`): verifies (1) `existing.result_data IS NOT DISTINCT FROM p_results_data` (`jsonb` structural equality) and `existing.staging_id IS NOT DISTINCT FROM p_staging_id`, and (2) exact 1-to-1 match of the persisted `findings` set scoped strictly by **`(tenant_id, attempt_id, scanner_engine, stage_order)`** (or `(tenant_id, stage_result_id)` if `S10-02` is separately approved) — isolating each `stage_order` so findings from another `stage_order` of the same `scanner_engine` in the same attempt never cause false conflicts or participate in replay comparison: exact count equality (detecting both missing and unexpected extra findings within that stage) and for every row, `IS NOT DISTINCT FROM` equality across `finding_id` (`evidence_id`), `tenant_id`, `job_id`, `attempt_id`, `scanner_engine`, `stage_order`, `staging_id`, `finding_type`, `severity`, `description`, `confidence_score`, `file_offset`, `bytes_affected`, `detection_data` (`jsonb`), and `discovered_at` (`provenance.emitted_at::timestamptz`). On exact match, **skips `INSERT INTO findings`** and returns `existing.stage_result_id`; on any mismatch, raises application-level **`SQLSTATE 'P0001'`** (`STAGE_RESULT_CONFLICT`), rolling back the caller txn atomically with zero partial `findings` insertion. **Does NOT release lease or finalize job.** |
| **`finalize_job_attempt()`** | `(p_job_id uuid, p_tenant_id uuid, p_attempt_id uuid, p_lease_id uuid, p_worker_id text, p_lease_version bigint) RETURNS TABLE(lifecycle_state text, completeness text, verdict text)` | Verifies `app.current_tenant = p_tenant_id` (`42501`). Locks `scan_jobs` (`IN_PROGRESS`, `FOR UPDATE`) → `scan_attempts` (`p_attempt_id`, `status = 'IN_PROGRESS'`, `FOR UPDATE`) → `worker_leases` (`ACTIVE`, `attempt_id = p_attempt_id`, `lease_version`, `worker_id`, `lease_expiry > clock_timestamp()`, `FOR UPDATE`). | Rejects inactive/abandoned/stale attempt or expired/fenced lease (`P0001`). Checks `v_has_high_or_critical` across **all** attempts for `job_id`. Evaluates `completeness` over **current** `p_attempt_id` against `scan_jobs.stage_policy`: all `REQUIRED` stages must have `status = 'COMPLETED'`, `result_data->'provenance'->>'input_hash' = scan_jobs.file_hash`, and `outcome = 'SUCCESS'` before `BENIGN`; `OPTIONAL` failures (`'FAILED'`/`'TIMED_OUT'`) do not block `COMPLETE`. Updates `scan_attempts` (`COMPLETED`/`FAILED`, `ended_at = v_now`, assert `ROW_COUNT = 1`), `scan_jobs` (`COMPLETED`/`FAILED`, `completed_at = v_now`, assert `ROW_COUNT = 1`), and `worker_leases` (`RELEASED`, assert **`ROW_COUNT = 1`**). Any failed assertion rolls back caller txn. |
| **`cancel_scan_job()`** | `(p_job_id uuid, p_tenant_id uuid, p_reason text DEFAULT NULL) RETURNS TABLE(lifecycle_state text, completeness text, verdict text)` | Verifies `app.current_tenant = p_tenant_id` (`42501`). Locks `scan_jobs` (`FOR UPDATE`) → `upload_sessions` (if `SUBMITTED`/`UPLOADING`, `FOR UPDATE`) → `scan_attempts` (if `IN_PROGRESS`/`RETRY_PENDING`, `FOR UPDATE`) → `worker_leases` (if `IN_PROGRESS`/`RETRY_PENDING`, `FOR UPDATE`). | Missing job raises `P0001`. If `COMPLETED`/`FAILED`, raises `P0001` (mapped to `409`); if already `CANCELLED`, returns current state idempotently without modifying `completed_at`. `SUBMITTED`/`UPLOADING`: cancels `upload_sessions`, sets `CANCELLED`/`NOT_APPLICABLE`/`UNKNOWN` (`ROW_COUNT = 1`). `ACCEPTED`/`QUEUED`: sets `CANCELLED`/`NOT_APPLICABLE`/`UNKNOWN` (`ROW_COUNT = 1`). `IN_PROGRESS`/`RETRY_PENDING`: sets `CANCELLED`/`PARTIAL`, preserves `MALICIOUS` if confirmed findings exist (else `UNKNOWN`), marks open `scan_attempts` `CANCELLED` + active `worker_leases` `RECLAIMED`. All mutations atomic in caller txn. |
| **`claim_worker_leases()`** | `(p_tenant_id uuid, num_jobs integer DEFAULT 1, p_worker_id text DEFAULT NULL, p_worker_node text DEFAULT NULL, lease_duration interval DEFAULT INTERVAL '5 minutes') RETURNS SETOF worker_leases` | Verifies `p_tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid` (`42501`), `num_jobs >= 1`, non-null worker params (`22023`). Locks eligible `scan_jobs` (`tenant_id = p_tenant_id`, `lifecycle_state IN ('QUEUED','RETRY_PENDING')`, no `ACTIVE` lease, `FOR UPDATE OF j SKIP LOCKED`). | For each claimed job: updates `scan_jobs` (`IN_PROGRESS`, `completed_at = NULL`, assert `ROW_COUNT = 1`), inserts **new** `scan_attempts` (`attempt_number = retry_count + 1`, `status = 'IN_PROGRESS'`, assert `ROW_COUNT = 1`), inserts `worker_leases` (**without** nonexistent `error_message` `NEW-01`; `timestamptz` `NEW-04`, assert `ROW_COUNT = 1`). `unique_active_lease_idx` prevents dual `ACTIVE` leases; `uq_scan_attempts_one_in_progress` prevents dual `IN_PROGRESS` attempts. Atomic per-txn rollback on error. |
| **`recover_expired_leases()`** | `(p_tenant_id uuid, p_max_retries integer DEFAULT 3) RETURNS SETOF text` | Verifies `p_tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid` (`42501`), `p_max_retries >= 0` (`22023`). Locks `scan_jobs` (`tenant_id = p_tenant_id`, `lifecycle_state = 'IN_PROGRESS'`, `FOR UPDATE OF j SKIP LOCKED`) → `scan_attempts` (`FOR UPDATE`) → `worker_leases` (`lease_status = 'ACTIVE'`, `lease_expiry < clock_timestamp()`, `FOR UPDATE`). | Re-checks state/expiry post-lock; marks lease `RECLAIMED` (assert `ROW_COUNT = 1`), closes open attempt `ABANDONED` (`ended_at = v_now`, never overwrites finalized attempts, assert `ROW_COUNT = 1`), updates `scan_jobs` (`RETRY_PENDING` + `retry_count + 1` + `completed_at = NULL` if `retry_count < p_max_retries`; else `FAILED`/`PARTIAL`, preserving `MALICIOUS` if findings exist, `completed_at = v_now`; assert `ROW_COUNT = 1`). Returns job IDs via **`RETURN NEXT`** (`NEW-02`). |

---

## 4. `AUD-02` — Finding-to-Stage-Result Traceability (`S10-02` Option A — `APPROVED` Design, 2026-11-29 — `NOT IMPLEMENTED`)

- **Approved Design (`S10-02` Option A, 2026-11-29):** `scanner_stage_results` adds `CONSTRAINT uq_stage_results_tenant_stage_composite UNIQUE (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)`. `findings` adds `stage_result_id UUID NOT NULL` and replaces `S10-01`'s 3-column `fk_findings_attempt_stage` on implementation with the single 5-column composite FK `CONSTRAINT fk_findings_tenant_stage_composite FOREIGN KEY (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order) REFERENCES scanner_stage_results(tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order) ON DELETE RESTRICT`, while preserving `fk_findings_tenant_attempt` and `fk_findings_tenant_job`. Split-target references are impossible even outside `record_stage_result()`. On existing DBs (`Issue #16`), `stage_result_id` is added nullable first without fabricating stage results or provenance, enforcing `NOT NULL` and `fk_findings_tenant_stage_composite` only after historical rows are accounted for under an explicit operational decision. SQL remains **`NOT IMPLEMENTED`**, Alembic migrations **`NOT CREATED`**, and `PG-01`–`PG-11` **`NOT EXECUTED`**.

---

## 5. `AUD-03` — `scan_jobs.DELETED` Lifecycle Ambiguity (`S10-03` Option A — `APPROVED` Design, 2026-11-29 — `NOT IMPLEMENTED`)

- **Approved Design (`S10-03` Option A, 2026-11-29):** Remove `'DELETED'` from `scan_jobs.lifecycle_state` (and legacy `scan_jobs.status` during deprecation) `CHECK` constraint without introducing new lifecycle states; keep `lifecycle_state`, `completeness`, and `verdict` independent (`COMPLETED`, `FAILED`, `CANCELLED` remain the only terminal `scan_jobs` states); retain `'DELETED'` exclusively on `staging_files.status` for confirmed successful removal of staged file bytes (pending/failed cleanup gap noted for future decision); keep retention-policy schema and implementation **`DEFERRED`**; audit historical `'DELETED'` `scan_jobs` rows under `Issue #16` without auto-classifying ambiguous rows or fabricating values/timestamps, preserving `findings`, `scan_attempts`, `scanner_stage_results`, `investigations`, and `reports`, and blocking `CHECK` validation until ambiguous rows receive an explicit operational decision. SQL remains **`NOT IMPLEMENTED`**, Alembic migrations **`NOT CREATED`**, and `PG-01`–`PG-11` **`NOT EXECUTED`**.

---

## 6. `AUD-04` — Supporting V1 Tables & Exact RLS Table Inventory (`S10-04` Option A — `APPROVED` Design, 2026-11-29 — `NOT IMPLEMENTED` — `NOT EXECUTED`)

### 6.1 Exact RLS & Ownership Inventory (**9 `APPROVED` Baseline + 7 `APPROVED` `S10-04` Additions = 16 RLS-Protected Tenant Tables**)

`roles` is a **global system catalog** without `tenant_id` and is **not** counted as an RLS-protected tenant table. `stage_policy` and `model_versions` are likewise global platform catalogs without `tenant_id`. `batches` was **not** part of the original 8/9-table RLS baseline (`architecture.md` §13.1 line 364). Under `S10-04` Option A (**`APPROVED`**, 2026-11-29), adding `FORCE ROW LEVEL SECURITY` to `batches` plus the 6 new tenant-scoped tables (`users`, `api_keys`, `devices`, `investigations`, `reports`, `audit_events`) expands the RLS-protected set from **9** to **16** (`NOT IMPLEMENTED`, `NOT EXECUTED`).

| Table | `tenant_id`? | RLS Enabled? | `FORCE RLS`? | Scope | Baseline vs. Proposed | Authority / Reference |
|---|---|---|---|---|---|---|
| `scan_jobs` | Yes | Yes | Yes | Tenant-scoped | **APPROVED** (9-table baseline) | `architecture.md` §13.1, §14.1 |
| `scan_attempts` | Yes | Yes | Yes | Tenant-scoped | **APPROVED** (9-table baseline, `DEC-2A`; DDL `PROPOSED`) | `architecture.md` §13.1, §14.1 |
| `findings` | Yes | Yes | Yes | Tenant-scoped | **APPROVED** (9-table baseline) | `architecture.md` §13.1, §14.1 |
| `scanner_stage_results` | Yes | Yes | Yes | Tenant-scoped | **APPROVED** (9-table baseline) | `architecture.md` §13.1, §14.1 |
| `upload_sessions` | Yes | Yes | Yes | Tenant-scoped | **APPROVED** (9-table baseline) | `architecture.md` §13.1, §14.1 |
| `upload_chunks` | Yes | Yes | Yes | Tenant-scoped | **APPROVED** (9-table baseline) | `architecture.md` §13.1, §14.1 |
| `staging_files` | Yes | Yes | Yes | Tenant-scoped | **APPROVED** (9-table baseline) | `architecture.md` §13.1, §14.1 |
| `worker_leases` | Yes | Yes | Yes | Tenant-scoped | **APPROVED** (9-table baseline) | `architecture.md` §13.1, §14.1 |
| `scan_results_cache` | Yes | Yes | Yes | Tenant-scoped | **APPROVED** (9-table baseline) | `architecture.md` §13.1, §14.1 |
| `batches` | Yes | **PROPOSED** | **PROPOSED** | Tenant-scoped | **PROPOSED** addition (`S10-04`) | `architecture.md` §13.1 (line 364) |
| `users` | Yes | **PROPOSED** | **PROPOSED** | Tenant-scoped | **PROPOSED** addition (`S10-04`) | PRD §15.1, `architecture.md` §13.1 |
| `api_keys` | Yes | **PROPOSED** | **PROPOSED** | Tenant-scoped | **PROPOSED** addition (`S10-04`) | PRD §15.1, `architecture.md` §13.1 |
| `devices` | Yes | **PROPOSED** | **PROPOSED** | Tenant-scoped | **PROPOSED** addition (`S10-04`) | PRD §15.1, `architecture.md` §13.1 |
| `investigations` | Yes | **PROPOSED** | **PROPOSED** | Tenant-scoped | **PROPOSED** addition (`S10-04`) | PRD §15.1, `architecture.md` §13.1 |
| `reports` | Yes | **PROPOSED** | **PROPOSED** | Tenant-scoped | **PROPOSED** addition (`S10-04`) | PRD §15.1, `architecture.md` §13.1 |
| `audit_events` | Yes | **PROPOSED** | **PROPOSED** | Tenant-scoped | **PROPOSED** addition (`S10-04`) | PRD §15.1, `architecture.md` §13.1 |
| `tenants` | PK (`tenant_id`) | No | No | Root tenant directory | **APPROVED** (non-RLS root) | `architecture.md` §13.1 (line 364) |
| `roles` | No | No | No | Global system catalog | **PROPOSED** (`S10-04`, `SELECT`-only) | PRD §15.1, Stage 10 §6.2 |
| `stage_policy` | No | No | No | Global policy catalog | **PROPOSED** DDL (`S10-01` / `DEC-2B`) | `architecture.md` §13.1, Stage 10 §2.1 |
| `model_versions` | No | No | No | Global ML registry | **PROPOSED** DDL (`S10-01` / `DEC-XGB`) | `architecture.md` §13.1, Stage 10 §2.3 |

### 6.2 Supporting Table Specifications (`PROPOSED` — `NOT EXECUTED`)

| Table | Purpose & Key Columns (`PROPOSED`) | PK / FKs / Constraints / Indexes | Tenant & RLS / Security Notes |
|---|---|---|---|
| **`users`** | Tenant users (`user_id PK`, `tenant_id FK`, `role_id FK`, `email`, `password_hash`, `is_active`, `created_at`) | `UNIQUE (tenant_id, email)`, `UNIQUE (tenant_id, user_id)`, `FOREIGN KEY (role_id) REFERENCES roles(role_id) ON DELETE RESTRICT` *(single V1 role per user; nullable-first on historical DBs per `Issue #16`)* | `FORCE RLS` (`app.current_tenant`); Argon2/bcrypt hash only; role changes audited to `audit_events`. |
| **`roles`** | RBAC roles (`role_id PK`, `name UNIQUE`, `permissions JSONB`) | Global catalog (`SELECT` only for `wryaith_app_user`). | No `tenant_id` (system role definitions). |
| **`api_keys`** | SDK/API auth (`key_id PK`, `tenant_id FK`, `user_id`, `key_prefix`, `key_hash CHAR(64) UNIQUE`, `scopes TEXT[]`, `expires_at`, `revoked_at`, `created_at`) | `UNIQUE (tenant_id, key_prefix)`, Composite FK `(tenant_id, user_id)` → `users`; `CHECK (expires_at IS NULL OR expires_at > created_at)` | **Never** store plaintext keys (CSPRNG `>= 256`-bit secret; SHA-256/HMAC `key_hash` + constant-time verify); `FORCE RLS` via `set_config('app.current_tenant', $1, true)`. Option 1A preferred (`tenant_id` as untrusted routing hint; uniform `401` + txn rollback); Option 1B rejected for `wryaith_app_user` writes; **no** `USING (true)`, **no** `BYPASSRLS`, **no** `SECURITY DEFINER`. |
| **`devices`** | Windows Desktop endpoints (`device_id PK`, `tenant_id FK`, `device_name`, `cert_fingerprint`, `cert_expires_at`, `status`, `last_seen_at`) | `UNIQUE (tenant_id, device_id)` | Preserves Windows CNG key isolation (GUI never sees private key); `FORCE RLS`. |
| **`investigations`** | AI/Analyst investigations (`investigation_id PK`, `tenant_id FK`, `job_id`, `attempt_id`, `status`, `qwen3_result JSONB`, `verdict_recommendation`, `created_at`, `closed_at`) | `UNIQUE (tenant_id, job_id, investigation_id)`; Single 3-column Composite FK `(tenant_id, job_id, attempt_id)` → `scan_attempts(tenant_id, job_id, attempt_id)` **`ON DELETE RESTRICT`** *(requires `uq_scan_attempts_tenant_job_attempt` on `scan_attempts`)* | `verdict_recommendation` advisory only (`SUSPICIOUS`/`BENIGN`/`UNKNOWN`); `FORCE RLS`; `wryaith_app_user`: `SELECT`/`INSERT`/`UPDATE` (no `DELETE`). |
| **`reports`** | Generated reports (`report_id PK`, `tenant_id NOT NULL FK`, `job_id NOT NULL`, `investigation_id` *(Option 4A `NULL` recommended, `PROPOSED`)*, `format`, `storage_path`, `created_at`) | `fk_reports_tenant_job` `(tenant_id, job_id)` → `scan_jobs` (`ON DELETE RESTRICT`) & `fk_reports_tenant_job_inv` `(tenant_id, job_id, investigation_id)` → `investigations(tenant_id, job_id, investigation_id)` (`ON DELETE RESTRICT`, `MATCH SIMPLE`: `NULL` allows standalone report; non-`NULL` enforces same tenant + same `job_id`) | `FORCE RLS`; `storage_path` server-generated UUID; `wryaith_app_user`: `SELECT`/`INSERT` (immutable evidence/output). |
| **`audit_events`** | Security & response audit trail (`event_id PK`, `tenant_id FK`, `actor_id`, `actor_type`, `action`, `target_type`, `target_id`, `metadata JSONB`, `created_at`) | Index `(tenant_id, created_at DESC)` | Append-only enforced at DB layer: `GRANT SELECT, INSERT`, `REVOKE UPDATE, DELETE, TRUNCATE` for `wryaith_app`/`wryaith_app_user`, `SELECT`/`INSERT` RLS policies only, plus `BEFORE UPDATE OR DELETE` trigger (`42501`); `FORCE RLS`. |
| **`batches`** | Existing batch grouping (`batch_id PK`, `tenant_id FK`, `name`, `total_files`, `status`, `created_at`, `completed_at`) | `UNIQUE (tenant_id, batch_id)`; **no** max file-count or batch-size ceiling (100 MiB per-file policy preserved) | Add `ENABLE` + `FORCE ROW LEVEL SECURITY` (`tenant_isolation` policy); `scan_jobs` references `(tenant_id, batch_id) ON DELETE SET NULL (batch_id)`. |

### 6.3 Stage 10N Technical Resolutions (`S10-04` Option A `APPROVED`, 2026-11-29 — `NOT IMPLEMENTED`)
1. **API-Key Authentication (Option 1A — `APPROVED`):** `tenant_id` in the token/header is an untrusted routing hint, never proof of authorization. Server validates UUID syntax, sets `SELECT set_config('app.current_tenant', $1, true)` inside the txn, queries `(tenant_id, key_prefix)` (`UNIQUE (tenant_id, key_prefix)`) under `FORCE RLS`, verifies `revoked_at IS NULL`, `expires_at IS NULL OR expires_at > clock_timestamp()`, and constant-time compares the CSPRNG `>= 256`-bit secret against `key_hash`. Any failure rolls back the txn (clearing `app.current_tenant`) and returns uniform `401`. Option 1B (`api_key_locators` with `wryaith_app_user` `INSERT`/`UPDATE`) and Option 1C (`SECURITY DEFINER`) are rejected.
2. **`users` ↔ `roles` & Append-Only `audit_events` (`APPROVED`):** Single V1 role per user (`users.role_id NOT NULL REFERENCES roles(role_id) ON DELETE RESTRICT`). Historical DBs (`Issue #16`): seed `roles` first, add `role_id` nullable, require explicit operational role mapping (never silently assigning elevated/arbitrary roles), and verify zero `NULL`s before `SET NOT NULL` + FK. Append-only `audit_events` is enforced via `REVOKE UPDATE, DELETE, TRUNCATE`, `SELECT`/`INSERT`-only RLS policies, and a `BEFORE UPDATE OR DELETE` trigger (`42501`).
3. **`investigations` Job-Attempt Consistency (`APPROVED`):** Adds `uq_scan_attempts_tenant_job_attempt UNIQUE (tenant_id, job_id, attempt_id)` on `scan_attempts` and a single 3-column FK `(tenant_id, job_id, attempt_id) -> scan_attempts(tenant_id, job_id, attempt_id) ON DELETE RESTRICT`.
4. **`reports` Investigation-Job Consistency (Option 4A — `APPROVED`):** Adds `uq_investigations_tenant_job_inv UNIQUE (tenant_id, job_id, investigation_id)` on `investigations` and enforces `fk_reports_tenant_job` + `fk_reports_tenant_job_inv (tenant_id, job_id, investigation_id) -> investigations(tenant_id, job_id, investigation_id) ON DELETE RESTRICT` (`MATCH SIMPLE`), with `reports.investigation_id UUID NULL` supporting both standalone and investigation-linked reports.

---

## 7. `AUD-05`, `AUD-06`, `AUD-07` & Cross-Section Consistency

- **`AUD-05` (`S10-05` Option A — `APPROVED` Design, 2026-11-29 — `NOT IMPLEMENTED`):** Explicitly separates **scanner-reported outcome** (JSONB `result_data->>'outcome'` in Structure A: `'SUCCESS'`, `'ERROR'`, `'TIMEOUT'`) from **persisted scanner-stage status** (`scanner_stage_results.status` CHECK: `'PENDING'`, `'RUNNING'`, `'COMPLETED'`, `'FAILED'`, `'TIMED_OUT'`, `'SKIPPED'`, `'UNAVAILABLE'`, `'CANCELLED'`). Resolves the `architecture.md` conflict where `§10.1` (line 228) mapped `'TIMEOUT'` → `'FAILED'` while `§14.3` (line 412) mapped `'ERROR'/'TIMEOUT'` → `'FAILED'/'TIMED_OUT'`:
  - `result_data->>'outcome' = 'SUCCESS'` → `scanner_stage_results.status = 'COMPLETED'` *(means stage execution succeeded, **not** that the file is `BENIGN` — confirmed findings still produce `MALICIOUS`)*
  - `result_data->>'outcome' = 'ERROR'` → `scanner_stage_results.status = 'FAILED'` *(unsuccessful stage execution)*
  - `result_data->>'outcome' = 'TIMEOUT'` → `scanner_stage_results.status = 'TIMED_OUT'` *(distinct unsuccessful stage execution; never collapsed into `'FAILED'`)*
  - `finalize_job_attempt()` and `record_stage_result()` treat both `'FAILED'` and `'TIMED_OUT'` as stage failures (neither can ever produce `COMPLETE` when `REQUIRED`, or force `BENIGN`), preserve historical stage results across retries (`attempt_id`), preserve confirmed `MALICIOUS` findings across all attempts even if another stage fails/times out, and keep `lifecycle_state`, `completeness`, and `verdict` independent.
- **`AUD-06` (`PROPOSED` / `DEC-XGB-THRESH` `DEFERRED`):** Future Detection Policy Layer reads `findings.detection_data->>'raw_score'` / `confidence_score` and writes `findings.classification` + `scan_jobs.verdict = 'SUSPICIOUS'` without altering `raw_score` separation.
- **`AUD-07`:** Archive-bomb bounds (`§10.4`), URL SSRF (`§10.5`), and JWT quarantine restoration (`§15.3`) block only their respective modules, **not** the core database contract.
- **Cross-Section Consistency:** Global lock order `scan_jobs → upload_sessions → scan_attempts → worker_leases` is deadlock-free across all 5 functions. Tenant context uses the **`APPROVED`** `app.current_tenant` convention (`architecture.md` §14.1).

