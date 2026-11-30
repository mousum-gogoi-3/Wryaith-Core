# Wryaith — Stage 11E-1B: Pre-Implementation Repository and Git Safety Audit

**Audit Date:** 2026-11-30  
**Project Root:** `D:\Wryaith`  
**Stage:** Stage 11E-1B — Read-Only Pre-Implementation Repository, Environment & Git Safety Audit  
**Authoritative Design Baseline:** `S10-01`–`S10-05` Option A **`APPROVED`** (2026-11-29) | `DEC-P013`, `DEC-XGB-THRESH`, Retention Schema **`DEFERRED`** | Schema, ORM, Migrations & PL/pgSQL **`NOT IMPLEMENTED`** | `PG-01`–`PG-11` **`NOT EXECUTED`**

> [!IMPORTANT]
> **Read-Only Audit:** No application code, ORM models, SQL scripts, Alembic migrations, Docker configs, `.env` secrets, Git commits/resets, or PostgreSQL objects were created or modified during this audit.

---

## 1. Audit Date and Project Root

- **Audit Date:** 2026-11-30
- **Active Project Root:** `D:\Wryaith` (confirmed via `git rev-parse --show-toplevel` returning `D:/Wryaith`)
- **Backup Directory (`D:\Wryaith old`):** Untouched and not referenced by any project config, Git remote, or Python path.

---

## 2. Commands and Inspection Methods Used

