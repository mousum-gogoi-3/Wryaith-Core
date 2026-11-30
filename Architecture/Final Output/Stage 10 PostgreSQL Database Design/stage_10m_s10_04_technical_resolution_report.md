# Wryaith — Stage 10M: `S10-04` Supporting-Table Technical Resolution Report

**Date:** 2026-11-29  
**Stage:** Stage 10M — Resolve `S10-04` Supporting-Table Technical Findings (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)

---

## 1. Verified Source Files & Current Baseline

- **Files Read:** `stage_10_database_contract_report.md`, `stage_10_user_decision_sheet.md`, `stage_10_implementation_readiness.md`, `stage_10l_s10_03_approval_and_s10_04_review_report.md`, `architecture.md` (v2.1), `PRD\prd.md`, `Knowledge\All knowledge and decision records.md`.
- **Current Baseline:** `S10-01` (Option A), `S10-02` (Option A), and `S10-03` (Option A) are **`APPROVED`** (design decisions, 2026-11-29); `S10-04` and `S10-05` remain **`PROPOSED`**; `DEC-XGB-THRESH`, `DEC-P013`, and retention-policy schema remain **`DEFERRED`**; SQL is **`NOT IMPLEMENTED`**, Alembic migrations **`NOT CREATED`**, and `PG-01`–`PG-11` **`NOT EXECUTED`**.

---

## 2. Finding 1 — `api_keys` Pre-Authentication Under `FORCE ROW LEVEL SECURITY`

- **Original Problem:** `api_keys` is tenant-scoped with `FORCE ROW LEVEL SECURITY` (`app.current_tenant`), `wryaith_app_user` lacks `BYPASSRLS`, and `USING (true)` is prohibited (`Issue #12`). An incoming API key cannot query `api_keys` until `app.current_tenant` is set.
- **Options Evaluated:**
  1. **Option 1A — Tenant-Aware Token Envelope / Header (`wry_<tenant_id>.<key_prefix>.<secret>` or `X-Tenant-ID` + `key_prefix` + `<secret>`):**
     - *Flow:* App parses non-secret `tenant_id` and `key_prefix`, begins transaction with `SET LOCAL app.current_tenant = '<tenant_id>'`, queries `api_keys` (`WHERE key_prefix = $1` under `FORCE RLS`), verifies `revoked_at IS NULL`, `expires_at IS NULL OR expires_at > clock_timestamp()`, and constant-time verifies `key_hash = sha256(secret)`.
     - *Security & Failure Behavior:* Zero secret material exposed before auth; unknown, revoked, expired, malformed, or wrong-tenant keys all return identical `401 Unauthorized` (preventing enumeration); rotation issues a new `(key_id, key_prefix, key_hash)` and sets `revoked_at` inside tenant RLS; 100% `SECURITY INVOKER` under `wryaith_app_user`.
  2. **Option 1B — Minimal Global Key-Locator Table (`api_key_locators`: `key_prefix TEXT PK`, `tenant_id UUID NOT NULL REFERENCES tenants(tenant_id)`, `is_active BOOLEAN`):**
     - *Flow:* App parses `key_prefix` from opaque `wry_<key_prefix>_<secret>`, queries non-RLS `api_key_locators` (`SELECT tenant_id FROM api_key_locators WHERE key_prefix = $1`), opens tenant txn with `SET LOCAL app.current_tenant`, then verifies `key_hash`, `revoked_at`, and `expires_at` on `FORCE RLS`-protected `api_keys`.
     - *Security & Privileges:* Zero secret material in `api_key_locators`; `wryaith_app_user` gets `SELECT`/`INSERT`/`UPDATE` on `api_key_locators` alongside `api_keys`; uniform `401` prevents prefix/tenant disclosure; adds one global locator table.
  3. **Option 1C — Narrowly Scoped `SECURITY DEFINER` Lookup Function (`REJECTED`):**
     - Requires privileged ownership (`BYPASSRLS`/table owner), explicit `SET search_path` (conflicting with `DEC-P013` **`DEFERRED`** until live PG 16 audit), and violates `DEC-2D`'s `SECURITY INVOKER` default while widening attack surface.
- **Recommended Resolution (`PROPOSED`):** Reject Option 1C (`SECURITY DEFINER`). Select **Option 1A** (if tenant-aware token/header format is acceptable, zero new tables) or **Option 1B** (if opaque tokens without `tenant_id` are required). Left as an explicit user sub-choice under `S10-04`.

---

## 3. Finding 2 — `users` and `roles` Relationship

