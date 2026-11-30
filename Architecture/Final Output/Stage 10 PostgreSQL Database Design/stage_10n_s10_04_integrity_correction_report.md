# Wryaith — Stage 10N: Final `S10-04` Integrity and Security Corrections Report

**Date:** 2026-11-29  
**Stage:** Stage 10N — Final `S10-04` Integrity and Security Corrections (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)

---

## 1. Actual Existing Constraints Inspected

- **`scan_attempts` (`stage_10_database_contract_report.md` §2.2):** `attempt_id PK`, `uq_scan_attempts_job_num UNIQUE (job_id, attempt_number)`, `uq_scan_attempts_tenant_attempt UNIQUE (tenant_id, attempt_id)`, `fk_scan_attempts_tenant_job FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id) ON DELETE CASCADE`. *(Lacked `UNIQUE (tenant_id, job_id, attempt_id)`.)*
- **`investigations` (`stage_10_database_contract_report.md` §6.2 prior to 10N):** `UNIQUE (tenant_id, investigation_id)`, independent FKs `(tenant_id, job_id) -> scan_jobs` and `(tenant_id, attempt_id) -> scan_attempts`.
- **`reports` (`stage_10_database_contract_report.md` §6.2 prior to 10N):** Independent FKs `(tenant_id, job_id) -> scan_jobs` and `(tenant_id, investigation_id) -> investigations`.

---

## 2. Defects & Migration Gaps Identified (`1`–`4`)

1. **`api_keys` Pre-Auth & Option 1B Tampering Risk:** Option 1B (`api_key_locators` with `wryaith_app_user` `INSERT`/`UPDATE`) would allow a compromised or buggy tenant request to overwrite another tenant's `key_prefix -> tenant_id` mapping. Option 1A also needed explicit `(tenant_id, key_prefix)` uniqueness, CSPRNG entropy, constant-time verification, failure rollback/context cleanup, and explicit trust-boundary documentation.
2. **`users.role_id` Historical Migration & `audit_events` Enforcement:** `users.role_id NOT NULL` lacked an `Issue #16` backfill sequence; `audit_events` append-only behavior relied on privilege summary without explicit `REVOKE` + RLS-policy + trigger enforcement.
3. **`investigations` Cross-Job Attempt Mismatch:** Independent FKs `(tenant_id, job_id)` and `(tenant_id, attempt_id)` allowed `investigations` to reference `job_id = J1` and `attempt_id = A2` (belonging to `J2` of the same tenant).
4. **`reports` Cross-Job Investigation Mismatch:** Independent FKs `(tenant_id, job_id)` and `(tenant_id, investigation_id)` allowed `reports` to reference `job_id = J1` and `investigation_id = I2` (belonging to `J2` of the same tenant).

---

## 3. Proposed Corrections & Technical Justification (`PROPOSED`)

1. **Correction 1 (`api_keys` — Option 1A Preferred):** `tenant_id` in token/header is strictly an untrusted routing hint, never proof of authorization. Server validates UUID syntax, executes parameterized `SELECT set_config('app.current_tenant', $1, true)`, queries `UNIQUE (tenant_id, key_prefix)` under `FORCE RLS`, verifies `revoked_at IS NULL`, `expires_at IS NULL OR expires_at > clock_timestamp()`, and constant-time compares the CSPRNG `>= 256`-bit secret against `key_hash`. Any failure rolls back the transaction (clearing transaction-local `app.current_tenant`) and returns uniform `401`. Option 1B is rejected for `wryaith_app_user` writes; `SECURITY DEFINER` (Option 1C) remains rejected.
2. **Correction 2 (`users` ↔ `roles` & `audit_events`):** Retains single V1 role per user (`users.role_id NOT NULL REFERENCES roles(role_id) ON DELETE RESTRICT`); specifies `Issue #16` migration sequence (seed `roles` first, add `role_id` nullable, require explicit operational mapping without silently assigning elevated/arbitrary roles, verify zero `NULL`s before `SET NOT NULL` + FK). Enforces append-only `audit_events` via `REVOKE UPDATE, DELETE, TRUNCATE`, `SELECT`/`INSERT`-only RLS policies, and a `BEFORE UPDATE OR DELETE` trigger (`SQLSTATE '42501'`).
3. **Correction 3 (`investigations`):** Adds `uq_scan_attempts_tenant_job_attempt UNIQUE (tenant_id, job_id, attempt_id)` on `scan_attempts` (keeping `uq_scan_attempts_tenant_attempt` for `S10-01`) and replaces `investigations`' two separate FKs with a single 3-column FK `(tenant_id, job_id, attempt_id) -> scan_attempts(tenant_id, job_id, attempt_id) ON DELETE RESTRICT`.
4. **Correction 4 (`reports`):** Replaces `investigations` `UNIQUE (tenant_id, investigation_id)` with `UNIQUE (tenant_id, job_id, investigation_id)` and enforces `fk_reports_tenant_job` + `fk_reports_tenant_job_inv (tenant_id, job_id, investigation_id) -> investigations(tenant_id, job_id, investigation_id) ON DELETE RESTRICT` (`MATCH SIMPLE`), preserving recommended **Option 4A** (`investigation_id UUID NULL`, `PROPOSED`, not `APPROVED`) with `tenant_id NOT NULL` and `job_id NOT NULL`.

