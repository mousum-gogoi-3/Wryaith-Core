# Wryaith — Stage 10L: `S10-03` Approval Record & `S10-04` Technical Review Report

**Date:** 2026-11-29  
**Stage:** Stage 10L — Record `S10-03` Approval & Prepare `S10-04` Review (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)

---

## 1. Files Inspected

- [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md)
- [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md)
- [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md)
- [stage_10k_s10_03_final_technical_correction_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10k_s10_03_final_technical_correction_report.md)
- [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md)
- [prd.md](file:///D:/Wryaith%20New/PRD/prd.md)

---

## 2. `S10-03` Approval Recorded

- **Decision:** `S10-03` (`AUD-03`) — **Option A: Remove `'DELETED'` from `scan_jobs` Lifecycle**
- **Design Decision Status:** **`APPROVED`** (2026-11-29)
- **Approved Conditions Recorded:** `'DELETED'` removed from `scan_jobs.lifecycle_state` and legacy `status` `CHECK` during deprecation; `staging_files.status = 'DELETED'` kept only for confirmed successful physical removal; retention-policy schema and implementation remain **`DEFERRED`**; `Issue #16` requires auditing historical `'DELETED'` `scan_jobs` rows without auto-classifying ambiguous records or fabricating values, preserving all evidence/investigations/reports, and blocking `CHECK` validation until ambiguous rows receive an explicit operational decision.
- **Execution Status:** SQL **`NOT IMPLEMENTED`** | Alembic migrations **`NOT CREATED`** | PostgreSQL validation (`PG-01`–`PG-11`) & runtime tests **`NOT EXECUTED`**.

---

## 3. `S10-04` Table-by-Table Review (`PROPOSED` — `9 + 7 = 16` RLS Tables + Global `roles`)

| Table | V1 Necessity & Scope | PK / Tenant Ownership | Key FKs, Uniqueness & Indexes | RLS & `wryaith_app_user` Privileges | Sensitive Evidence / Security Notes |
|---|---|---|---|---|---|
| **`batches`** | Existing batch grouping (`architecture.md` §13.1) | `batch_id PK`, `tenant_id FK` (Tenant-scoped) | `UNIQUE (tenant_id, batch_id)`; `scan_jobs` references `(tenant_id, batch_id) ON DELETE SET NULL (batch_id)` | `FORCE RLS` (`app.current_tenant`); `SELECT`/`INSERT`/`UPDATE` | No max file-count/batch-size ceiling. |
| **`users`** | V1 tenant auth & RBAC (`PRD` §15.1) | `user_id PK`, `tenant_id FK` (Tenant-scoped) | `UNIQUE (tenant_id, email)`, `UNIQUE (tenant_id, user_id)` | `FORCE RLS` (`app.current_tenant`); `SELECT`/`INSERT`/`UPDATE` | Argon2/bcrypt `password_hash` only. *(Gap: lacks `role_id` assignment FK.)* |
| **`roles`** | V1 RBAC role definitions (`PRD` §15.1) | `role_id PK`, no `tenant_id` (Global system catalog) | `name UNIQUE`, `permissions JSONB` | No RLS; **`SELECT`-only** for `wryaith_app_user` | Suitable for fixed V1 platform roles; custom tenant roles deferred to V2. |
| **`api_keys`** | V1 SDK/API authentication | `key_id PK`, `tenant_id FK` (Tenant-scoped) | Composite FK `(tenant_id, user_id)` → `users`; `key_hash CHAR(64) UNIQUE`; `CHECK (expires_at IS NULL OR expires_at > created_at)` | `FORCE RLS` (`app.current_tenant`); `SELECT`/`INSERT`/`UPDATE` (revoke) | Never store plaintext keys (`key_hash` SHA-256/HMAC only). *(Gap: pre-auth tenant-context resolution required before RLS query.)* |
| **`devices`** | Windows Desktop endpoint identity | `device_id PK`, `tenant_id FK` (Tenant-scoped) | `UNIQUE (tenant_id, device_id)` | `FORCE RLS` (`app.current_tenant`); `SELECT`/`INSERT`/`UPDATE` | Stores `cert_fingerprint`/`cert_expires_at` only; never stores CNG private keys. |
| **`investigations`** | AI/Analyst investigation provenance | `investigation_id PK`, `tenant_id FK` (Tenant-scoped) | `UNIQUE (tenant_id, investigation_id)` *(Stage 10L fix)*; Composite FKs `(tenant_id, job_id)` → `scan_jobs` `ON DELETE RESTRICT` & `(tenant_id, attempt_id)` → `scan_attempts` `ON DELETE RESTRICT` *(Stage 10L fix)* | `FORCE RLS` (`app.current_tenant`); `SELECT`/`INSERT`/`UPDATE` (no `DELETE`) | Holds investigation evidence/provenance (`verdict_recommendation` advisory only). |
| **`reports`** | Generated evidence-backed reports | `report_id PK`, `tenant_id FK` (Tenant-scoped) | Composite FKs `(tenant_id, job_id)` → `scan_jobs` (`ON DELETE RESTRICT`) & `(tenant_id, investigation_id)` → `investigations` (`ON DELETE RESTRICT`) | `FORCE RLS` (`app.current_tenant`); `SELECT`/`INSERT` (immutable) | `storage_path` server-generated UUID. *(Gap: `investigation_id` nullability unconfirmed.)* |
| **`audit_events`** | Security & response audit trail | `event_id PK`, `tenant_id FK` (Tenant-scoped) | Index `(tenant_id, created_at DESC)` | `FORCE RLS` (`app.current_tenant`); **append-only** (`INSERT`/`SELECT` only; `UPDATE`/`DELETE` revoked) | Tamper-resistant audit provenance; no raw malware bytes. |

---

## 4. Tenant-Isolation & Cross-Tenant Integrity Findings

1. **`investigations` Composite Constraints Needed:** Adding `UNIQUE (tenant_id, investigation_id)` (for `reports` composite FK) and `(tenant_id, attempt_id) -> scan_attempts(tenant_id, attempt_id)` prevents cross-tenant investigation/report/attempt references.
2. **`users` ↔ `roles` Link Missing:** `users` currently lacks a `role_id` FK (or assignment mapping) in §6.2; flagged for explicit `S10-04` resolution without inventing tables.
3. **`api_keys` Pre-Auth Lookup:** Under `FORCE RLS`, `wryaith_app_user` cannot query `api_keys` by `key_hash` before `SET LOCAL app.current_tenant`; requires an explicit control-plane tenant-resolution step (no `USING (true)` or `BYPASSRLS`).
4. **Defense-in-Depth:** `FORCE RLS` complements—never replaces—composite `(tenant_id, ...)` FKs, `CHECK` constraints, and application RBAC checks.

---

## 5. RLS & Application-Role Requirements

- **Exact Reconciled RLS Count:** **9** (`APPROVED` baseline) + **7** (`PROPOSED` additions) = **16** tenant-scoped tables with `ENABLE` + `FORCE ROW LEVEL SECURITY` (`app.current_tenant`).
- **Role Privileges (`wryaith_app_user` — `NOSUPERUSER`, `NOBYPASSRLS`, non-owner):** `SELECT`-only on global `roles`; `INSERT`/`SELECT` only on append-only `audit_events`; `SELECT`/`INSERT` on `reports`; `SELECT`/`INSERT`/`UPDATE` on `batches`, `users`, `api_keys`, `devices`, `investigations`.

---

## 6. Before / After SHA-256 Hashes & Backup Locations

Pre-edit backups saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10l\`.

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 38,006 | `493DEA2DAE821AC211D91570D4C4B185927F3FFE1BC3C0537F9E8922EA74AF2D` | 37,416 | `77C4CEEB107C3F7F7A1586412B1E97542F93DDE8FF6F2E017D7E389F08AA9772` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 17,007 | `5B6726A4B5758A55F494E741BDC7415E2182AA779157296F1A6D03DF57E5924C` | 16,868 | `A8A69E7E6E92B21BEDCA7F8A94E3BCC23726BE1C2EC3788B9D216D9DAA6A1DAC` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 9,841 | `3C49DE8CBC60D811D5A449D1BED011C386E586B600589F6EB74BEE5422673BF2` | 10,267 | `5AEBE98BDF56552101A6AF85E2CE4274B5DF7CB4135EC6D418B554DBD8E05403` |

---

## 7. Implementation / Test Execution Attestation

No source code, SQL scripts, Alembic migrations, `architecture.md` edits, PRD/knowledge/problem-register edits, or runtime tests (`PG-01`–`PG-11`) were implemented, created, or executed.

---

## 8. Updated Decision Status Table

| Decision ID | Subject | Status | Notes |
| :--- | :--- | :--- | :--- |
| `DEC-GAP01`, `DEC-2A..2D`, `DEC-CLAM`, `DEC-WIN`, `DEC-PGSQL` | Stage 7D/8 Baseline | **`APPROVED`** (Gate/Design) | `PG-01..11` **`NOT EXECUTED`** |
| `DEC-XGB-THRESH`, `DEC-P013`, Retention-Policy Schema | Thresholds, `search_path`, Retention | **`DEFERRED`** | Separate design/approval required |
| **`S10-01`** (`AUD-01`) | Canonical DDL & 5 PL/pgSQL Behavioral Contracts (Option A) | **`APPROVED`** (Design, 2026-11-29) | **`NOT IMPLEMENTED`** / **`NOT CREATED`** / **`NOT EXECUTED`** |
| **`S10-02`** (`AUD-02`) | `findings.stage_result_id` 5-Column Composite FK (Option A) | **`APPROVED`** (Design, 2026-11-29) | **`NOT IMPLEMENTED`** / **`NOT CREATED`** / **`NOT EXECUTED`** |
| **`S10-03`** (`AUD-03`) | Remove `'DELETED'` from `scan_jobs` (Option A) | **`APPROVED`** (Design, 2026-11-29) | **`NOT IMPLEMENTED`** / **`NOT CREATED`** / **`NOT EXECUTED`** |
| **`S10-04`** (`AUD-04`) | Supporting V1 Tables & 16-Table RLS | **`PROPOSED`** | Prepared for user decision (with 10L findings) |
| **`S10-05`** (`AUD-05`) | Outcome-to-Status Mapping | **`PROPOSED`** | Pending (after `S10-04`) |

