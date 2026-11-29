# Wryaith — Stage 4 Independent Review of PostgreSQL 16 Validation Plan

**Date:** 29 November 2026  
**Execution Status:** **NOT EXECUTED** (PostgreSQL 16 unavailable; no Docker/DB started)  
**Reviewed Document:** [postgresql_16_validation_plan.md](file:///D:/Wryaith%20New/Final%20Output/Stage%203%20Decision%20Resolution/postgresql_16_validation_plan.md)

---

## 1. Audit of Stage 3 Validation Plan

### Verified Coverage
Stage 3 covers all 8 RLS tenant tables (`scan_jobs`, `findings`, `scanner_stage_results`, `upload_sessions`, `upload_chunks`, `staging_files`, `worker_leases`, `scan_results_cache`), `SELECT`/`INSERT`/`UPDATE`/`DELETE`, `FORCE ROW LEVEL SECURITY`, `app.current_tenant` with `SET LOCAL`, `wryaith_app_user`/`wryaith_maint`, `SECURITY INVOKER`, JSONB/timestamp/`BIGINT` checks, and 10 outcome scenarios.

### Identified Gaps & Inadequate Specifications
1. **Test Structure:** Stage 3 tables lacked per-test `Preconditions`, `Setup`, `Action`, `Failure Condition`, and `Cleanup` fields.
2. **Multi-Stage `commit_job_results()` Gap (`GAP-01`):** Stage 3 did not test `v_required_stages > 1`, which exposes the defect where `commit_job_results()` releases the lease and marks `FAILED` after Stage 1.
3. **Cancellation Race Tests (`GAP-02`):** Missing concurrent `cancel_scan_job()` vs. `commit_job_results()` lock-serialization test.
4. **Single-Active-Lease Index (`GAP-03`):** Missing direct test of `unique_active_lease_idx` rejecting concurrent `ACTIVE` leases.
5. **`batches` Composite FK (`GAP-04`) & Idempotency (`GAP-05`):** Missing `batches` `ON DELETE SET NULL (batch_id)` and `unique_idempotency_key_per_tenant` cross-tenant tests.
6. **Attempt Isolation & `BIGINT` Boundary Details (`GAP-06`):** Stage 3 did not explicitly test `file_offset` / `bytes_affected` at `0` and `9223372036854775807` (`BIGINT` max) vs `9223372036854775808` (overflow) and fractional numbers (`1.5`), nor `attempt_id` isolation across 2 consecutive attempts where Attempt 1 had 1 `COMPLETED` stage and Attempt 2 has 0.

---

## 2. Missing & Corrected Test Specifications (`NOT EXECUTED` — Live PG 16 Required)

| Test ID | Preconditions | Setup | Action | Expected Result | Failure Condition | Cleanup | Live PG 16? |
|---|---|---|---|---|---|---|---|
| **GAP-01** | Fresh schema + `wryaith_app_user` | Job in `IN_PROGRESS`, `ACTIVE` lease, `2` required stages | Call current single-stage `commit_job_results()` for Stage 1 vs revised multi-stage design | Current SQL fails (releases lease early); revised design keeps `IN_PROGRESS` until all stages commit | Stage 1 prematurely finalizes job or drops lease | `ROLLBACK` | Yes |
| **GAP-02** | Two concurrent PG 16 sessions | Job in `IN_PROGRESS`, `ACTIVE` lease | Session 1 calls `cancel_scan_job()`; Session 2 calls `commit_job_results()` | `FOR UPDATE` serializes both; winner sets terminal state & `completed_at` once; loser fails cleanly | Deadlock, double-set `completed_at`, or overwritten terminal state | `ROLLBACK` | Yes |
| **GAP-03** | Fresh schema | Job in `IN_PROGRESS` with `ACTIVE` lease | Attempt second `INSERT INTO worker_leases (..., lease_status='ACTIVE')` | Fails with SQLSTATE `23505` (`unique_active_lease_idx`) | Two `ACTIVE` leases exist for one `job_id` | `ROLLBACK` | Yes |
| **GAP-04** | Fresh schema + Tenant A | Batch A1 + Job J1 referencing `(tenant_A, batch_A1)` | `DELETE FROM batches WHERE batch_id = batch_A1` | `J1.batch_id = NULL`, `J1.tenant_id = tenant_A` | `tenant_id` nulled or `scan_jobs` deleted | `ROLLBACK` | Yes |
| **GAP-05** | Fresh schema + Tenants A & B | Job J1 with `(tenant_A, 'k1')` | `INSERT ... ON CONFLICT (tenant_id, idempotency_key) DO NOTHING` for `(tenant_A, 'k1')` and `(tenant_B, 'k1')` | Tenant A inserts `0` rows; Tenant B inserts `1` row | Duplicate Tenant A job or cross-tenant key collision | `ROLLBACK` | Yes |
| **GAP-06** | Fresh schema + `wryaith_app_user` | Job in `IN_PROGRESS`, `ACTIVE` lease | Pass `file_offset = 0`, `9223372036854775807`, `9223372036854775808`, `1.5`, `-1` in `p_findings` | `0` and `9223372036854775807` succeed; `9223372036854775808`, `1.5`, `-1` raise `22023` and roll back | Overflow/fractional/negative accepted | `ROLLBACK` | Yes |
