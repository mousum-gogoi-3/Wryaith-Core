# Wryaith — Second-Stage Independent Technical Audit

**Date:** 29 November 2026  
**Auditor:** Independent Second-Stage Technical & Security Review  
**Subject Documents:**
- [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (Pre-edit SHA-256: `8398726A0526A09A6D467DACEA5BF2B3447827C98FC076698754BF0664311C99`)
- [architecture_audit_report.md](file:///D:/Wryaith%20New/Final%20Output/architecture_audit_report.md) (Stage 1 Audit Report — preserved unchanged)
- [architecture_decision_traceability.md](file:///D:/Wryaith%20New/Final%20Output/architecture_decision_traceability.md) (Stage 1 Traceability — preserved unchanged)

**Reference Sources (Read-Only):**
- [All knowledge and decision records.md](file:///D:/Wryaith%20New/Knowledge/All%20knowledge%20and%20decision%20records.md)
- [Wryaith_Problem_Register_FINAL.md](file:///D:/Wryaith%20New/Problem%20Register/Wryaith_Problem_Register_FINAL.md)
- [prd.md](file:///D:/Wryaith%20New/PRD/prd.md)
- [Previous architecture files.md](file:///D:/Wryaith%20New/Previous%20Architecture/Previous%20architecture%20files.md)

> [!IMPORTANT]
> **Verification & Evidence Rule:** No runtime code was implemented, no migrations were executed, and no PostgreSQL 16 or ClamAV instance was started. All SQL/PL/pgSQL findings are **STATIC INSPECTION** (`NOT EXECUTED`).

---

## 1. Executive Summary

An independent second-stage audit of Stage 1's deliverables and the 4 original source documents confirms:
- **All 13 `NEW-01` through `NEW-13` findings** in `architecture_audit_report.md` are **genuine** (0 false positives): 7 are concrete SQL/PL/pgSQL/DDL/config defects (`NEW-01`–`NEW-07`), 1 is an operational policy mismatch (`NEW-10`), 1 is an unresolved privilege conflict (`NEW-11`), and 4 are genuine documentation/security gaps (`NEW-08`, `NEW-09`, `NEW-12`, `NEW-13`).
- **Additional Stage 1 Documentation Defects Found:**
  1. Stage 1 completion report's issue count ("10 corrected", listing 9 IDs + 4 partial) was mathematically inconsistent (reconciled in [problem_register_reconciliation.md](file:///D:/Wryaith%20New/Final%20Output/Second%20Stage%20Audit/problem_register_reconciliation.md)).
  2. `architecture_decision_traceability.md` contains stale section numbers (`§19.2`, `§20`, `§21`, `§22`, `§24`) that do not exist in `architecture.md` (which has `§1`–`§18`). (Per Stage 2 rules, `architecture_decision_traceability.md` is preserved unchanged as a historical Stage 1 record; this discrepancy is documented here.)
  3. `architecture.md` §12.3 grouped `PROPOSED` Structure A fields (`outcome`) under an `APPROVED Issue #6A Rules` heading, §12.1–12.2 omitted explicit note that `SUSPICIOUS` has no SQL path yet and that `execution_id`/`stage_order` persistence in `findings` is unresolved, and §13.1 did not note `batches` RLS evaluation. These are corrected in `architecture.md` and logged in [architecture_correction_log.md](file:///D:/Wryaith%20New/Final%20Output/Second%20Stage%20Audit/architecture_correction_log.md).

**Overall Readiness:** **NOT READY FOR FINAL APPROVAL** (see [final_approval_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Second%20Stage%20Audit/final_approval_readiness.md)).

---

## 2. Independent Verification of All 13 `NEW` Findings

*(Note: Section 4 of the Stage 2 prompt summarized 7 topics with slightly shifted labels—e.g., `NEW-04` for `staging_files.status`, `NEW-05` for composite FKs, `NEW-06` for ClamAV, `NEW-07` for LocalService. Below, all 13 actual IDs from `architecture_audit_report.md` §4 are verified, and composite FKs are also explicitly verified under Issue #20 / §3 below.)*

| ID | Topic | Source Evidence | Independent Verdict | Severity | Technical Analysis & Impact |
|---|---|---|---|---|---|
| **NEW-01** | `claim_worker_leases()` inserts nonexistent `error_message` | `Previous architecture files.md` lines 873–897 (`worker_leases` DDL) vs. lines 1048, 1055, 1059 (`claim_worker_leases()`) | **GENUINE DEFECT** (0 false positive) | **Critical** (Runtime) | `worker_leases` has 12 columns and **no** `error_message` column (and no alias). `INSERT INTO worker_leases (..., error_message)` will fail on every invocation in PostgreSQL 16. Fix: remove `error_message` from `claim_worker_leases()`. |
| **NEW-02** | `recover_expired_leases()` uses `RETURN` in `SETOF` function | `Previous architecture files.md` line 2461 (`RETURNS SETOF text`) vs. line 2568 (`RETURN 'Recovered job ...'`) | **GENUINE DEFECT** (0 false positive) | **Critical** (Compile) | In PostgreSQL 16 PL/pgSQL, `RETURNS SETOF text` requires `RETURN NEXT <expr>;` inside the loop. `RETURN <expr>;` is invalid PL/pgSQL syntax and fails `CREATE FUNCTION`. |
| **NEW-03** | `commit_job_results()` hardcodes `'COMPLETED'` and `60000` ms | `Previous architecture files.md` lines 1364–1366 | **GENUINE DEFECT** | **High** | Hardcoding `'COMPLETED'` when `p_results_data->>'outcome'` is `'ERROR'`/`'TIMEOUT'` violates the 3D outcome model: failed stages increment `v_completed_stages` instead of `v_failed_stages`, risking a false `BENIGN` verdict. Hardcoding `60000` ms corrupts audit timing. Preserves Issue #6A & malicious-evidence rules when fixed to map `outcome` (`PROPOSED`) and extract `provenance.scan_duration_ms`. |
| **NEW-04** | `v_current_time` declared `timestamp` instead of `timestamptz` | `Previous architecture files.md` lines 996, 1114, 2471 | **GENUINE DEFECT** | **Medium** | `clock_timestamp()` returns `timestamptz`; assigning to `timestamp` strips offset via session `TimeZone`, risking DST/offset drift when stored into `timestamptz` columns. |
| **NEW-05** | `staging_files.status` CHECK omits `'RESTORED'` | `Previous architecture files.md` line 913 vs. lines 2676, 4129, 4184, 4200–4201 | **GENUINE DEFECT** | **High** | Quarantine restoration (`PROPOSED`) sets `status = 'RESTORED'`, which violates the `CHECK` constraint. Adding `'RESTORED'` creates no transition conflicts. |
| **NEW-06** | `commit_job_results()` lacks `p_scanner_engine` allowlist | `Previous architecture files.md` lines 1099–1489 vs. §8.6.10–8.6.11 (lines 2344, 2368) | **GENUINE GAP** | **Medium** | Contract rejects `qwen3` and restricts `engine.name` to approved engines, but SQL function does not enforce it. |
| **NEW-07** | `scan_jobs` indexes target deprecated `status` | `Previous architecture files.md` lines 942–944 vs. lines 665, 1013 | **GENUINE DEFECT** | **Medium** | New queries filter on `lifecycle_state`, but indexes only cover deprecated `status`. |
| **NEW-08** | Missing PRD §15.1 schema entities | `prd.md` lines 908–923 vs. `Previous architecture files.md` §10.1 | **GENUINE GAP** | **Medium** | `users`, `roles`, `api_keys`, `devices`, `investigations`, `reports`, `audit_events`, `model_versions`, `rule_versions` are not yet in DDL (`PROPOSED` for V1). |
| **NEW-09** | Archive & decompression bomb limits unspecified | `prd.md` §10.4 (lines 696–697) vs. `Previous architecture files.md` §15.1 | **GENUINE GAP** | **High** | No concrete recursion depth, ratio, or zip-slip controls were specified (`PROPOSED` in `architecture.md` §10.4). |
| **NEW-10** | ClamAV `StreamMaxLength = 50M` vs. 100 MB V1 policy | `All knowledge and decision records.md` §5–6; `Wryaith_Problem_Register_FINAL.md` P-026; `Previous architecture files.md` §7.1 | **GENUINE MISMATCH** | **High** | `100 MB` in §7.3 is `100 * 1024 * 1024` (100 MiB). `clamd` enforces `StreamMaxLength` on the *total* `zINSTREAM` byte count (256 KB chunking does not bypass it). `50M` rejects valid 51–100 MB files. Keep 100 MB V1 policy (`APPROVED`); set `StreamMaxLength >= 100M` (`PROPOSED`, `NOT EXECUTED`). |
| **NEW-11** | `LocalService` vs. USN Journal privilege conflict | `All knowledge and decision records.md` §4, §7 (P-024) vs. `Previous architecture files.md` §16 | **GENUINE CONFLICT** | **Medium** | USN Journal requires admin/`SeManageVolumePrivilege`, which `LocalService` lacks. Needs explicit decision: scope V1 to `ReadDirectoryChangesW` under `LocalService` or justify elevated privilege (`NEEDS CLARIFICATION`). |
| **NEW-12** | Prompt injection & AI loop-cap controls | `prd.md` §9.1, §17.4 vs. `Previous architecture files.md` §19.2 | **GENUINE GAP** | **Medium** | Needed explicit iteration caps, timeouts, and schema validation (`PROPOSED` in `architecture.md` §8.2). |
| **NEW-13** | URL & Domain Security Module omitted | `prd.md` §11 vs. `Previous architecture files.md` | **GENUINE GAP** | **Medium** | PRD §11 SSRF/DNS-rebinding defenses omitted from Previous Architecture (`PROPOSED` in `architecture.md` §10.5). |

**Composite FK `ON DELETE SET NULL` Verification (Issue #20 / Prompt's `NEW-05`):**
- `Previous architecture files.md` lines 769–771 (`fk_stage_results_staging`) and 805–807 (`fk_findings_staging`) define `FOREIGN KEY (tenant_id, staging_id) REFERENCES staging_files(tenant_id, staging_id) ON DELETE SET NULL`.
- Because `tenant_id` is `NOT NULL` in both `scanner_stage_results` and `findings`, bare `ON DELETE SET NULL` fails in PostgreSQL when a `staging_files` row is deleted. PostgreSQL 15/16 requires `ON DELETE SET NULL (staging_id)` (column-list syntax, already used for `batch_id` at line 725 and `job_id` at line 829). Also, line 755 `staging_id UUID REFERENCES staging_files(staging_id)` is invalid DDL because `staging_files` PK is `(tenant_id, staging_id)` with no `UNIQUE(staging_id)`. **Confirmed genuine defect.**

---

## 3. PostgreSQL 16 Static Technical Review (`NOT EXECUTED`)

- **Static Inspection:** Completed across all 10 core tables, 3 PL/pgSQL functions, 8 RLS policies, and migration/test scripts.
- **Syntax / Execution / Security Testing:** **NOT EXECUTED** (no PostgreSQL 16 instance available).
- **Approved Issue #6A & Tenant Security Preserved:**
  - `app.current_tenant` (never `app.tenant_id`), `SET LOCAL` / `set_config(..., true)`, `FORCE ROW LEVEL SECURITY` on all 8 tenant tables, `wryaith_app_user` (non-superuser, non-owner, no `BYPASSRLS`), `SET ROLE wryaith_maint`, `SECURITY INVOKER` default (unchanged), no `search_path` without investigation, `IN_PROGRESS` check, `provenance.emitted_at` explicit TZ (no `NOW()`), Structure B validation, `p_findings` array validation, exact-1-row lease release.
- **Additional Observations:**
  - `batches` has `tenant_id` and `UNIQUE(tenant_id, batch_id)` but is not in the 8 RLS tables; `architecture.md` §13.1 should note `PROPOSED` RLS evaluation for `batches` and future PRD tables.
  - `findings` lacks `execution_id` and `stage_order` columns (documented as unresolved in `Previous architecture files.md` §8.6.6–8.6.7); `architecture.md` §12.3 should explicitly preserve this unresolved note.

---

## 4. Independent Security Review

| Area | Threat / Failure Scenario | Impact | Existing Mitigation | Missing Mitigation / Gap | Recommended Correction | Changes Approved Decision? |
|---|---|---|---|---|---|---|
| **Tenant Isolation & RLS** | Connection pool reuses connection with stale `app.current_tenant`, or permissive policy `USING (true)` added | Cross-tenant data leak | `SET LOCAL` + `NULLIF` + `FORCE RLS` on 8 tables + composite FKs | `batches` lacks RLS; RLS tests (`A.8`) **NOT EXECUTED**; `worker_leases`/`scan_results_cache` untested | Test all 8 tables in PG 16 as `wryaith_app_user`; evaluate RLS for `batches` (`PROPOSED`) | No |
| **Worker Leases & Stale Workers** | Crashed worker's lease expires; stale worker attempts late `commit_job_results()` | Duplicate/corrupt verdict | `lease_version` sequence fencing, `worker_id`, `ACTIVE` check, `ROW_COUNT = 1` | `claim_worker_leases()` & `recover_expired_leases()` have compile/runtime bugs (`NEW-01`, `NEW-02`); `attempt_id` isolation **DEFERRED** | Fix `NEW-01`, `NEW-02`; keep `attempt_id` **DEFERRED** | No |
| **Malicious Evidence & Transaction Rollback** | Stage 2 fails after Stage 1 found malware, OR DB constraint error rolls back findings | Lost malware evidence or false `BENIGN` | `v_has_high_or_critical` checked first; `FAILED`+`PARTIAL`+`MALICIOUS` supported | `commit_job_results()` hardcoded `'COMPLETED'` (`NEW-03`); DB exceptions roll back uncommitted findings | Fix `NEW-03` (`PROPOSED`); document caller rollback behavior | No |
| **Staging & Quarantine** | Quarantine restore fails `CHECK` constraint or deletes `tenant_id` on `staging_files` delete | Failed restore / integrity error | UUID `storage_path`, O(1) SHA-256, JWT `act`/`tenant_id`/`jti` (`PROPOSED`) | Missing `'RESTORED'` (`NEW-05`), `ON DELETE SET NULL (staging_id)` (`Issue #20`), archive bomb limits (`NEW-09`) | Apply DDL fixes (`PROPOSED`) & archive limits (`PROPOSED`) | No |
| **ClamAV & Windows Agent** | 51–100 MB file rejected by `50M` limit; `LocalService` fails USN Journal open | Scan failures / broken monitoring | `zINSTREAM`, monotonic `>=` deadline, `\\.\pipe\wryaith_agent` ACL/SID/Authenticode, CNG key | `StreamMaxLength` `50M` mismatch (`NEW-10`); `LocalService` vs USN (`NEW-11`); `NtCreateFile` unverified | Align `StreamMaxLength >= 100M` (`PROPOSED`); clarify USN vs `ReadDirectoryChangesW` | No |
| **SDK/API Auth** | Plaintext API key leak or missing key schema | Unauthorized tenant access | Versioned API, in-process rate limiter | `api_keys` table not yet in DDL (`NEW-08`) | Add `api_keys` (hashed keys, RLS) to `PROPOSED` V1 DDL | No |

