# Wryaith — Remaining Problem Register Dependencies

**Date:** 29 November 2026  
**Baseline:** [problem_register_reconciliation.md](file:///D:/Wryaith%20New/Final%20Output/Second%20Stage%20Audit/problem_register_reconciliation.md) (7 Partially Corrected + 9 Unresolved = 16 issues with remaining work)

---

| Issue | Current Status | Dependencies | Blocking Decision | Required Evidence | Proposed Resolution | Blocks Final Architecture Approval? |
|---|---|---|---|---|---|---|
| **Issue #2** | Partially Corrected / **DEFERRED** (4 sub-decisions) | Issues #3, #4, #5, #6, #8 | User approval of Issue #2A–#2D (`PROPOSED`) | Approved policy decisions + Outcome Scenarios `1..10` | Adopt `PROPOSED` Issue #2A–#2D recommendations | **Yes** |
| **Issue #3** | Partially Corrected (`CANCELLED`/`DELETED` open) | Issue #2C | User approval of `cancel_scan_job()` & `DELETED` semantics | `cancel_scan_job()` DDL + PG 16 tests | Define `cancel_scan_job()` (`PROPOSED`) & `DELETED` scope | **Yes** (for `CANCELLED`) |
| **Issue #4** | Partially Corrected | Issue #6, `NEW-03`, Detection Policy Layer | Approval of `NEW-03` `outcome` fix | `FN-06` + Outcome Scenario 2 | Apply `NEW-03` fix (`PROPOSED`); keep policy layer future | **Yes** (until `NEW-03` verified) |
| **Issue #5** | **DEFERRED** / Incomplete | Issue #2A (`attempt_id`), Issue #2B | User approval of `attempt_id` + stage retry taxonomy | `attempt_id` DDL + retry tests | Adopt `attempt_id` (`PROPOSED`); define transient vs terminal errors | **Yes** |
| **Issue #6** | Partially Corrected | Issues #2A–#2D, #7, `NEW-03`, `NEW-04`, `NEW-06` | Approval of `NEW-03`/`04`/`06` + Issue #2 decisions | `FN-04`, `FN-05`, `FN-06` in PG 16 | Apply `PROPOSED` PL/pgSQL fixes and execute PG 16 tests | **Yes** |
| **Issue #8** | **DEFERRED** | Issue #2B (required stages), Issue #2D (integrity) | User approval of #2B and #2D | Outcome Scenarios 1, 4, 9, 10 | Replace `v_required_stages := 1` & verify `input_hash` (`PROPOSED`) | **Yes** |
| **Issue #14** | Unresolved / **NOT EXECUTED** | Issues #13, #15, #23, #24, #25 | None (design approved) | `RLS-01`..`RLS-07` in PG 16 | Execute `SELECT`/`INSERT`/`UPDATE`/`DELETE` RLS tests on all 8 tables | **Yes** |
| **Issue #15** | Unresolved / **NOT EXECUTED** | Issues #14, #23, #25 | `search_path` investigation (`P-013`) | Role attribute & `has_table_privilege` checks in PG 16 | Verify `wryaith_app_user` & `wryaith_maint` in PG 16 | **Yes** |
| **Issue #17** | Partially Corrected / **NOT EXECUTED** | Issues #16, #18, #19, #20 | None | `DDL-04` migration test in PG 16 | Use §B.9 nullable-first backfill in Alembic | **No** (Design clear; DB test needed before prod) |
| **Issue #18** | Unresolved / **PROPOSED** | Issues #17, #19 | None | `DDL-04` orphan/mismatch query test | Add `WHERE j.job_id IS NULL` + mismatch checks | **No** (Implementation/migration gate) |
| **Issue #19** | Unresolved / **PROPOSED** | Issues #16, #17, #18 | None | `DDL-04` rerun idempotency test | Use Alembic revisions + `IF NOT EXISTS` guards | **No** (Implementation/migration gate) |
| **Issue #20** | Partially Corrected / **NOT EXECUTED** | `NEW-05`, Issue #17 | Approval of `ON DELETE SET NULL (staging_id)` | `DDL-02` in PG 16 | Apply composite FK fixes (`PROPOSED`) & test in PG 16 | **Yes** |
| **Issue #22** | Partially Corrected / **NOT EXECUTED** | Issues #21, #23, #25 | None | Fix `tenants.name`, `detection_data`, `discovered_at` & run | Update test SQL & execute in PG 16 | **No** (Test-script fix) |
| **Issue #23** | Unresolved / **NOT EXECUTED** | Issues #15, #25 | None | `RLS-01`..`RLS-07` run as `wryaith_app_user` | Expand check to all 8 tables & owner check | **Yes** |
| **Issue #24** | Pending / **NOT EXECUTED** | Issues #14, #23, #25 | None | `RLS-01`..`RLS-03` on `worker_leases` & `scan_results_cache` | Author & execute tests for remaining 6 tables | **Yes** |
| **Issue #25** | **NOT EXECUTED** | Issues #14, #15, #21–#24 | PostgreSQL 16 environment | Full `DDL` + `RLS` + `FN` test log | Execute full suite on isolated PG 16 DB | **Yes** |

