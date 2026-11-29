# Wryaith — Stage 10O: `S10-04` Approval Record & `S10-05` Technical Review Report

**Date:** 2026-11-29  
**Stage:** Stage 10O — Record `S10-04` Approval & Review `S10-05` (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)

---

## 1. Files Read, Modified & Backup Location

- **Files Read:** `stage_10_database_contract_report.md`, `stage_10_user_decision_sheet.md`, `stage_10_implementation_readiness.md`, `stage_10n_s10_04_integrity_correction_report.md`, `architecture.md` (v2.1), `PRD\prd.md`, `Knowledge\All knowledge and decision records.md`.
- **Backup Location:** `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10o\`

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 39,857 | `7479C00AC6AED99FD896B4CBEA7B413BCA51E1140A6797A8D5D9F13B0FF283D1` | 39,937 | `104F8A440EB4E83D50329E7059D95711FE7EE09F589E2E7DF6DA1CFCDAE8E790` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 18,341 | `3727032601F75342E5F9D7C0192481C9080A9A1F644BE4B02B191A0733AF8FE0` | 15,553 | `D20A278EE7B5AA3D93C62E89D88465461572358BF36682B58D9C7ECA4CF2153A` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 10,563 | `4B25957259BBA8BA753CAB14EA594C6EF7B69652FDD48F5ED00A2C23B4CB9363` | 10,508 | `ED676A1928B0E059F7DCF204666EBB42BE3BC76B665756F65D57A9623D0D095D` |

---

## 2. `S10-04` Approval Recorded (Design Decision Only)

- **Decision:** `S10-04` (`AUD-04`) — **Option A (`APPROVED`, 2026-11-29)**
- **Five Approved Choices Recorded:**
  1. **API-Key Pre-Authentication:** **Option 1A** — tenant-aware token/header (`tenant_id` is an untrusted routing hint; `set_config('app.current_tenant', $1, true)`, `UNIQUE (tenant_id, key_prefix)`, CSPRNG `>= 256`-bit secret, constant-time verify against `key_hash`, uniform `401` + txn rollback on failure; Option 1B & `SECURITY DEFINER` rejected).
  2. **Users & Roles:** One role per user through `users.role_id UUID NOT NULL REFERENCES roles(role_id) ON DELETE RESTRICT` (with `Issue #16` explicit-mapping backfill on historical DBs and DB-enforced append-only `audit_events`).
  3. **Investigations:** Three-column composite FK `(tenant_id, job_id, attempt_id)` → `scan_attempts(tenant_id, job_id, attempt_id) ON DELETE RESTRICT`.
  4. **Reports Composite FK:** Three-column composite FK `(tenant_id, job_id, investigation_id)` → `investigations(tenant_id, job_id, investigation_id) ON DELETE RESTRICT` (`MATCH SIMPLE`), alongside `fk_reports_tenant_job`.
  5. **`reports.investigation_id` Nullability:** **Option 4A** — nullable (`UUID NULL`), supporting both standalone job reports and investigation-linked reports.
- **Governance Status (`S10-01`–`S10-04`):** All four (`S10-01`, `S10-02`, `S10-03`, `S10-04`) are **`APPROVED`** as design decisions only. SQL **`NOT IMPLEMENTED`**, Alembic migrations **`NOT CREATED`**, `PG-01`–`PG-11` & runtime tests **`NOT EXECUTED`**.

---

## 3. `S10-05` Technical Review (`AUD-05` — `PROPOSED`)

| Scanner Outcome (`result_data->>'outcome'`) | Persisted `scanner_stage_results.status` | Verification Result |
|---|---|---|
| `SUCCESS` | `COMPLETED` | Stage execution succeeded; **does not** imply `BENIGN` if findings exist. |
| `ERROR` | `FAILED` | Unsuccessful stage execution; blocks `COMPLETE`/`BENIGN` when `REQUIRED`. |
| `TIMEOUT` | `TIMED_OUT` | Distinct unsuccessful stage execution (never collapsed into `FAILED`); blocks `COMPLETE`/`BENIGN` when `REQUIRED`. |

- **Verified Invariants:**
  - Retries create new `attempt_id`s without overwriting historical `scanner_stage_results` rows.
  - A `FAILED` or `TIMED_OUT` stage never erases confirmed `MALICIOUS` findings from another stage or prior attempt (`finalize_job_attempt()` checks `v_has_high_or_critical` across all attempts).
  - `scan_jobs.lifecycle_state`, `completeness`, and `verdict` remain independent dimensions.
  - No unsupported statuses or implicit mappings are introduced (`scanner_stage_results.status` CHECK remains `('PENDING','RUNNING','COMPLETED','FAILED','TIMED_OUT','SKIPPED','UNAVAILABLE','CANCELLED')`).
  - Fully consistent with `record_stage_result()` and `finalize_job_attempt()` contracts, and resolves the `architecture.md` §10.1 (line 228) vs. §14.3 (line 412) `'TIMEOUT'` mapping discrepancy.

---

## 4. `S10-05` Recommendation & Remaining Decisions

- **Recommendation (`PROPOSED`):** **Adopt Option A** (`SUCCESS` → `COMPLETED`, `ERROR` → `FAILED`, `TIMEOUT` → `TIMED_OUT`) without unnecessary changes.
- **Remaining Decisions:** `S10-05` remains **`PROPOSED`** awaiting explicit user approval; `DEC-XGB-THRESH`, `DEC-P013`, and retention-policy schema remain **`DEFERRED`**.

---

## 5. Implementation and Testing Attestation

No `architecture.md` edits, `prd.md` edits, SQL scripts, Alembic migrations, application code, or runtime tests (`PG-01`–`PG-11`) were created or executed.

