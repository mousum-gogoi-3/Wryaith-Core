# Wryaith — Stage 7B Investigation: `DEC-P013` (`search_path`)

- **Decision ID:** `DEC-P013`
- **Current Status:** `DEFERRED` / `NEEDS INVESTIGATION` (`NOT EXECUTED`)
- **Original Problem:** Should `SET search_path` be added to `commit_job_results()`, `claim_worker_leases()`, and `recover_expired_leases()`?
- **Verified Technical Facts (`Previous architecture files.md` §10.1):**
  - All three PL/pgSQL functions use PostgreSQL's default **`SECURITY INVOKER`** (approved Issue #6A decision).
  - Inside all three functions, table names (`scan_jobs`, `worker_leases`, `scanner_stage_results`, `findings`, `staging_files`), sequences (`nextval('lease_version_seq')`), and functions (`clock_timestamp()`, `jsonb_typeof()`, `jsonb_array_elements()`) are **unqualified**.
  - PostgreSQL 15+ revokes `CREATE` on schema `public` from `PUBLIC` by default, preventing unprivileged `wryaith_app_user` sessions from creating shadow tables in `public`. However, an unprivileged caller can still alter its session `search_path` (e.g., `pg_temp` first) in `SECURITY INVOKER` mode.
  - Extensions `btree_gist` (`int8range`, `gist__uuid_ops`) and `pgcrypto` may be installed in `public` or a dedicated `extensions` schema depending on deployment.
- **Available Options:**
  - *Option A (`PROPOSED` — Keep `DEFERRED` until PG 16 schema audit, then prefer explicit schema qualification `public.<table>` / `pg_catalog.<fn>`):* Avoids breaking extension operators while eliminating `search_path` ambiguity.
  - *Option B (`REJECTED` without audit):* Blindly add `SET search_path = public` (risks breaking `extensions`-schema operators or `pg_catalog` resolution).
- **Advantages and Disadvantages:** Option A is safe and respects Issue #6A (`P-013`); requires verifying actual schema layout on PostgreSQL 16.
- **Security Implications:** Prevents shadow-table resolution if `pg_temp` is manipulated, without breaking `SECURITY INVOKER` + RLS.
- **Operational Implications:** Zero runtime impact until PG 16 audit runs.
- **Dependencies:** PostgreSQL 16 test environment (`DEC-PGSQL`).
- **Recommended Decision:** **Keep `SET search_path` `DEFERRED` / `NEEDS INVESTIGATION`**; verify extension schema placement and explicit `public.`/`pg_catalog.` qualification during PG 16 validation.
- **Exact Proposed Architectural Behavior:** Leave function headers unchanged (`SECURITY INVOKER` default, no `search_path` clause) until PG 16 schema-resolution verification completes.
- **Remaining Uncertainties:** Exact extension schema in target PG 16 deployment (`NOT EXECUTED`).
- **Explicit User Approval Required:** **NO** (keep `DEFERRED` per existing approved `P-013` rule).

