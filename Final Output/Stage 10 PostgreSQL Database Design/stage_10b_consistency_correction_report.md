# Wryaith — Stage 10B: PostgreSQL Contract Consistency Correction Report

**Date:** 2026-11-29  
**Stage:** Stage 10B — PostgreSQL Contract Consistency Correction (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)

---

## 1. Backups & File Integrity Verification

Backups of all three Stage 10 files were created prior to editing in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10b\`.

| File | Pre-Edit Size (B) | Pre-Edit Timestamp | Pre-Edit SHA-256 (Backup) | Post-Edit Size (B) | Post-Edit Timestamp | Post-Edit SHA-256 |
| :--- | ---: | :--- | :--- | ---: | :--- | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 18,283 | 2026-11-29 20:19:42 | `84B98F03E5294F22124D329FBDFA2F5592CD96C81A0CD54BAFB88B3527179984` | 23,577 | 2026-11-29 20:25:37 | `6CEB16C7D9D8D7ACA0E0405B67AEAAAFEB3CC7F4FB2F56911F8D0E20FCD0E544` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 11,470 | 2026-11-29 20:19:42 | `4B5E6A0EDA0E805C43A04277752F54755C28C5CB30A094FDEF8939F25A8EF72B` | 11,747 | 2026-11-29 20:26:05 | `D10A8D2A58C94665D817C141724AB5F4050963EFA58E5E36F0487AC047F3D51D` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 6,477 | 2026-11-29 20:19:42 | `BB3A0046B70DE418F22A15B69E67D6403F6C2FCBF06019FA33861CD4C27B3DDC` | 7,089 | 2026-11-29 20:26:13 | `669A9B5B7385B0BDB0C32616EB246759A46913C923B1BA7EB9F112E179851B90` |

---

## 2. Summary of Corrections Applied

1. **Correction A — Exact RLS Table Inventory (17 → 16):** Reconciled the RLS table count across all three Stage 10 files. Verified that `roles` is a global non-tenant catalog (no `tenant_id`, no RLS), `stage_policy` and `model_versions` are global catalogs (no `tenant_id`, no RLS), `tenants` is the non-RLS root table, and `batches` was not in the 9-table `APPROVED` RLS baseline (`architecture.md` §13.1 line 364). Corrected the expanded RLS count from `17` to **`16`** (**9** `APPROVED` + **7** `PROPOSED`).
2. **Correction B — `findings.stage_result_id` (`S10-02`):** Verified against `Previous architecture files.md` (§10.1 lines 751–808) that `scanner_stage_results` PK is `stage_result_id` (not `id`) and lacks a composite unique constraint `(tenant_id, stage_result_id)`. Aligned all three documents on **`findings.stage_result_id UUID NOT NULL`**, **`uq_stage_results_tenant_stage_result UNIQUE (tenant_id, stage_result_id)`**, and **`fk_findings_tenant_stage_result FOREIGN KEY (tenant_id, stage_result_id) REFERENCES scanner_stage_results(tenant_id, stage_result_id) ON DELETE RESTRICT`**, populated atomically inside `record_stage_result()`. Kept `S10-02` **`PROPOSED`**.
3. **Correction C — Scanner Outcome vs. Persisted Stage Status (`S10-05`):** Reconciled wording across all three documents to explicitly separate scanner-reported JSONB `result_data->>'outcome'` (`'SUCCESS'`, `'ERROR'`, `'TIMEOUT'`) from persisted `scanner_stage_results.status` (`'COMPLETED'`, `'FAILED'`, `'TIMED_OUT'`), resolving the `architecture.md` §10.1 vs. §14.3 `'TIMEOUT'` mapping conflict. Kept `S10-05` **`PROPOSED`**.
4. **Correction D — Tenant Context Convention (`app.current_tenant`):** Verified `architecture.md` §14.1 (`Exact GUC Name: app.current_tenant (never app.tenant_id)`). Removed `S10-06` as a new unapproved decision from the decision sheet and readiness report, recorded `app.current_tenant` as **`APPROVED`**, and documented the Stage 10 prompt's `app.tenant_id` reference as a corrected prompt inconsistency.

---

## 3. Exact Final RLS Table Inventory & Count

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

**Reconciled RLS Count:** **9** (`APPROVED` baseline) + **7** (`PROPOSED` additions) = **16** RLS-protected tenant-scoped tables.

---

## 4. Final `stage_result_id` Recommendation (`S10-02` — `PROPOSED`)

- **Column on `findings`:** `stage_result_id UUID NOT NULL`
- **Unique Constraint on `scanner_stage_results`:** `CONSTRAINT uq_stage_results_tenant_stage_result UNIQUE (tenant_id, stage_result_id)`
- **Composite Foreign Key on `findings`:** `CONSTRAINT fk_findings_tenant_stage_result FOREIGN KEY (tenant_id, stage_result_id) REFERENCES scanner_stage_results(tenant_id, stage_result_id) ON DELETE RESTRICT`
- **Population:** Atomically populated by `record_stage_result()` using the returned `v_stage_result_id`.

---

## 5. Final Scanner Outcome / Database Status Mapping (`S10-05` — `PROPOSED`)

| Layer / Field | Success | Engine Error | Timeout |
| :--- | :--- | :--- | :--- |
| **Scanner-Reported Outcome** (`result_data->>'outcome'`, Structure A) | `'SUCCESS'` | `'ERROR'` | `'TIMEOUT'` |
| **Persisted Stage Status** (`scanner_stage_results.status`) | `'COMPLETED'` | `'FAILED'` | `'TIMED_OUT'` |
| **`finalize_job_attempt()` Interpretation** | Stage succeeded | Stage failure (never `BENIGN`; blocks `COMPLETE` if `REQUIRED`) | Stage failure (never `BENIGN`; blocks `COMPLETE` if `REQUIRED`) |

---

## 6. Approved `app.current_tenant` Convention Confirmation

Confirmed **`APPROVED`** in `architecture.md` v2.1 §14.1 (`DEC-2A`), `All knowledge and decision records.md` §7/§14, and `Problem Register` P-008:
- Transaction-scoped `SET LOCAL app.current_tenant`
- Policy expression: `NULLIF(current_setting('app.current_tenant', true), '')::uuid`
- Never `app.tenant_id` (prompt discrepancy corrected without requesting new user approval).

---

## 7. Remaining Open / Deferred / Unexecuted Items

- **Awaiting User Approval (`PROPOSED`):** `S10-01`, `S10-02`, `S10-03`, `S10-04`, `S10-05`.
- **Explicitly `DEFERRED`:** `DEC-XGB-THRESH` (XGBoost numeric thresholds) and `DEC-P013` (`SECURITY DEFINER` `search_path` hardening).
- **Module-Scoped `PROPOSED` (Non-Blocking for Core DB):** `AUD-06` (`SUSPICIOUS` Detection Policy Layer path) and `AUD-07` (archive-bomb, SSRF, quarantine restoration bounds).
- **Runtime Validation (`NOT EXECUTED`):** `PG-01`–`PG-11`, ClamAV 1.5, Windows 11 `LocalService`, and XGBoost evaluation/benchmarks.

---

## 8. Execution Attestation

No SQL statements, Alembic migrations, application code edits, package installations, service startups, or runtime tests were created or executed during Stage 10B.

