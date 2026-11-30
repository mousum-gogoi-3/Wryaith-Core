# Wryaith — Problem Register Reconciliation (Issues 1–25)

**Date:** 29 November 2026  
**Source Register:** [Wryaith_Problem_Register_FINAL.md](file:///D:/Wryaith%20New/Problem%20Register/Wryaith_Problem_Register_FINAL.md) §13  
**Reconciled Against:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) and [architecture_audit_report.md](file:///D:/Wryaith%20New/Final%20Output/architecture_audit_report.md)

---

## 1. Mathematical Reconciliation of Stage 1 Counts

The Stage 1 completion report stated **"10 issues corrected in documentation"** while listing **9** IDs (`1, 7, 9, 10, 11, 12, 13, 16, 21`) and separately mentioning **4** partial corrections (`3, 17, 20, 22`). That count was mathematically inconsistent.

**Corrected & Reconciled Totals (25 Original Issues):**
- **Fully Corrected in Documentation:** **9** (`Issues 1, 7, 9, 10, 11, 12, 13, 16, 21`)
- **Partially Corrected in Documentation (remaining gaps/deferred items):** **7** (`Issues 2, 3, 4, 6, 17, 20, 22`)
- **Unresolved / Deferred / Pending / Needs Runtime Validation:** **9** (`Issues 5, 8, 14, 15, 18, 19, 23, 24, 25`)
- **Total:** `9 + 7 + 9 = 25` (100% accounted for; partial corrections are **not** counted as fully corrected).
- **Runtime / PostgreSQL 16 Executed:** **0 / 25** (`NOT EXECUTED`).

---

## 2. Issue-by-Issue Reconciliation Table (All 25 Issues)

| # | Original Status | First-Audit Change | `architecture.md` Section | Complete? | Runtime Verification Required? | Independently Verified Status | Remaining Action |
|---|---|---|---|---|---|---|---|
| **1** | Corrected | Retained `RETRY_PENDING` → `IN_PROGRESS` | §12.2 | Yes (Docs) | Yes (DB test) | **CORRECTED** (Docs) / **NOT EXECUTED** | Verify in worker claim integration tests. |
| **2** | Next | Reconciled `FAILED`+`MALICIOUS` vs `COMPLETED`; kept 4 sub-decisions `DEFERRED` | §12.1, §12.2, §18 | Partial | Yes | **APPROVED** (3D model) / **DEFERRED** (4 sub-decisions) | Resolve 4 deferred Issue #2 sub-decisions. |
| **3** | Needs inspection | Documented `completed_at` `NULL` vs terminal-set rules; marked `CANCELLED` `DEFERRED` | §12.1, §12.2 | Partial | Yes | **CORRECTED** (existing paths) / **DEFERRED** (`CANCELLED`) | Design `CANCELLED` persistence & `DELETED` semantics. |
| **4** | Potential logic defect | Preserved `MALICIOUS` precedence; flagged `NEW-03` (`'COMPLETED'` hardcode) | §12.1, §14.3 | Partial | Yes | **APPROVED** (principle) / **PROPOSED** (`NEW-03` fix) | Apply `NEW-03` `outcome` fix; build Detection Policy Layer. |
| **5** | Needs inspection | Distinguished lease-expiry retry from undefined stage retry | §12.2, §18 | No | Yes | **DEFERRED / INCOMPLETE** | Define stage-level retryability & `attempt_id` isolation. |
| **6** | Needs full review | Preserved Issue #6A checks; added `NEW-03`, `NEW-04`, `NEW-06` fixes | §12.3, §14.3 | Partial | Yes | **APPROVED** (#6A) / **PROPOSED** (fixes) | Test `commit_job_results()` in PG 16. |
| **7** | Needs full review | Retained `ROW_COUNT != 1` lease release; removed stale §A.9 note | §14.3 | Yes (Docs) | Yes | **CORRECTED** (Docs) / **NOT EXECUTED** | Test 0-row / 1-row lease release in PG 16. |
| **8** | Needs full review | Marked `v_required_stages := 1` placeholder & integrity check `DEFERRED` | §12.2, §18 | No | Yes | **DEFERRED** | Approve stage config & pre-`BENIGN` SHA-256 check. |
| **9** | Corrected in doc | Retained `FOR ALL USING/WITH CHECK` + `NULLIF` on 8 tables | §14.1, §14.2 | Yes (Docs) | Yes | **CORRECTED** (Docs) / **NOT EXECUTED** | Execute RLS policy tests in PG 16. |
| **10** | Corrected in doc | Retained `FORCE RLS` superuser/`BYPASSRLS` limits | §14.2 | Yes (Docs) | Yes | **CORRECTED** (Docs) / **NOT EXECUTED** | Verify role behavior in PG 16. |
| **11** | Corrected in doc | Confirmed zero `SET SESSION RLS = OFF` occurrences | §14.2 | Yes (Docs) | No | **CORRECTED** (Docs) | None. |
| **12** | Corrected in doc | Retained permissive-policy `OR` explanation | §14.2 | Yes (Docs) | No | **CORRECTED** (Docs) | Audit all future policies for permissive overrides. |
| **13** | Needs validation | Fixed line 1496 `SET` contradiction; enforced `SET LOCAL` / `set_config(..., true)` | §14.1 | Yes (Docs) | Yes | **CORRECTED** (Docs) / **NOT EXECUTED** | Test connection-pool reuse in PG 16. |
| **14** | Needs validation | Retained `FOR ALL` policies; noted `UPDATE`/`DELETE` test gap | §14.2, §16 | No | Yes | **UNRESOLVED / NOT EXECUTED** | Write & run `SELECT`/`INSERT`/`UPDATE`/`DELETE` tests for all 8 tables. |
| **15** | Needs validation | Aligned `wryaith_app_user` vs `wryaith_maint` role model | §14.2 | No | Yes | **UNRESOLVED / NOT EXECUTED** | Verify role attributes, ownership & grants in PG 16. |
| **16** | Doc corrected | Separated fresh schema DDL from existing-DB Alembic migrations | §13.3 | Yes (Docs) | Yes | **CORRECTED** (Docs) / **NOT EXECUTED** | Test both fresh & migration paths. |
| **17** | Needs inspection | Adopted §B.9 nullable-first backfill sequence | §13.3 | Partial | Yes | **PROPOSED / PARTIAL** | Implement & test Alembic backfill migration. |
| **18** | Needs inspection | Specified pre-migration orphan/mismatch queries (`WHERE j.job_id IS NULL`) | §13.3 | No | Yes | **UNRESOLVED / PROPOSED** | Write & test pre-migration validation queries. |
| **19** | Needs inspection | Noted §A.2–A.7 are non-idempotent; recommended Alembic/guards | §13.3 | No | Yes | **UNRESOLVED / PROPOSED** | Implement idempotent Alembic migrations & test reruns. |
| **20** | Needs inspection | Fixed `ON DELETE SET NULL (staging_id)` & removed invalid single-col FKs | §13.1, §13.2 | Partial | Yes | **PROPOSED** (DDL fixes) / **NOT EXECUTED** | Test composite FKs & `ON DELETE` in PG 16. |
| **21** | Doc corrected | Retained single outer txn + `SAVEPOINT` pattern | §16 | Yes (Docs) | Yes | **CORRECTED** (Docs) / **NOT EXECUTED** | Execute §A.8 test script in PG 16. |
| **22** | Needs validation | Noted §A.8 fixture fixes (`tenants.name`, `detection_data`, `discovered_at`) | §16 | Partial | Yes | **PROPOSED / PARTIAL** | Update & run fixture SQL in PG 16. |
| **23** | Needs validation | Retained `rolsuper`/`rolbypassrls` checks; noted all-8-table & owner check gap | §16 | No | Yes | **UNRESOLVED / NOT EXECUTED** | Execute tests as `wryaith_app_user` in PG 16. |
| **24** | Pending | Marked `worker_leases` & `scan_results_cache` RLS tests `PENDING` | §16 | No | Yes | **PENDING / NOT EXECUTED** | Author & run RLS tests for remaining 6 tables. |
| **25** | Not executed | Marked all PG 16 RLS validation `NOT EXECUTED` | §16, §18 | No | Yes | **NOT EXECUTED** | Execute full RLS & PL/pgSQL suite on PostgreSQL 16. |

