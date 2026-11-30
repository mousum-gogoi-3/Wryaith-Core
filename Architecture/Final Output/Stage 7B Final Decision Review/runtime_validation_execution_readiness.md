# Wryaith — Stage 7B Runtime Validation Execution Readiness (`DEC-PGSQL` / `DEC-REM`)

- **Decision ID:** `DEC-PGSQL` / `DEC-REM`
- **Current Status:** `NOT EXECUTED` (PostgreSQL 16, `clamd`, and Windows 11 test harnesses unavailable)
- **Original Problem:** Zero SQL DDL, RLS policies, PL/pgSQL functions, ClamAV streams, Windows `LocalService` checks, or XGBoost evaluations have been executed.
- **Verified Technical Facts:**
  - `PG-01` through `PG-11` cover GAP-01, `#2A`–`#2D`, `NEW-01`–`NEW-07`, `GAP-01`–`GAP-06`, all 8 RLS tables as `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`, non-owner), `wryaith_maint` (`SET ROLE`), all Issue #6A rules, and Alembic migration idempotency.
  - ClamAV tests cover 100 MiB clean, 99 MiB tail-EICAR, >105 MiB rejection, `AlertExceedsMax yes` (`Heuristics.Limits.Exceeded`), and timeout/socket drop.
  - Windows tests cover `LocalService` startup, folder ACLs, CNG key isolation, `\\.\pipe\wryaith_agent`, `lpBytesReturned == 0` overflow reconciliation, and `GetFinalPathNameByHandleW`.
  - XGBoost tests cover dataset split non-overlap, `feature_schema_version` compatibility, precision/recall/FPR/FNR reporting, and `model_versions` rollback.
- **Available Options:** Execute full isolated validation suite before production readiness vs. deferring execution (unacceptable for production sign-off).
- **Advantages and Disadvantages:** Executing catches compile/runtime defects (`NEW-01..05`, `GAP-01`) before application coding; requires Docker/PG 16 + `clamd` + Win11 setup.
- **Security Implications:** RLS & fencing cannot be assumed secure from documentation alone (`P-033`).
- **Operational Implications:** Must run on an isolated test DB (`ON_ERROR_STOP=1`), never dev/prod.
- **Dependencies:** User approval of Stage 7B `PROPOSED` decisions (`DEC-GAP01`, `DEC-2A..2D`, `DEC-CLAM`, `DEC-WIN`).
- **Recommended Decision:** **Mandatory Execution Gate** — execute `PG-01..11`, ClamAV 100 MiB, and Win11 `LocalService` tests before marking implementation production-ready.
- **Exact Proposed Architectural Behavior:** Track `TESTED` status separately from `APPROVED` design; record exact `SELECT version();` and unedited pass/fail logs.
- **Remaining Uncertainties:** All runtime behavior remains `UNVERIFIED` / `NOT EXECUTED`.
- **Explicit User Approval Required:** **YES** (approve as mandatory pre-production validation gate).