- **Original Problem:** `users` lacked an explicit relationship to the global `roles` catalog.
- **Evaluation:** `PRD\prd.md` (§12.3, §15.1, §17) establishes RBAC without a multi-role-per-user requirement. Direct `users.role_id` is simpler and avoids inventing an unrequested `user_roles` table.
- **Recommended Resolution (`PROPOSED`):**
  - Add `role_id UUID NOT NULL REFERENCES roles(role_id) ON DELETE RESTRICT` on `users` (one V1 role per user).
  - Global `roles` remains `SELECT`-only for `wryaith_app_user` (managed via migrations/admin).
  - Revocation/deactivation uses `users.is_active = FALSE` or role reassignment; every role change writes an append-only row to `audit_events` inside the tenant transaction (`SET LOCAL app.current_tenant`), preserving tenant isolation via `FORCE RLS` on `users` and `audit_events`.

---

## 4. Finding 3 — `investigations` Composite Keys & Foreign Keys

- **Original Problem:** `investigations` lacked `UNIQUE (tenant_id, investigation_id)` (needed by `reports`) and a composite FK `(tenant_id, attempt_id) -> scan_attempts(tenant_id, attempt_id)`.
- **Recommended Resolution (`PROPOSED`):**
  - Add `CONSTRAINT uq_investigations_tenant_inv UNIQUE (tenant_id, investigation_id)` on `investigations`.
  - Add `CONSTRAINT fk_investigations_tenant_attempt FOREIGN KEY (tenant_id, attempt_id) REFERENCES scan_attempts(tenant_id, attempt_id) ON DELETE RESTRICT` (matching `S10-01`'s `uq_scan_attempts_tenant_attempt UNIQUE (tenant_id, attempt_id)`), alongside `fk_investigations_tenant_job` (`ON DELETE RESTRICT`).
  - **Fresh vs. Historical (`Issue #16`):** Fresh installs enforce `NOT NULL` + both FKs directly; existing historical DBs add `attempt_id` nullable first without fabricating `scan_attempts` or `investigations` rows, enforcing `NOT NULL` only after historical rows are accounted for under an explicit operational decision.

---

## 5. Finding 4 — `reports.investigation_id` Nullability (`UNDECIDED` Business Rule)

- **PRD Verification:** `PRD\prd.md` mentions both "Investigation reports" (§3, §12.7) and "Basic scan history and report interface" (§18 Phase 3) without specifying whether standalone reports without an investigation are required in V1. The business requirement is therefore **`UNDECIDED`**.
- **Options Evaluated:**
  - **Option 4A (`PROPOSED` Recommended — `investigation_id UUID NULL`):** `reports` has `job_id UUID NOT NULL`, `investigation_id UUID NULL`, `FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id) ON DELETE RESTRICT`, and `FOREIGN KEY (tenant_id, investigation_id) REFERENCES investigations(tenant_id, investigation_id) ON DELETE RESTRICT`. Under PostgreSQL `MATCH SIMPLE`, `NULL` `investigation_id` allows standalone job reports while non-`NULL` `investigation_id` strictly enforces same-tenant `investigations` ownership (zero cross-tenant risk).
  - **Option 4B (`investigation_id UUID NOT NULL`):** Enforces that every report must belong to an investigation; prevents standalone scan reports without first creating an `investigations` row.

---

## 6. Before / After SHA-256 Hashes & Backups

Backups saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10m\`.

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 37,416 | `77C4CEEB107C3F7F7A1586412B1E97542F93DDE8FF6F2E017D7E389F08AA9772` | 38,480 | `53D2A4C05D62E09124C8D6B11F2E1B9F1F421BF0A07EE41237B63A6BDCA48E2E` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 16,868 | `A8A69E7E6E92B21BEDCA7F8A94E3BCC23726BE1C2EC3788B9D216D9DAA6A1DAC` | 17,656 | `5637AE3D26F35BD90E322DCEE4D9B7236F139ECF156D8C141AED4C1027BF8553` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 10,267 | `5AEBE98BDF56552101A6AF85E2CE4274B5DF7CB4135EC6D418B554DBD8E05403` | 10,500 | `0F84FB85388670BC95C054CC035BC8CBA3A0B5F730BD0BA2F685104FD37D4DD8` |

---

## 7. Remaining Unresolved Questions & Governance Status

- **Open Sub-Choices for `S10-04` Decision:**
  1. `api_keys` pre-auth tenant locator: **Option 1A** (tenant-aware token/header) vs. **Option 1B** (`api_key_locators`).
  2. `reports.investigation_id` nullability (`UNDECIDED` business requirement): **Option 4A** (nullable, supports standalone + investigation reports) vs. **Option 4B** (`NOT NULL`, investigation-only).
- **Governance Status:** `S10-01`–`S10-03` = **`APPROVED`** (design); `S10-04` and `S10-05` = **`PROPOSED`**; `DEC-XGB-THRESH`, `DEC-P013`, retention-policy schema = **`DEFERRED`**.

---

## 8. Execution Attestation

No SQL scripts, Alembic migrations, application code, `architecture.md` edits, PRD edits, or runtime tests (`PG-01`–`PG-11`) were created or executed.

