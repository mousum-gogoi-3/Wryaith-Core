# Wryaith — Stage 10: User Decision Sheet (PostgreSQL 16 Database Contract)

**Date:** 2026-11-29  
**Stage:** Stage 10 — PostgreSQL Database Contract Design and Gap Resolution  
**Baseline Architecture:** `D:\Wryaith New\Final Output\architecture.md` (v2.1, SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)  
**Companion Report:** [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md)

---

## 1. Purpose & Separation of Governance States

This decision sheet records the **`APPROVED`** design status of all five Stage 10 database decisions (**`S10-01` through `S10-05` Option A, 2026-11-29**), resolving Stage 9 audit findings `AUD-01` through `AUD-05` at the design level.

> [!IMPORTANT]
> **`S10-01`–`S10-05` (Option A) are `APPROVED` as design decisions (2026-11-29).**
> **Implementation & Validation Status:** SQL scripts and schema remain **`NOT IMPLEMENTED`**, Alembic migrations remain **`NOT CREATED`**, PostgreSQL validation (`PG-01`–`PG-11`) and runtime integration tests remain **`NOT EXECUTED`**, production readiness is **`NOT ESTABLISHED`**, and `DEC-XGB-THRESH`, `DEC-P013`, and retention-policy schema remain **`DEFERRED`**.
> Already-`APPROVED` decisions from Stage 7D / Stage 8 (Section 2) — including transaction-scoped `app.current_tenant` (`DEC-2A`, `architecture.md` §14.1) — remain **locked**.

Allowed status labels used in this document: `APPROVED`, `PROPOSED`, `DEFERRED`, `UNRESOLVED`, `UNVERIFIED`, `NOT EXECUTED`.

---

## 2. Already-APPROVED Decisions (Locked Baseline — Do Not Re-Decide)

The following decisions were explicitly `APPROVED` by the user on 29 November 2026 and integrated into `architecture.md` v2.1:

