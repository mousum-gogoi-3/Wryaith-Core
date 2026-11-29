# Wryaith — Stage 10: PostgreSQL Database Implementation Readiness & Pre-Implementation Handoff

**Date:** 2026-11-29  
**Stage:** Stage 10P — Consolidated Database Implementation Handoff  
**Baseline Architecture:** `D:\Wryaith New\Final Output\architecture.md` (v2.1, SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)  
**Companion Documents:**
- [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md)
- [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md)

---

## 1. Executive Governance & Readiness Verdict

- **Design Decisions (`S10-01`–`S10-05`, Option A):** **`APPROVED`** (2026-11-29)
- **SQL Implementation:** **`NOT IMPLEMENTED`**
- **Alembic Migrations:** **`NOT CREATED`**
- **PostgreSQL Validation (`PG-01`–`PG-11`):** **`NOT EXECUTED`**
- **Runtime Integration Tests:** **`NOT EXECUTED`**
- **Production Readiness:** **`NOT ESTABLISHED`**

> [!IMPORTANT]
> **Design approval is NOT implementation, migration, or deployment authorization.** All five Stage 10 database design decisions (`S10-01` through `S10-05`) are **`APPROVED`** as design specifications, and the contract is **design-complete** for controlled Phase-1 Alembic/DDL authoring, subject to the outstanding gates and non-executed validation suites below.

---

## 2. Consolidated Pre-Implementation Database Handoff

### A. Approved Design Baseline (`S10-01` through `S10-05` — `APPROVED`, 2026-11-29)

1. **`S10-01` (`AUD-01` — Option A, Full Contract Adoption):**
   - Canonical PostgreSQL 16 DDL for `stage_policy` (immutable content columns via `BEFORE UPDATE` trigger, mutable `is_active` only, engine allowlist & disjoint-set `CHECK`s), `scan_attempts` (9th RLS table, `ended_at >= started_at`, single-`IN_PROGRESS` partial unique index), `model_versions` (64-hex SHA-256, `ACTIVE` requires `APPROVED`), `scan_jobs.accepted_at` + `chk_scan_jobs_policy_tuple` + `chk_scan_jobs_policy_at_accepted` + `BEFORE INSERT OR UPDATE` post-acceptance immutability trigger, and core table adjustments (`worker_leases.attempt_id`, `scanner_stage_results.attempt_id`, `findings.attempt_id`, `findings.stage_order`, `upload_chunks`, `staging_files`, `scan_jobs` indexes).
   - Five PL/pgSQL **behavioral contracts** (`record_stage_result()` with `22023` duplicate-`evidence_id` check, exhaustive `IS NOT DISTINCT FROM` replay comparison, and `SQLSTATE 'P0001'` `STAGE_RESULT_CONFLICT`; `finalize_job_attempt()`; `cancel_scan_job()`; per-tenant `p_tenant_id`-scoped `claim_worker_leases()` and `recover_expired_leases()` discovering tenants from non-RLS `tenants`) using `SECURITY INVOKER`, `app.current_tenant`, `ROW_COUNT = 1` assertions, and global lock order `scan_jobs -> upload_sessions -> scan_attempts -> worker_leases`.