1. **Git Audit:** `git -C "D:\Wryaith" rev-parse --show-toplevel`, `branch --show-current`, `log -n 5 --oneline`, `status -s`, `status --ignored -s`; file inspection of [`.gitignore`](file:///D:/Wryaith/.gitignore).
2. **Python Environment Audit:** `D:\Wryaith\.venv\Scripts\python.exe -c "import sys, importlib.metadata ..."` for Python version, executable path, and installed package versions; inspection of [`pyproject.toml`](file:///D:/Wryaith/pyproject.toml), [`src/wryaith/`](file:///D:/Wryaith/src/wryaith/), and [`tests/test_health.py`](file:///D:/Wryaith/tests/test_health.py).
3. **Docker & PostgreSQL Audit:** `docker compose -f D:\Wryaith\docker-compose.yml ps` and read-only SQLAlchemy queries (`SELECT current_database(), current_user`, `SHOW server_version`, `SELECT count(1) FROM information_schema.tables WHERE table_schema = current_schema()`, `SELECT rolname, rolsuper, rolbypassrls, rolcanlogin FROM pg_roles`).
4. **Alembic Audit:** `D:\Wryaith\.venv\Scripts\python.exe -m alembic current`, `heads`, `history`, `Get-ChildItem D:\Wryaith\alembic\versions`, `Base.metadata.tables`, and inspection of [`alembic.ini`](file:///D:/Wryaith/alembic.ini), [`alembic/env.py`](file:///D:/Wryaith/alembic/env.py), [`alembic/script.py.mako`](file:///D:/Wryaith/alembic/script.py.mako), [`base.py`](file:///D:/Wryaith/src/wryaith/database/base.py), [`session.py`](file:///D:/Wryaith/src/wryaith/database/session.py).
5. **Documentation Review:** Stage 10 reports (`stage_10_database_contract_report.md`, `stage_10_implementation_readiness.md`, `stage_10_user_decision_sheet.md`, `stage_10p_s10_05_approval_and_database_implementation_handoff_report.md`), Stage 11A–11D reports, Stage 11E-0/11E-0R/11E-1A reports, `Final Output/architecture.md`, `docs/architecture.md`, and `PRD/prd.md`.

---

## 3. Verified Findings

- **Project Root & Structure:** `D:\Wryaith` contains `src/wryaith/` (`api/app.py`, `core/config.py`, `database/base.py`, `database/session.py`), `tests/test_health.py`, `alembic/`, `alembic.ini`, `docker-compose.yml`, `pyproject.toml`, and `Final Output/` documentation.
- **Database State:** Local PostgreSQL `16.16` (`wryaith_dev`) is empty (`0` tables in `public` schema) and ready for initial migration authoring once role provisioning and proposed DDL confirmations are addressed.
- **Test Scope Note:** No new pytest run was executed in this read-only audit; the last verified run in Stage 11E-0R (`1 passed in 0.22s`, `tests/test_health.py::test_app_import_and_health_route`) covers FastAPI `/health` without database persistence.

---

## 4. Git Safety Findings

- **Repository Root:** `D:/Wryaith`
- **Branch & Commits:** `master` (unborn branch; `git log` returned `fatal: your current branch 'master' does not have any commits yet`).
- **Tracked vs. Untracked Files:** `0` tracked files; all project files (`.env.example`, `.gitignore`, `README.md`, `alembic.ini`, `alembic/`, `audit_arch.py`, `docker-compose.yml`, `docs/`, `pyproject.toml`, `recovery/`, `src/`, `tests/`, `Final Output/`, `Knowledge/`, `PRD/`, `Previous Architecture/`, `Problem Register/`) are **untracked (`??`)**.
- **Ignored Artifacts (`!!`):** `.env`, `.venv/`, `.pytest_cache/`, `src/wryaith.egg-info/`, and `__pycache__/` directories are properly ignored by [`.gitignore`](file:///D:/Wryaith/.gitignore).
- **`.gitignore` Gaps Identified:**
  - Missing patterns for local certificate/key artifacts (`*.crt`, `*.pfx`, `*.p12`, `*.der`) that may be generated during future Windows device-cert work, and local SQLite/log files (`*.log`, `*.db`, `*.sqlite*`).
- **Git Safety Risk:** Because `0` commits exist on `master`, there is no committed baseline to `git diff` or `git checkout` against if implementation edits need rollback.

---

## 5. Environment Findings

- **Python Interpreter:** `3.12.10` at `D:\Wryaith\.venv\Scripts\python.exe` (matches `requires-python = "==3.12.10"` in [`pyproject.toml`](file:///D:/Wryaith/pyproject.toml)).
- **Installed & Pinned Packages (Verified Match):**
  - `fastapi`: `0.165.0`
  - `pydantic`: `2.14.4`
  - `sqlalchemy`: `2.0.58`
  - `alembic`: `1.20.1`
  - `psycopg` / `psycopg-binary`: `3.3.9`
  - `pytest`: `8.4.2`
- **Application Source & Tests:** Minimal FastAPI health route (`GET /health` in `src/wryaith/api/app.py`) and `tests/test_health.py`. No ORM models or DB persistence tests exist yet.

---

## 6. PostgreSQL Findings

- **Docker Compose:** [`docker-compose.yml`](file:///D:/Wryaith/docker-compose.yml) defines `wryaith-postgres` (`postgres:16-alpine`), bound to `127.0.0.1:5432:5432`, persistent volume `wryaith_pgdata`.
- **Container Health:** `wryaith-postgres` is **`Up About an hour (healthy)`**.
- **Server Version & Identity:** PostgreSQL **`16.16`**, database `wryaith_dev`, connected user `wryaith_admin`.
- **Schema & Role State:**
  - `public` schema tables: **`0`** (database unchanged).
  - Non-system PostgreSQL roles: **`[('wryaith_admin', True, True, True)]`** (`rolsuper = True`, `rolbypassrls = True`, `rolcanlogin = True`).
  - **Missing Roles (`NOT IMPLEMENTED`):** `wryaith_app`, `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`, non-owner), `wryaith_maint`, and `wryaith_maint_user` do not exist yet.

---

## 7. Alembic Findings

- **`alembic.ini` & `alembic/env.py`:** Cleanly configured (`prepend_sys_path = src`, blank `sqlalchemy.url =`, dynamic URL injection via `get_settings().database_url` in `env.py`, `target_metadata = Base.metadata`).
- **`alembic/script.py.mako`:** Standard Alembic template present and valid.
- **`src/wryaith/database/base.py` & `session.py`:** `Base.metadata` has `NAMING_CONVENTION` configured and `list(Base.metadata.tables.keys())` is **`[]`** (empty). `session.py` defines `TENANT_GUC_NAME = "app.current_tenant"` and `set_transaction_tenant()`.
- **Alembic Live Checks:** `alembic current`, `alembic heads`, and `alembic history` connected cleanly (`Context impl PostgresqlImpl.`, `Will assume transactional DDL.`) with empty `alembic/versions/` and no applied revisions.

---

## 8. Documentation and Decision Consistency

- **`S10-01` through `S10-05` Option A:** Verified **`APPROVED`** as design decisions (2026-11-29) across all Stage 10 and Stage 11 documents, while remaining **`NOT IMPLEMENTED`** and **`NOT EXECUTED`**.
- **Distinctions Preserved:** No `PROPOSED` Stage 11E-1A DDL or rule has been silently promoted to `APPROVED`.
- **Cross-Document Note:** `Final Output/architecture.md` v2.1 (Stage 8) predates Stage 10 (`DELETED` in §12.1, missing `stage_order` in §12.3, `TIMEOUT` → `FAILED` in §10.1, 9 RLS tables in §13.1/§14.2); `S10-01`–`S10-05` remain authoritative.

---

## 9. Unresolved Decisions and Risks

1. **Proposed Supporting-Table DDL (Stage 11E-1A):** Exact column types, nullability, defaults, and `CHECK` enum values for `roles`, `users`, `api_keys`, `devices`, `investigations`, `reports`, and `audit_events` are **`PROPOSED`** (awaiting confirmation before ORM/migration authoring).
2. **Proposed `tenants.is_active` Column:** `is_active BOOLEAN NOT NULL DEFAULT TRUE` on `tenants` is **`PROPOSED`** (tightening `Previous architecture files.md` line 639) and **`NOT IMPLEMENTED`**.
3. **Proposed Cancellation Reason Persistence:** Persisting `cancel_scan_job(p_reason)` into `scan_jobs.error_message` is **`PROPOSED`** and **`NOT IMPLEMENTED`**.
4. **Role & Membership Distinction (`wryaith_app` vs. `wryaith_app_user`):** `wryaith_app` (`NOLOGIN` privilege role) and `wryaith_app_user` (`LOGIN`, member of `wryaith_app`, `NOSUPERUSER`, `NOBYPASSRLS`, non-owner) — plus `wryaith_maint` / `wryaith_maint_user` — are **`NOT IMPLEMENTED`**; currently only superuser `wryaith_admin` exists.
5. **Historical Migration & Backfill (`Issue #16`):** Required if migrating a non-empty pre-V1 database (local `wryaith_dev` is empty at `0` tables, so fresh-install path applies locally).
6. **Cascade & `RESTRICT` Interaction (`findings` ↔ `scanner_stage_results`):** `fk_findings_tenant_stage_composite` (`ON DELETE RESTRICT`, `S10-02` **`APPROVED`**) blocks `scan_jobs` `ON DELETE CASCADE` on `scanner_stage_results` if `findings` rows still exist; must be respected by deletion/test-cleanup order.
7. **`DEC-P013` and Other Deferred Decisions:** `DEC-P013` (`search_path`), `DEC-XGB-THRESH`, retention-policy schema, `AUD-06` (`SUSPICIOUS` verdict), and `AUD-07` remain **`DEFERRED`** / **`NOT IMPLEMENTED`**.

---

## 10. Readiness Classification

| Area | Classification | Rationale / Conditions / Blockers |
|---|---|---|
| **Repository Readiness** | **READY** | `D:\Wryaith` structure is clean; `D:\Wryaith old` is isolated and unused. |
| **Git Safety** | **READY WITH CONDITIONS** | `.env`, `.venv/`, and caches are ignored, but `master` has `0` commits (no rollback baseline) and `.gitignore` lacks `*.crt`/`*.pfx`/`*.p12`/`*.log`. |
| **Python Environment Readiness** | **READY** | Python `3.12.10` `.venv` has exact pinned versions matching `pyproject.toml`. |
| **PostgreSQL Readiness** | **READY WITH CONDITIONS** | `wryaith-postgres` (`16.16`) is healthy and empty (`0` tables), but `wryaith_app` / `wryaith_app_user` / `wryaith_maint` roles are not yet provisioned (`wryaith_admin` only). |
| **Alembic Readiness** | **READY** | Connects cleanly to `wryaith_dev`, `Base.metadata` is empty (`[]`), `alembic/versions/` is empty. |
| **Schema Contract Readiness** | **READY WITH CONDITIONS** | `S10-01`–`S10-05` are `APPROVED`, but Stage 11E-1A supporting-table DDL, `tenants.is_active`, and `p_reason` persistence remain `PROPOSED` until confirmed, and the 5 PL/pgSQL bodies are not yet authored. |
| **Documentation Readiness** | **READY** | Stage 10, 11A–11D, 11E-0, 11E-0R, and 11E-1A reports are complete and reconciled. |
| **Overall Stage 11E-1B Readiness** | **READY WITH CONDITIONS** | Proceed only after: (1) creating an initial Git baseline commit (recommended), (2) confirming the 3 `PROPOSED` Stage 11E-1A items, and (3) provisioning `wryaith_app` / `wryaith_app_user` / `wryaith_maint` roles. |

---

## 11. Recommended Next Implementation Task

1. **Pre-Flight (User/Repo Hygiene):** Create an initial Git baseline commit on `master` (with `.env` verified ignored) and confirm the three Stage 11E-1A `PROPOSED` items (7 supporting-table DDL details, `tenants.is_active`, `cancel_scan_job(p_reason)` in `scan_jobs.error_message`).
2. **Next Implementation Task (Stage 11E-1C):** Provision `wryaith_app`, `wryaith_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`, non-owner), `wryaith_maint`, and `wryaith_maint_user`; author SQLAlchemy 2.x ORM models under `src/wryaith/database/` and the Phase 1 Alembic migration for the 20 tables, triggers, `FORCE RLS` policies, grants/revokes, and indexes.