| Decision ID | Decision Summary | Status |
| :--- | :--- | :--- |
| `DEC-GAP01` (Option 2) | Multi-stage incremental commit model (`record_stage_result()` + `finalize_job_attempt()`, superseding legacy single-stage `commit_job_results()`) | `APPROVED` |
| `DEC-2A` (Option A) | PostgreSQL 16 row-level security (RLS) using transaction-scoped `SET LOCAL app.current_tenant` and `NULLIF(current_setting('app.current_tenant', true), '')::uuid` with `FORCE ROW LEVEL SECURITY` across 9 baseline tables *(note: an earlier `app.tenant_id` prompt reference was a corrected prompt inconsistency; `app.current_tenant` remains `APPROVED`)* | `APPROVED` |
| `DEC-2B` (Profile B) | Scan pipeline stage composition, retry/backoff, and lease recovery profile | `APPROVED` |
| `DEC-2C` (Option A) | Canonical lifecycle/state model for scan jobs, staging files, and worker leases | `APPROVED` |
| `DEC-2D` (Option A) | Security & operational baseline (`SECURITY INVOKER` default for PL/pgSQL functions, Issue #6A rules) | `APPROVED` |
| `DEC-CLAM` (Option A) | ClamAV 1.5 integration and timeout/fallback policy | `APPROVED` |
| `DEC-WIN` (Option A) | Windows 11 `LocalService` execution and isolation model | `APPROVED` |
| `DEC-PGSQL` | Mandatory PostgreSQL runtime validation gate (`PG-01` through `PG-11`) prior to production release | `APPROVED` (Gate) / `NOT EXECUTED` (Tests) |

### Explicitly `DEFERRED` Decisions (Remain `DEFERRED` in Stage 10)

| Decision ID | Description | Status |
| :--- | :--- | :--- |
| `DEC-XGB-THRESH` | XGBoost classification / escalation threshold tuning (requires offline dataset evaluation) | `DEFERRED` |
| `DEC-P013` | `SET search_path` hardening on `SECURITY DEFINER` functions (not needed while all V1 functions remain `SECURITY INVOKER`) | `DEFERRED` |

---

## 3. New `PROPOSED` Stage 10 Decisions Requiring User Approval

### Decision `S10-01` (`AUD-01` — HIGH): Canonical DDL & PL/pgSQL Behavioral Contracts

- **Current Status:** **`APPROVED` — Option A (Full Contract Adoption, 2026-11-29)** *(Design `APPROVED` | SQL/Schema `NOT IMPLEMENTED` | Alembic Migrations `NOT CREATED` | `PG-01`–`PG-11` `NOT EXECUTED`)*
- **Problem Addressed:** `architecture.md` v2.1 introduced `stage_policy`, `scan_attempts`, `model_versions`, `record_stage_result()`, `finalize_job_attempt()`, and `cancel_scan_job()` in prose without complete PostgreSQL 16 DDL, constraints, indexes, RLS policies, or PL/pgSQL behavioral contracts.
- **Approved Option (Option A — Full Contract Adoption, Stage 10A–10G Corrected Design):**
  - Adopt the complete PostgreSQL 16 DDL for `stage_policy` (immutable content columns via `BEFORE UPDATE` trigger, mutable `is_active` only, engine allowlist & disjoint-set `CHECK`s, `FOR SHARE` validation at `ACCEPTED`, `accepted_at TIMESTAMPTZ` + `chk_scan_jobs_policy_tuple` + `chk_scan_jobs_policy_at_accepted` + `BEFORE INSERT OR UPDATE` post-acceptance immutability trigger keeping policy fields `NULL` before `ACCEPTED`/pre-acceptance `CANCELLED` while preserving `accepted_at` and the snapshot across post-acceptance `CANCELLED`, `FAILED`, `COMPLETED`, and retries), `scan_attempts` (9th RLS table, `ended_at >= started_at`, single-`IN_PROGRESS` partial unique index), and `model_versions` (64-hex SHA-256 check, `ACTIVE` requires `APPROVED`), plus core table adjustments (`worker_leases.attempt_id`, `scanner_stage_results.attempt_id`, `findings.attempt_id`, `findings.stage_order INTEGER NOT NULL` + `fk_findings_attempt_stage` + `idx_findings_stage_scope`, `upload_chunks`, `staging_files`, `scan_jobs` indexes) and `Issue #16` separate migration paths (fresh install vs. existing historical `scan_jobs`—distinguishing pre-acceptance, proven post-acceptance, and ambiguous `CANCELLED` rows without fabricating data—and historical `findings`/`scanner_stage_results` requiring an explicit operational decision and maintenance window before `SET NOT NULL` or constraint validation).
  - **Separation from `S10-02`:** `S10-01` covers `findings.attempt_id` and `findings.stage_order` for stage-isolated replay. `findings.stage_result_id` and `uq_stage_results_tenant_stage_composite` remain strictly conditional on separate `S10-02` approval.
  - Adopt the 5 PL/pgSQL **behavioral contracts** (`record_stage_result()` rejecting duplicate `evidence_id`s in a request with `22023`, performing exhaustive `IS NOT DISTINCT FROM` replay comparison scoped strictly to `(tenant_id, attempt_id, scanner_engine, stage_order)` across all persisted `findings` and `result_data` fields, returning existing `stage_result_id` on exact replay without duplicate inserts, and raising `SQLSTATE 'P0001'` `STAGE_RESULT_CONFLICT` with atomic rollback on conflicting replay; `finalize_job_attempt()`; `cancel_scan_job()`; and per-tenant `p_tenant_id`-scoped `claim_worker_leases()` / `recover_expired_leases()` discovering eligible tenants from the non-RLS `tenants` directory with lifecycle filtering confirmed against canonical `tenants` DDL), all using `SECURITY INVOKER` (default), `app.current_tenant` RLS enforcement, `ROW_COUNT` assertions, and global lock order `scan_jobs -> upload_sessions -> scan_attempts -> worker_leases`.
- **Alternatives Considered:**
  - *Option B — Minimal DDL Only (defer PL/pgSQL contracts to application SQLAlchemy code):* Rejected.
- **Consequences:**
  - Enables deterministic Alembic migration authoring once remaining Stage 10 decisions are resolved, while `PG-01`–`PG-11` runtime validation remains `NOT EXECUTED`; requires per-tenant worker loop invocation for `claim_worker_leases()` and `recover_expired_leases()`.
  - **Approval Record:** **`APPROVED` (Option A — 2026-11-29)**

---

### Decision `S10-02` (`AUD-02` — MEDIUM): `findings` Provenance Link to `scanner_stage_results`

- **Current Status:** **`APPROVED` — Option A (Explicit Finding Provenance with Single 5-Column Composite FK, 2026-11-29)** *(Design `APPROVED` | SQL `NOT IMPLEMENTED` | Alembic Migrations `NOT CREATED` | `PG-01`–`PG-11` `NOT EXECUTED`)*
- **Problem Addressed:** `architecture.md` §12.3 noted that `findings` lacked a direct `stage_result_id` surrogate link to `scanner_stage_results`.
- **Approved Schema Changes (Option A — 2026-11-29):**
  - Add `CONSTRAINT uq_stage_results_tenant_stage_composite UNIQUE (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)` on `scanner_stage_results` (whose primary key is `stage_result_id`, not `id`).
  - Add `stage_result_id UUID NOT NULL` on `findings` and replace `S10-01`'s 3-column `fk_findings_attempt_stage` on implementation with the single 5-column composite FK `CONSTRAINT fk_findings_tenant_stage_composite FOREIGN KEY (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order) REFERENCES scanner_stage_results(tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order) ON DELETE RESTRICT`, populated atomically inside `record_stage_result()` from `v_stage_result_id` (while preserving `fk_findings_tenant_attempt` and `fk_findings_tenant_job`).
  - On existing DBs (`Issue #16`), `stage_result_id` is added nullable first without fabricating stage results or provenance, enforcing `NOT NULL` and `fk_findings_tenant_stage_composite` only after historical rows are accounted for under an explicit operational decision.
- **Approval Record:** **`APPROVED` (Option A — 2026-11-29)**

---

### Decision `S10-03` (`AUD-03` — MEDIUM): Remove `DELETED` from `scan_jobs` Lifecycle

- **Current Status:** **`APPROVED` — Option A (Remove `'DELETED'` from `scan_jobs` Lifecycle, 2026-11-29)** *(Design `APPROVED` | SQL `NOT IMPLEMENTED` | Alembic Migrations `NOT CREATED` | `PG-01`–`PG-11` `NOT EXECUTED` | Retention-Policy Schema `DEFERRED`)*
- **Approved Conditions (Option A — 2026-11-29):**
  - Remove `'DELETED'` from `scan_jobs.lifecycle_state` (and legacy `scan_jobs.status` during deprecation) `CHECK` constraint without introducing new lifecycle states; keep `lifecycle_state`, `completeness`, and `verdict` independent (`COMPLETED`, `FAILED`, `CANCELLED` remain the only terminal `scan_jobs` states).
  - Keep `staging_files.status = 'DELETED'` solely for confirmed successful physical removal of staged file bytes (pending/failed cleanup gap documented for future decision).
  - Keep retention-policy schema and implementation **`DEFERRED`** pending separate design and approval.
  - Under `Issue #16`: audit historical `'DELETED'` `scan_jobs` rows before tightening constraints; never automatically classify ambiguous historical records or fabricate values/timestamps; preserve `findings`, `scan_attempts`, `scanner_stage_results`, `investigations`, and `reports`; block `CHECK` validation until ambiguous historical rows receive an explicit operational decision.
- **Approval Record:** **`APPROVED` (Option A — 2026-11-29)**

---

### Decision `S10-04` (`AUD-04` — MEDIUM): Supporting V1 Tables DDL & RLS Expansion (9 -> 16 Tables)

- **Current Status:** **`APPROVED` — Option A (2026-11-29)** *(Design `APPROVED` | SQL `NOT IMPLEMENTED` | Alembic Migrations `NOT CREATED` | `PG-01`–`PG-11` `NOT EXECUTED` | Retention-Policy Schema `DEFERRED`)*
- **Approved Scope & Five Approved Choices (Option A — 2026-11-29):**
  - **16 RLS-Protected Tenant Tables (`FORCE ROW LEVEL SECURITY` via `app.current_tenant`):** 9 baseline tables + 7 additions (`batches`, `users`, `api_keys`, `devices`, `investigations`, `reports`, `audit_events`), plus global `SELECT`-only `roles` catalog.
  1. **API-Key Pre-Authentication:** **Option 1A** — tenant-aware token/header (`tenant_id` is an untrusted routing hint only); `set_config('app.current_tenant', $1, true)`, `UNIQUE (tenant_id, key_prefix)`, CSPRNG `>= 256`-bit secret, constant-time verify against `key_hash`, uniform `401` + txn rollback on failure; Option 1B & `SECURITY DEFINER` rejected.
  2. **Users & Roles:** Single V1 role per user via `users.role_id UUID NOT NULL REFERENCES roles(role_id) ON DELETE RESTRICT` (`Issue #16` explicit-mapping backfill on historical DBs; append-only `audit_events` enforced via `REVOKE`, RLS policies, and trigger).
  3. **Investigations:** 3-column composite FK `(tenant_id, job_id, attempt_id)` → `scan_attempts(tenant_id, job_id, attempt_id) ON DELETE RESTRICT` (with `uq_scan_attempts_tenant_job_attempt`).
  4. **Reports Composite FK:** 3-column composite FK `(tenant_id, job_id, investigation_id)` → `investigations(tenant_id, job_id, investigation_id) ON DELETE RESTRICT` (`MATCH SIMPLE`), alongside `fk_reports_tenant_job`.
  5. **`reports.investigation_id` Nullability:** **Option 4A** — nullable (`UUID NULL`), supporting both standalone job reports and investigation-linked reports with zero cross-tenant/cross-job mismatch.
- **Approval Record:** **`APPROVED` (Option A — 2026-11-29)**

---

### Decision `S10-05` (`AUD-05` — LOW): Scanner Outcome vs. Persisted Stage Status Mapping

- **Current Status:** **`APPROVED` — Option A (Explicit Scanner Outcome Mapping, 2026-11-29)** *(Design `APPROVED` | SQL `NOT IMPLEMENTED` | Alembic Migrations `NOT CREATED` | `PG-01`–`PG-11` `NOT EXECUTED`)*
- **Approved Mapping (Option A — 2026-11-29):**
  - Scanner-reported outcome (`result_data->>'outcome'`) → Persisted `scanner_stage_results.status`:
    - `SUCCESS` → `COMPLETED` *(means the scanner stage executed successfully; does **not** mean the scanned file is `BENIGN`)*
    - `ERROR` → `FAILED` *(unsuccessful scanner-stage execution)*
    - `TIMEOUT` → `TIMED_OUT` *(distinct unsuccessful scanner-stage execution; never collapsed into `FAILED`)*
  - **Mandatory Preserved Semantics:** Retries create/preserve historical execution records without overwriting earlier scanner-stage results; a failed or timed-out stage never erases confirmed `MALICIOUS` findings from another stage or attempt; `scan_jobs.lifecycle_state`, `completeness`, and `verdict` remain independent dimensions; `record_stage_result()` and `finalize_job_attempt()` implement consistent behavior with this mapping; a stage failure never forces the overall verdict to `BENIGN` or erases an established `MALICIOUS` verdict.
- **Approval Record:** **`APPROVED` (Option A — 2026-11-29)**

---

## 4. Summary Approval Checklist

| Item | Summary | Approved Option | Status | User Sign-Off |
| :--- | :--- | :--- | :--- | :--- |
| `S10-01` | `AUD-01` Canonical DDL & 5 PL/pgSQL Behavioral Contracts | Option A | **`APPROVED`** (Design, 2026-11-29) / `NOT IMPLEMENTED` | Approved Option A (2026-11-29) |
| `S10-02` | `AUD-02` `findings.stage_result_id` (`NOT NULL`, 5-column composite FK `fk_findings_tenant_stage_composite` `ON DELETE RESTRICT`) | Option A | **`APPROVED`** (Design, 2026-11-29) / `NOT IMPLEMENTED` | Approved Option A (2026-11-29) |
| `S10-03` | `AUD-03` Remove `'DELETED'` from `scan_jobs` | Option A | **`APPROVED`** (Design, 2026-11-29) / `NOT IMPLEMENTED` | Approved Option A (2026-11-29) |
| `S10-04` | `AUD-04` Supporting Tables DDL & 16-Table RLS (Opt 1A & 4A) | Option A | **`APPROVED`** (Design, 2026-11-29) / `NOT IMPLEMENTED` | Approved Option A (2026-11-29) |
| `S10-05` | `AUD-05` Scanner Outcome (`SUCCESS`/`ERROR`/`TIMEOUT`) → DB Status (`COMPLETED`/`FAILED`/`TIMED_OUT`) | Option A | **`APPROVED`** (Design, 2026-11-29) / `NOT IMPLEMENTED` | Approved Option A (2026-11-29) |