---

## 4. Exact Composite-Key & Foreign-Key Column Relationships (`PROPOSED`)

- `scan_attempts`: `CONSTRAINT uq_scan_attempts_tenant_job_attempt UNIQUE (tenant_id, job_id, attempt_id)`
- `investigations`: `CONSTRAINT fk_investigations_tenant_job_attempt FOREIGN KEY (tenant_id, job_id, attempt_id) REFERENCES scan_attempts(tenant_id, job_id, attempt_id) ON DELETE RESTRICT`, plus `CONSTRAINT uq_investigations_tenant_job_inv UNIQUE (tenant_id, job_id, investigation_id)`
- `reports`: `CONSTRAINT fk_reports_tenant_job FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id) ON DELETE RESTRICT` and `CONSTRAINT fk_reports_tenant_job_inv FOREIGN KEY (tenant_id, job_id, investigation_id) REFERENCES investigations(tenant_id, job_id, investigation_id) ON DELETE RESTRICT` (`MATCH SIMPLE`)

---

## 5. RLS & Privilege Implications

- All 7 proposed supporting tenant tables (`batches`, `users`, `api_keys`, `devices`, `investigations`, `reports`, `audit_events`) enforce `FORCE ROW LEVEL SECURITY` (`app.current_tenant`) under `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`, non-owner).
- `audit_events` grants `SELECT, INSERT` only and revokes `UPDATE, DELETE, TRUNCATE`; `roles` remains global `SELECT`-only.
- **Trust Boundary (`api_keys`):** Application-controlled `set_config('app.current_tenant', $1, true)` protects against accidental cross-tenant queries, but does not protect against a compromised application process/role capable of setting arbitrary `app.current_tenant`.

---

## 6. Fresh-Install vs. Historical-Migration Handling (`Issue #16`)

- **Fresh Install:** Create all tables, composite unique keys, `NOT NULL` columns, composite FKs, `FORCE RLS`, and triggers directly.
- **Historical DBs:** Add `users.role_id` and `investigations.attempt_id` nullable first; seed `roles`; never silently assign elevated/arbitrary roles or fabricate `scan_attempts`/`investigations`; require explicit operational role/attempt mapping and zero-`NULL` verification before `SET NOT NULL` and FK enforcement.

---

## 7. Remaining User Decisions & Governance Confirmation

- **Remaining User Decision Under `S10-04`:** Confirm `reports.investigation_id` nullability (`UNDECIDED` business requirement: **Option 4A** nullable recommended vs. **Option 4B** `NOT NULL`).
- **Explicit Status Confirmation:** `S10-01`, `S10-02`, and `S10-03` remain **`APPROVED`** (design); **`S10-04` and `S10-05` remain `PROPOSED`** (not approved); `DEC-XGB-THRESH`, `DEC-P013`, and retention-policy schema remain **`DEFERRED`**.

---

## 8. Files Modified, Backups & SHA-256 Hashes

Backups saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10n\`.

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 38,480 | `53D2A4C05D62E09124C8D6B11F2E1B9F1F421BF0A07EE41237B63A6BDCA48E2E` | 39,857 | `7479C00AC6AED99FD896B4CBEA7B413BCA51E1140A6797A8D5D9F13B0FF283D1` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 17,656 | `5637AE3D26F35BD90E322DCEE4D9B7236F139ECF156D8C141AED4C1027BF8553` | 18,341 | `3727032601F75342E5F9D7C0192481C9080A9A1F644BE4B02B191A0733AF8FE0` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 10,500 | `0F84FB85388670BC95C054CC035BC8CBA3A0B5F730BD0BA2F685104FD37D4DD8` | 10,563 | `4B25957259BBA8BA753CAB14EA594C6EF7B69652FDD48F5ED00A2C23B4CB9363` |

---

## 9. Execution Attestation

No SQL scripts, Alembic migrations, application code, `architecture.md` edits, `prd.md` edits, or runtime tests (`PG-01`–`PG-11`) were created or executed.

