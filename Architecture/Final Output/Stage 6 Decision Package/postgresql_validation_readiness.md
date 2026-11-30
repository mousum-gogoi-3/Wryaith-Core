# Wryaith — PostgreSQL 16 Validation Readiness & `P-013` Investigation

**Date:** 29 November 2026  
**Execution Status:** **NOT EXECUTED** (PostgreSQL 16 & Docker unavailable)

---

## 1. Required Pre-Approval PostgreSQL 16 Tests (`NOT EXECUTED`)
All tests **must** execute against an isolated PostgreSQL 16.x database using the actual runtime application role **`wryaith_app_user`** (`NOSUPERUSER`, `NOBYPASSRLS`, non-table-owner), with `wryaith_maint_user` (`SET ROLE wryaith_maint`) tested separately:

- **`PG-01` (GAP-01):** Multi-stage commit / `record_stage_result()` + `finalize_job_attempt()` (`NOT EXECUTED`).
- **`PG-02` & `PG-04` (`DEC-2A`):** Independent `attempt_id` isolation + stage-level idempotency (`NOT EXECUTED`).
- **`PG-03`:** `claim_worker_leases()` (`NEW-01` fix), `recover_expired_leases()` (`NEW-02` `RETURN NEXT` fix), and stale-worker fencing (`NOT EXECUTED`).
- **`PG-05` (`DEC-2B`):** `REQUIRED` vs `OPTIONAL` policy snapshot & `SKIPPED`/`UNAVAILABLE` blocking `BENIGN` (`NOT EXECUTED`).
- **`PG-06` (`DEC-2C`):** Concurrent `cancel_scan_job()` vs `commit` race, `completed_at` set once, `MALICIOUS` preservation (`NOT EXECUTED`).
- **`PG-07` & `PG-08`:** `unique_active_lease_idx`, composite FKs `ON DELETE SET NULL (staging_id)`/`(batch_id)`, and tenant-scoped `idempotency_key` (`NOT EXECUTED`).
- **`PG-09`:** `SELECT`/`INSERT`/`UPDATE`/`DELETE` + `FORCE ROW LEVEL SECURITY` + `SET LOCAL app.current_tenant` + `NULLIF` + pool-reuse across **all 8 tenant tables** (`NOT EXECUTED`).
- **`PG-10`:** All Issue #6A rules (`SECURITY INVOKER`, `IN_PROGRESS`, `emitted_at` TZ, `p_findings` array, Structure B, `BIGINT` bounds, exact-1-row lease release) (`NOT EXECUTED`).
- **`PG-11`:** Outcome invariants (`FAILED`+`PARTIAL`+`MALICIOUS`) & idempotent Alembic migration reruns (`NOT EXECUTED`).

## 2. `P-013` `search_path` Investigation Plan (`DEFERRED` / `NEEDS MORE INVESTIGATION`)
- **Why Not Blindly Add `SET search_path`:** All Wryaith functions use `SECURITY INVOKER` (Issue #6A). Adding `SET search_path = public` without auditing could break resolution of `pg_catalog` operators or `btree_gist`/`pgcrypto` objects if installed in another schema (e.g., `extensions`), or alter caller expectations.
- **Required Investigation Before Deciding:**
  1. Audit exact schema placement of all 10+ tables, `lease_version_seq`, `btree_gist` (`int8range`, `gist__uuid_ops`), and `pgcrypto` (`gen_random_uuid()`).
  2. Test explicit schema qualification (`public.scan_jobs`, `pg_catalog.clock_timestamp()`) vs. `SET search_path` under `wryaith_app_user` and `wryaith_maint`.
  3. Confirm no user/app role has `CREATE` privilege on `public` (PostgreSQL 15+ revokes `CREATE` on `public` from `PUBLIC` by default, mitigating shadow-object hijacking).

