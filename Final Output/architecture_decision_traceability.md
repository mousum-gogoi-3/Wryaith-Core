# Wryaith — Architecture Decision & Requirement Traceability Matrix

**Prepared:** 29 November 2026  
**Target Document:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md)  
**Audit Report:** [architecture_audit_report.md](file:///D:/Wryaith%20New/Final%20Output/architecture_audit_report.md)

---

## 1. PRD Requirements Traceability (`prd.md`)

| PRD Section | Requirement Summary | Status in Consolidated Architecture | Destination in `architecture.md` |
|---|---|---|---|
| §1.1–1.3 | Unified AI cybersecurity platform; detection independent of LLM; Qwen3 8B + MCP; no unrestricted shell/filesystem for AI; destructive actions require auth | **APPROVED** | §1, §2, §5, §8, §16 |
| §2.1, §12 | Wryaith Web (React/TS) & Demonstration Mode | **DEFERRED** (removed from active V1 build scope per Knowledge §2) | §3.2, §22 |
| §2.2, §13 | Wryaith Desktop (GUI + Background Agent + Local Response System) | **APPROVED** (Current V1 Scope) | §3.1, §7 |
| §2.3, §14 | Wryaith SDK/API (Python SDK first, `httpx`, versioned APIs, rate limiting) | **APPROVED** (Current V1 Scope) | §3.1, §9, §15 |
| §3.1–3.3, §4 | 3-stage deployment (Local dev → Public hybrid demo/relay → Full cloud production) | **APPROVED** (Stage B Web/Relay **DEFERRED**; Local → Cloud migration preserved) | §3.2, §18, §21 |
| §5 | Security Intelligence Engine (event normalization, pipeline, result classification) | **APPROVED** | §6, §12, §13 |
| §6.1–6.6 | Detection Technologies: YARA, ClamAV, XGBoost, LightGBM (if justified), Isolation Forest (proposal), Suricata (future/authorized) | **APPROVED** / **PROPOSED** | §6, §10 |
| §7 | Machine Learning System (datasets, evaluation, model registry, deployment) | **APPROVED** (Design) / **NOT EXECUTED** | §6.3, §10 |
| §8 | Qwen3 AI Investigator (structured output, evidence-first, no fabrication, cloud GPU / Ollama) | **APPROVED** | §8 |
| §9 | AI Orchestrator & MCP (File/Network/Process/TI/Investigation MCP servers, read-only default, allowlists) | **APPROVED** | §8.2, §16.2 |
| §10 | File Security Module (supported formats, no execution, containment, archive/bomb limits) | **APPROVED** / **PROPOSED** (archive limits) | §10, §11, §16.3 |
| §11 | URL & Domain Security Module (SSRF, DNS rebinding, private IP blocking, isolated fetch) | **PROPOSED** (PRD-derived) | §10.5, §16.3 |
| §15 | Database & Storage (PostgreSQL, Redis optional/deferred, Object Storage behind `StorageInterface`) | **APPROVED** (PostgreSQL, `StorageInterface`) / **DEFERRED** (Redis) | §4, §11, §13 |
| §16 | Cloud Migration & Infrastructure Abstractions | **APPROVED** | §4, §21 |
| §17 | Security, Privacy & Reliability (auth, TLS, encryption, file isolation, AI security, health checks) | **APPROVED** | §16, §17 |
| §18–20 | Tech Stack, Monorepo Structure, Phased Roadmap | **APPROVED** (adapted for Web deferral) | §4, §18 |
| §21–24 | Testing Requirements, Performance/Scalability, UX Principles, Future Expansion | **APPROVED** / **DEFERRED** | §19, §20, §22 |

---

## 2. Knowledge & Decision Records Traceability (`All knowledge and decision records.md`)

| Knowledge Section | Decision / Constraint | Label | Destination in `architecture.md` |
|---|---|---|---|
| §1–2 | Desktop + SDK/API in current scope; Web deferred; SDK alone ≠ full host protection | **APPROVED** | §2, §3 |
| §3 | Local-first, free-first, Qwen3-only (NO Hermes), fine-tuning later, modular monolith | **APPROVED** | §4, §5, §8 |
| §4 | Stack: Python 3.12+, FastAPI, Pydantic v2, Uvicorn, PG 16 (RLS/JSONB), SQLAlchemy, Alembic, `StorageInterface`, in-process runner/limiter, PySide6, asyncio/pywin32, `httpx`, PyInstaller, Docker Compose | **APPROVED** | §4 |
| §5 | ClamAV `clamav/clamav:1.5`, `127.0.0.1:3310`, `zINSTREAM`, `StreamMaxLength` 50M vs 100 MB reconciliation | **PROVISIONAL / CORRECTED** | §10.1 |
| §6 | 100 MB V1 individual file limit; no arbitrary batch count/size ceiling; 10,000 files is example only; O(1) SHA-256 | **APPROVED** | §11.1, §11.3 |
| §7 | Desktop trust boundary (CNG key, non-elevated GUI, `LocalService` preferred, `\\.\pipe\wryaith_agent`, ACLs/SID/Authenticode, no challenge-response, dev CA 5y / prod cert 365d) | **APPROVED** (Direction) | §7 |
| §7 | DB Tenant Isolation: `app.current_tenant`, `SET LOCAL`, FORCE RLS on 8 tables, non-superuser/non-owner/non-BYPASSRLS app role, `SET ROLE wryaith_maint`, composite FK `(tenant_id, job_id)` | **APPROVED** | §13, §14 |
| §8.1 | `commit_job_results()`: require `IN_PROGRESS`, `p_results_data` (Structure A), `p_findings` (Structure B), exact 1-row lease release, default `SECURITY INVOKER` (keep unchanged), no `search_path` without investigation | **APPROVED** / **DEFERRED** (`search_path`) | §14.3, §22 |
| §8.2 | `provenance.emitted_at` explicit TZ (`Z` or `±HH:MM`), reject naive, map to `findings.discovered_at`, no `NOW()` fallback | **APPROVED** | §12.3, §14.3 |
| §8.3–8.4 | Canonical Structure B fields (`evidence_id`, `finding_type`, `severity`, `description`, `detection_data`, optional `confidence` [0,1], `file_offset >= 0`, `bytes_affected >= 0`), `p_findings` JSONB array (`[]` valid, reject NULL/null/non-array) | **APPROVED** | §12.3, §14.3 |
| §8.5 | Deferred Issue #6A / #2 topics: retry attempt isolation, required vs optional stages, cancellation completeness, pre-`BENIGN` integrity verification | **DEFERRED** | §12.1–12.2, §22 |

---

## 3. Previous Architecture Traceability (`Previous architecture files.md`)

| Previous Section | Content | Action Taken | Destination in `architecture.md` |
|---|---|---|---|
| §1–3 | Overview, Scope, Phases, Core Stack | Preserved; aligned with Knowledge §4 | §1–§4 |
| §4 | ClamAV `zINSTREAM`, strict `>=` deadline, Volume Copy-Up backup | Preserved; reconciled `StreamMaxLength` 50M vs 100 MB | §10.1, §17.2 |
| §5 | PostgreSQL RLS, connection pooling `SET LOCAL`, FORCE RLS on 8 tables, Roles | Preserved; removed `file_analyses` ambiguity & line 1496 `SET` contradiction | §13, §14 |
| §6, §16 | Windows file scanning (TOCTOU, handle retention, `FILE_FLAG_OPEN_REPARSE_POINT`, `FILE_ID_INFO`, USN Journal) | Preserved with security caveats and `LocalService` vs USN privilege note | §7.3, §7.4 |
| §7–8 | 100 MB file size policy, Batch processing | Preserved | §11.1, §11.3 |
| §9.1–9.2 | Lifecycle states, Completeness, Verdict orthogonal model, `CANCELLED` persistence gap | Preserved & reconciled (`FAILED` + `MALICIOUS` allowed) | §12.1, §12.2 |
| §10.1 | Core 10-table PostgreSQL schema, `claim_worker_leases()`, `commit_job_results()`, `recover_expired_leases()` | Preserved; **fixed 5 DDL/PLpgSQL bugs** (`NEW-01` to `NEW-05`, Issue #20) | §13.2, §14.1–14.4 |
| §8.5–8.6 (embedded) | Detection Policy Layer (future), Structure A & B Evidence Contract, Investigation Result artifact, 8 examples | Preserved and placed in logical order | §6.4, §12.3, §8.3 |
| §9.3, §11–14 | File Identity, Idempotency, Result Cache, Resumable Chunked Uploads, Resource Management, Streaming | Preserved; aligned `CLEAN`/`INFECTED` terminology to `BENIGN`/`MALICIOUS` | §11, §12.4, §20 |
| §15, §17–20 | Scanner limits, Health checks, Deployment, Security controls, Load test scenarios | Preserved | §10, §16, §17, §18, §19 |
| §21 (duplicate) | JWT-Based Quarantine Authorization | Preserved; fixed missing `'RESTORED'` in `staging_files.status` CHECK | §13.2, §15.3 |
| §22 | Decision Status & Unresolved Questions | Consolidated into Decision Register & Deferred Decisions | §22, §24 |
| Appendix A & B | Migrations (A.0–A.7), RLS Tests (A.8), Function Audit (A.9), Corrections Summary (B.1–B.10) | Preserved; fixed §A.2–A.4 orphan query bug, §A.8 fixture bugs, §A.9 stale note | §13.4, §14.5, §19.2 |

---

## 4. Problem Register Traceability (Issues 1–25 & P-001–P-033)

- **Issues 1–25:** All 25 issues are individually audited in [architecture_audit_report.md](file:///D:/Wryaith%20New/Final%20Output/architecture_audit_report.md) §3 and addressed in `architecture.md` sections §12 (Issues 1–8), §13 (Issues 16–20), §14 (Issues 6–15), §19.2 (Issues 21–25), and §22 (Deferred sub-decisions).
- **P-001 to P-003 (Doc integrity):** Addressed in `architecture.md` §1 (Document Status & Source Authority) and `architecture_audit_report.md` §1.
- **P-004 to P-006 (Scope & local-first/cloud-movable):** Addressed in `architecture.md` §2, §3, §4, §21.
- **P-007 to P-018 (Issue #6A contracts & RLS):** Addressed in `architecture.md` §12.3, §13, §14.
- **P-019 to P-023 (Batch, resource, upload, leases, verdict):** Addressed in `architecture.md` §11, §12, §20, §22.
- **P-024 to P-026 (Windows agent, certs, ClamAV):** Addressed in `architecture.md` §7, §10.1.
- **P-027 to P-030 (Modular monolith, AI/MCP, ML):** Addressed in `architecture.md` §4, §6, §8, §16.2.
- **P-031 to P-033 (Decision labels & evidence discipline):** Enforced throughout all three deliverables.