2. **`S10-02` (`AUD-02` — Option A, Explicit Finding Provenance):**
   - `uq_stage_results_tenant_stage_composite UNIQUE (tenant_id, stage_result_id, attempt_id, scanner_engine, stage_order)` on `scanner_stage_results`, and `findings.stage_result_id UUID NOT NULL` with single 5-column composite FK `fk_findings_tenant_stage_composite` (`ON DELETE RESTRICT`, replacing `S10-01`'s 3-column `fk_findings_attempt_stage` on implementation while preserving `fk_findings_tenant_attempt` and `fk_findings_tenant_job`).
3. **`S10-03` (`AUD-03` — Option A, Remove `DELETED` from `scan_jobs`):**
   - Remove `'DELETED'` from `scan_jobs.lifecycle_state` (and legacy `status` during deprecation) `CHECK`; retain `'DELETED'` solely on `staging_files.status` for confirmed physical byte removal; keep retention-policy schema **`DEFERRED`**; preserve historical evidence/investigations/reports and block `CHECK` validation until ambiguous historical `'DELETED'` `scan_jobs` rows receive an explicit operational decision (`Issue #16`).
4. **`S10-04` (`AUD-04` — Option A, Full Supporting-Table Adoption):**
   - Expand `FORCE ROW LEVEL SECURITY` (`app.current_tenant`) from **9** to **16** tenant-scoped tables (adding `batches`, `users`, `api_keys`, `devices`, `investigations`, `reports`, `audit_events`), plus global `SELECT`-only `roles` catalog.
   - Five approved sub-choices: (1) Option 1A API-key pre-auth (`tenant_id` untrusted routing hint, `set_config('app.current_tenant', $1, true)`, `UNIQUE (tenant_id, key_prefix)`, CSPRNG `>= 256`-bit secret, constant-time verify, uniform `401` + rollback); (2) single V1 role per user via `users.role_id` (`ON DELETE RESTRICT`, `Issue #16` explicit-mapping backfill, DB-enforced append-only `audit_events`); (3) `investigations` 3-column FK `(tenant_id, job_id, attempt_id)` (`ON DELETE RESTRICT`); (4) `reports` 3-column FK `(tenant_id, job_id, investigation_id)` (`ON DELETE RESTRICT`, `MATCH SIMPLE`); (5) `reports.investigation_id` Option 4A nullable.
5. **`S10-05` (`AUD-05` — Option A, Explicit Scanner Outcome Mapping):**
   - `SUCCESS` → `COMPLETED`, `ERROR` → `FAILED`, `TIMEOUT` → `TIMED_OUT` (distinct persisted statuses; `SUCCESS` does not imply `BENIGN`; retries never overwrite historical stage results; `FAILED`/`TIMED_OUT` never erase confirmed `MALICIOUS` findings; `lifecycle_state`, `completeness`, and `verdict` remain independent).

### B. Implementation Scope (Future — `NOT IMPLEMENTED` / `NOT CREATED`)

- Canonical PostgreSQL 16 DDL for all 16 tenant-scoped tables + 4 non-RLS tables (`tenants`, `roles`, `stage_policy`, `model_versions`).
- Composite unique keys, `CHECK` constraints, partial unique indexes (`uq_scan_attempts_one_in_progress`, `idx_model_versions_one_active`, `unique_active_lease_idx`), and composite FKs.
- `ENABLE` + `FORCE ROW LEVEL SECURITY` (`app.current_tenant`) across all 16 tenant-scoped tables.
- Triggers & immutability rules: `stage_policy` content-immutability trigger, `scan_jobs` `BEFORE INSERT OR UPDATE` post-acceptance immutability trigger, and `audit_events` `BEFORE UPDATE OR DELETE` trigger (`42501`).
- Five executable PL/pgSQL functions (`record_stage_result()`, `finalize_job_attempt()`, `cancel_scan_job()`, `claim_worker_leases()`, `recover_expired_leases()`) translated from the approved behavioral contracts.
- Ordered, reversible Alembic migrations + `Issue #16` historical-data inspection/backfill gates.
- Role & privilege configuration (`wryaith_app` / `wryaith_app_user` `NOSUPERUSER` `NOBYPASSRLS` non-owner; `REVOKE UPDATE, DELETE, TRUNCATE` on `audit_events`; `SELECT`-only on `roles` and `tenants`).
- **Unresolved implementation details explicitly noted:** `tenants` active/status column DDL confirmation for worker tenant discovery (`tenants` currently specifies `name` and `tenant_id` in `architecture.md` §13.1); exact operational backfill decisions if migrating a non-empty pre-V1 database (`Issue #16`).

### C. Outstanding Audit Findings & Gates

| Item | Design Status | Implementation / Validation Status |
| :--- | :--- | :--- |
| `AUD-01` (Canonical DDL & 5 PL/pgSQL Functions) | `APPROVED` (`S10-01`) | `NOT IMPLEMENTED` / `NOT EXECUTED` |
| `AUD-02` (`findings.stage_result_id` 5-col FK) | `APPROVED` (`S10-02`) | `NOT IMPLEMENTED` / `NOT EXECUTED` |
| `AUD-03` (`scan_jobs.DELETED` removal & `Issue #16`) | `APPROVED` (`S10-03`) | `NOT IMPLEMENTED` / `NOT EXECUTED` |
| `AUD-04` (Supporting Tables & 16-Table RLS) | `APPROVED` (`S10-04`) | `NOT IMPLEMENTED` / `NOT EXECUTED` |
| `AUD-05` (`FAILED` vs `TIMED_OUT` mapping) | `APPROVED` (`S10-05`) | `NOT IMPLEMENTED` / `NOT EXECUTED` |
| `AUD-06` (`SUSPICIOUS` SQL assignment path) | Future Detection Policy Layer | `NOT IMPLEMENTED` (pending Detection Policy Layer) |
| `AUD-07` (Archive-bomb bounds, URL SSRF, JWT quarantine) | Module-scoped `PROPOSED` | `NOT IMPLEMENTED` |
| `DEC-P013` (`SECURITY DEFINER` `search_path` hardening) | **`DEFERRED`** | `NOT EXECUTED` |
| `DEC-XGB-THRESH` (XGBoost numeric thresholds) | **`DEFERRED`** | `NOT EXECUTED` |
| Retention-policy schema & archival/purge | **`DEFERRED`** | `NOT IMPLEMENTED` |
| PostgreSQL validation (`PG-01`–`PG-11`) | `APPROVED` Gate (`DEC-PGSQL`) | **`NOT EXECUTED`** |
| ClamAV 1.5, Windows 11 `LocalService`, XGBoost eval | `APPROVED` / Gate | **`NOT EXECUTED`** |

### D. Proposed Implementation Sequence (Plan Only — Not Authorized for Execution)

| Phase | Scope & Deliverables | Dependencies | Required Validation | Blocking Conditions |
| :--- | :--- | :--- | :--- | :--- |
| **Phase 1: Core & Supporting DDL** | Ordered Alembic migrations for 16 RLS tables + 4 global/root tables, constraints, triggers, and `wryaith_app_user` privileges. | `S10-01`–`S10-04` (`APPROVED`) | Fresh-install DDL & privilege checks (`rolsuper = false`, `rolbypassrls = false`, `FORCE RLS`). | Historical DBs (`Issue #16`) blocked from `SET NOT NULL` / `VALIDATE CONSTRAINT` until operational backfill decisions complete. |
| **Phase 2: PL/pgSQL Functions** | Implement executable SQL bodies for `record_stage_result()`, `finalize_job_attempt()`, `cancel_scan_job()`, `claim_worker_leases()`, `recover_expired_leases()`. | Phase 1 DDL, `S10-01`, `S10-02`, `S10-05` | Unit/SQL tests for lock order, `ROW_COUNT = 1`, `P0001` replay conflict, `22023` dup `evidence_id`, `SKIP LOCKED`. | Must preserve `SECURITY INVOKER` and `app.current_tenant`. |
| **Phase 3: `PG-01`–`PG-11` Gate** | Execute full PostgreSQL 16 validation suite as `wryaith_app_user`. | Phases 1 & 2 | `PG-01`–`PG-11` pass + `DEC-P013` live schema inspection. | Production DB sign-off blocked until `PG-01`–`PG-11` pass. |
| **Phase 4: App & External Integration** | FastAPI/SQLAlchemy persistence, Option 1A API-key auth, worker per-tenant loop, ClamAV/Win11/XGBoost modules (`AUD-06`, `AUD-07`). | Phase 3 | Live ClamAV 1.5, Win11 `LocalService`, XGBoost held-out eval (`DEC-XGB-THRESH`). | `DEC-XGB-THRESH` & module bounds finalized in respective milestones. |
