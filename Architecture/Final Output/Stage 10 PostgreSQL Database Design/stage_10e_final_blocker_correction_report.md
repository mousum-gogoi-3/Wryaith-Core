# Wryaith — Stage 10E: Final `S10-01` Blocker Corrections Report

**Date:** 2026-11-29  
**Stage:** Stage 10E — Final `S10-01` Blocker Corrections (Documentation-Only)  
**Baseline Architecture:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) (v2.1, unchanged SHA-256 `9D93EFBE2CEF1B60FA8571C3A63486E0B46143BC3F26E374751B8E28B37C6056`)  
**Conclusion:** **`READY FOR S10-01 APPROVAL`** (`S10-01` remains `PROPOSED` awaiting explicit user decision)

---

## 1. Backups & Before/After SHA-256 Hashes

Pre-edit backups were saved in `D:\Wryaith New\Final Output\Stage 10 PostgreSQL Database Design\backups_stage10e\`.

| File | Before Size (B) | Before SHA-256 | After Size (B) | After SHA-256 |
| :--- | ---: | :--- | ---: | :--- |
| [stage_10_database_contract_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_database_contract_report.md) | 31,146 | `0B636E98E4033BA49960D9968350E63CF8D8BCFDCFFCD43B3CAADF1108299DE8` | 32,917 | `5764B4A18E387241AAB627C171D0B37015BB55CA5D3E2E3D8ED7C675D2CABE0A` |
| [stage_10_user_decision_sheet.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_user_decision_sheet.md) | 13,151 | `53D125C08D2A721E2632BD438979328FDB6F5C11713D84D835EA7AB7204EF09F` | 13,652 | `634DEAB5CDA68FCACFE08E43D0AD592EAB1B605B155EE9C8A023A3668C2F8627` |
| [stage_10_implementation_readiness.md](file:///D:/Wryaith%20New/Final%20Output/Stage%2010%20PostgreSQL%20Database%20Design/stage_10_implementation_readiness.md) | 7,835 | `301FE00630B40E766D0CDA03CE41797054CD2EFC2134E7A95805FA818CE86DAA` | 8,247 | `47FCECC25B251C0A86708EB9845F8154B145975E7C441E38EE9F944D20C9928B` |

---

## 2. Three Technical Blockers Resolved (`1`–`3`) & Tenant Discovery Clarification

1. **Correction 1 — Cancellation and `stage_policy` Integrity (`scan_jobs.accepted_at`):**
   - *Verified Schema Gap:* `Previous architecture files.md` (`scan_jobs` lines 655–719) includes `created_at`, `submitted_at`, `started_at`, and `completed_at`, but **no acceptance marker** (`started_at` is only set at `IN_PROGRESS`, so jobs cancelled at `ACCEPTED` or `QUEUED` have `started_at IS NULL`).
   - *Smallest Safe Solution (`PROPOSED` under `S10-01`):* Added **`accepted_at TIMESTAMPTZ`** on `scan_jobs` alongside `stage_policy_id`, `stage_policy_version`, and `stage_policy`, enforced by:
     - `chk_scan_jobs_policy_tuple`: all four (`stage_policy_id`, `stage_policy_version`, `stage_policy`, `accepted_at`) are either all `NULL` or all `NOT NULL`.
     - `chk_scan_jobs_policy_at_accepted`: `lifecycle_state IN ('SUBMITTED', 'UPLOADING', 'CANCELLED') OR accepted_at IS NOT NULL`.
     - **Post-acceptance immutability:** Once `OLD.accepted_at IS NOT NULL`, `accepted_at` and the policy columns cannot be cleared or replaced (preserving the snapshot across post-acceptance `CANCELLED`, `FAILED`, `COMPLETED`, `RETRY_PENDING`, and retries).
     - **Migration note (`Issue #16`):** On existing historical DBs, `accepted_at` and policy columns are added nullable first and validated only after historical `ACCEPTED`–`FAILED` rows are accounted for under an explicit operational decision.
2. **Correction 2 — Idempotency Conflict `SQLSTATE` (`P0001` vs. `23505`):**
   - *Distinction:* Separated genuine PostgreSQL unique-constraint violations (`SQLSTATE '23505'`) and exact idempotent replays (returning existing `stage_result_id` without re-inserting `findings`) from application-level conflicting replay payloads, which now raise **`SQLSTATE 'P0001'`** (`STAGE_RESULT_CONFLICT`), rolling back the caller transaction atomically with zero partial `findings` insertion.
3. **Correction 3 — Exhaustive Finding Replay Comparison (Decoupled from `S10-02`):**
   - Duplicate `evidence_id`s within `p_findings` are rejected upfront (`SQLSTATE '22023'`).
   - On stage conflict, `record_stage_result()` compares `result_data` (`jsonb` `IS NOT DISTINCT FROM`), `staging_id` (`IS NOT DISTINCT FROM`), exact finding count (detecting both missing and unexpected additional findings), and `IS NOT DISTINCT FROM` equality across every persisted finding column (`finding_id` / `evidence_id`, `tenant_id`, `job_id`, `attempt_id`, `staging_id`, `scanner_engine`, `finding_type`, `severity`, `description`, `confidence_score`, `file_offset`, `bytes_affected`, `detection_data` `jsonb`, and `discovered_at` derived from `provenance.emitted_at::timestamptz`).
   - Scoped by `(tenant_id, job_id, attempt_id, scanner_engine)` under `S10-01`, and by `(tenant_id, stage_result_id)` only if `S10-02` is separately approved. Exact replay skips `INSERT INTO findings`.
4. **Tenant Discovery Clarification:** Retained the per-tenant worker model (`wryaith_app_user`, `SECURITY INVOKER`, `SET LOCAL app.current_tenant`, reading non-RLS `tenants`) and explicitly noted that any tenant lifecycle/status filtering must be confirmed against canonical `tenants` DDL without inventing columns or introducing RLS bypasses.

---

## 3. Readiness Verdict & Attestation

- **Verdict:** **`READY FOR S10-01 APPROVAL`** (`S10-01` remains `PROPOSED` — not approved on the user's behalf).
- **Execution Attestation:** No `architecture.md`, PRD, knowledge record, problem register, source code, SQL script, Alembic migration, or runtime test changes/executions were performed.

