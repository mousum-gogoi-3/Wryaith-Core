# Wryaith — Consolidated System Architecture

**Document Version:** 2.0 (Consolidated Baseline)  
**Date:** 29 November 2026  
**Status:** **PROPOSED / CONSOLIDATED DOCUMENTATION — NOT IMPLEMENTED — NOT EXECUTED**  
**Related Deliverables:**
- [architecture_audit_report.md](file:///D:/Wryaith%20New/Final%20Output/architecture_audit_report.md) — Full audit of Issues 1–25 and newly discovered defects (`NEW-01` to `NEW-13`)
- [architecture_decision_traceability.md](file:///D:/Wryaith%20New/Final%20Output/architecture_decision_traceability.md) — Traceability from PRD, Knowledge, Previous Architecture, and Problem Register

> [!IMPORTANT]
> **Evidence & Implementation Boundary:** No Wryaith runtime code, PostgreSQL 16 schema, or ClamAV integration has been executed or verified in this consolidation pass. All SQL DDL, RLS policies, PL/pgSQL functions, and test scripts in this document are **DESIGN / DOCUMENTATION** artifacts (`NOT EXECUTED`) until implemented and tested against live infrastructure.

---

## 1. Document Purpose, Status, and Decision Labels

This document is the single consolidated architecture for the **Wryaith** AI-assisted cybersecurity platform. It preserves established decisions, incorporates previously approved Issue #2 and Issue #6A corrections, reconciles contradictions identified in prior drafts, and explicitly isolates deferred or unverified items.

Throughout this document, decisions carry explicit status labels:
- **APPROVED**: Explicitly approved architectural decision or requirement in project records.
- **CORRECTED**: Previously identified documentation/design defect corrected in this consolidated specification.
- **PROPOSED**: Technically recommended design or fix awaiting formal approval/validation.
- **DEFERRED**: Explicitly postponed decision; must not be treated as approved or implemented.
- **UNVERIFIED**: Insufficient evidence to establish correctness or runtime behavior.
- **NOT EXECUTED**: SQL, tests, or integration checks that have not been run against live systems.

---

## 2. Product Overview & Architectural Principles

Wryaith is a unified, AI-assisted cybersecurity platform combining deterministic detection engines (ClamAV, YARA), machine learning (XGBoost baseline), threat intelligence, and a local/cloud LLM investigator (**Qwen3 8B**) behind controlled **Model Context Protocol (MCP)** tool boundaries.

### Core Architectural Principles (**APPROVED**)
1. **Local-First & Free-First:** All V1 components run locally without paid hosted APIs.
2. **Modular Monolith Initially:** Avoid premature microservices, Kubernetes, or Redis/Arq until measured scale justifies them.
3. **Cloud-Movable Abstractions:** Isolate storage (`StorageInterface`), AI inference (`InferenceProvider`), database access, and job execution behind clean interfaces so central services can migrate to cloud infrastructure without redesign.
4. **Detection Independence from LLM:** YARA, ClamAV, and ML pipelines must operate normally even if Qwen3/Ollama is offline.
5. **Evidence-First AI:** Qwen3 is an **AI Investigator** only—it explains, correlates, and recommends, but **never** fabricates tool results, **never** assigns authoritative `findings` or `verdict` values, and has **no** unrestricted shell, PowerShell, or filesystem access.
6. **Qwen3 Only (No Hermes):** Qwen3 8B (via Ollama in local dev; cloud GPU in future production) is the selected LLM family. Fine-tuning (LoRA/QLoRA) is **DEFERRED** to a later phase.
7. **Authorization Outside the Model:** Destructive or response actions require explicit policy/user/admin authorization enforced outside the LLM.

---

## 3. Scope, Coverage Boundaries, and Non-Goals

### 3.1 Active V1 Build Scope (**APPROVED**)

| Product | Description | Current Scope |
|---|---|---|
| **Wryaith Desktop** | Windows desktop GUI (PySide6) + privileged/isolated background Windows agent (`pywin32` / `asyncio`) for local scanning, monitoring, alerts, and authorized local response. | **APPROVED (In Scope)** |
| **Wryaith SDK/API** | Versioned FastAPI backend + Python SDK (`httpx` + Pydantic v2 contracts) for developer integration (file scanning, URL analysis, hash reputation, investigations, reports). | **APPROVED (In Scope)** |

**Coverage Boundary Clarification (**APPROVED**):** Wryaith SDK/API alone cannot observe host-level OS processes, filesystem events, or local network sockets unless paired with a host/endpoint agent. Architecture and documentation must never overstate SDK-only host coverage.

### 3.2 Deferred Scope & Non-Goals (**DEFERRED**)

| Item | Status | Notes |
|---|---|---|
| **Wryaith Web** (React + TypeScript dashboard & Demonstration Mode) | **DEFERRED** | Removed from active V1 build scope per latest project direction; PRD §12 requirements are preserved for future integration without redesign. |
| **Cloud Relay** (Stage B public demo relay to developer laptop) | **DEFERRED** | Not required while Wryaith Web is deferred. |
| **Redis / Arq** | **DEFERRED** | Optional; PostgreSQL 16 + in-process runner/rate-limiter are used in V1. |
| **Browser Extension & Suricata** | **DEFERRED** | Future expansion capabilities (PRD §4.2, §6.6). |
| **Qwen3 Fine-Tuning (LoRA/QLoRA)** | **DEFERRED** | Planned after reliable investigation workflows exist. |

---

## 4. Technology Stack & Abstractions

| Layer | Technology | Status | Notes |
|---|---|---|---|
| **Language / Runtime** | Python 3.12+ | **APPROVED** | Core backend, agent, SDK, orchestrator. |
| **API Framework** | FastAPI + Pydantic v2 + Uvicorn | **APPROVED** | Versioned REST APIs, OpenAPI docs, shared contracts. |
| **Database** | PostgreSQL 16 (JSONB, RLS, `btree_gist`, `pgcrypto`) | **APPROVED** | Authoritative durable state and queue source of truth. |
| **ORM / Migrations** | SQLAlchemy + Alembic | **APPROVED** | Versioned schema migrations. |
| **Object / File Storage** | Local filesystem behind `StorageInterface` | **APPROVED** | Replaceable with MinIO / Cloud Object Storage later. |
| **Job Runner & Rate Limiting** | In-process `asyncio` runner & rate limiter | **APPROVED** | Redis/Arq **DEFERRED** until justified by scale. |
| **Signature / Rule Scanners** | ClamAV (`clamd` via `zINSTREAM`), YARA (`pyYARA`) | **APPROVED** | Deterministic detection engines. |
| **ML Detection** | XGBoost (`joblib` + model versioning) | **APPROVED** | LightGBM (**DEFERRED** unless justified by benchmarks); Isolation Forest (**PROPOSED**). |
| **AI Investigator** | Qwen3 8B via Ollama (`InferenceProvider` interface) | **APPROVED** | Cloud GPU provider **DEFERRED** to cloud migration. |
| **AI Tool Integration** | MCP Python SDK (in-process / stdio servers) | **APPROVED** | No network-exposed MCP ports in V1. |
| **Desktop GUI & Agent** | PySide6 GUI + Windows `asyncio` agent (`pywin32` service) | **APPROVED** | Packaged via PyInstaller. |
| **Python SDK** | `httpx` + mirrored Pydantic v2 contracts | **APPROVED** | First developer SDK target. |
| **Local Dev Infra** | Docker Compose (PostgreSQL 16, ClamAV) | **APPROVED** | No React/Node or Kubernetes in V1. |

---

## 5. High-Level System Architecture

Wryaith is structured as a **modular monolith** with strict trust and data boundaries:

```text
┌──────────────────────────────┐        ┌──────────────────────────────────┐
│   Wryaith Desktop (Windows)  │        │   External / Developer Apps      │
│  ┌────────────────────────┐  │        │  ┌────────────────────────────┐  │
│  │ PySide6 GUI (Standard) │  │        │  │ Wryaith Python SDK (httpx) │  │
│  └───────────┬────────────┘  │        │  └─────────────┬──────────────┘  │
│              │ Named Pipe    │        └────────────────┼─────────────────┘
│              │ \\.\pipe\     │                         │ HTTPS / REST
│              │ wryaith_agent │                         │ (Versioned API)
│  ┌───────────▼────────────┐  │                         ▼
│  │ Windows Agent Service  │──┼───────►┌──────────────────────────────────┐
│  │ (LocalService, CNG Key)│  │        │     Wryaith Backend (FastAPI)    │
│  └────────────────────────┘  │        │  ┌────────────────────────────┐  │
└──────────────────────────────┘        │  │ API / Auth / Rate Limiter  │  │
                                        │  └─────────────┬──────────────┘  │
                                        │                ▼                 │
                                        │  ┌────────────────────────────┐  │
                                        │  │ Security Intelligence      │  │
                                        │  │ Engine & Job Orchestrator  │  │
                                        │  └──┬──────────┬───────────┬──┘  │
                                        │     │          │           │     │
                                        │     ▼          ▼           ▼     │
                                        │  ClamAV      YARA       XGBoost  │
                                        │  (clamd)   (pyYARA)    (joblib)  │
                                        │     │          │           │     │
                                        │     └──────────┼───────────┘     │
                                        │                ▼                 │
                                        │  ┌────────────────────────────┐  │
                                        │  │ PostgreSQL 16 (RLS + JSONB)│  │
                                        │  │ & StorageInterface (Disk)  │  │
                                        │  └─────────────┬──────────────┘  │
                                        │                │                 │
                                        │  ┌─────────────▼──────────────┐  │
                                        │  │ AI Orchestrator + MCP      │  │
                                        │  │ (stdio/in-process)         │  │
                                        │  └─────────────┬──────────────┘  │
                                        │                ▼                 │
                                        │  ┌────────────────────────────┐  │
                                        │  │ InferenceProvider (Ollama) │  │
                                        │  │ -> Qwen3 8B                │  │
                                        │  └────────────────────────────┘  │
                                        └──────────────────────────────────┘
```

---

## 6. Security Intelligence Engine & Detection Pipeline

### 6.1 Core Pipeline (**APPROVED**)
1. **Event / Request Ingestion & Validation:** Validate API/agent inputs against Pydantic v2 schemas.
2. **Normalization:** Convert heterogeneous inputs into a common event schema (`event_id`, `tenant_id`, `device_id`, `event_type`, `timestamp`, `file_hash`, metadata).
3. **Feature Extraction & Deterministic Scanning:** Invoke applicable engines (ClamAV, YARA, XGBoost) independently of LLM availability.
4. **Evidence Normalization:** Engines emit **Structure A** (execution envelope) containing **Structure B** (normalized findings).
5. **Persistence & Verdict Assignment:** `commit_job_results()` atomically persists stage results, findings, and job outcome to PostgreSQL 16.
6. **AI Investigation (Optional / Asynchronous):** Qwen3 8B investigates persisted evidence via MCP tools and emits an **Investigation Result** artifact (§8.3).

### 6.2 Detection Technologies
- **ClamAV (`APPROVED`):** Signature-based scanning via `clamd` `zINSTREAM` (§10.1).
- **YARA (`APPROVED`):** Pattern/rule matching via `pyYARA` with versioned rule sets (§10.2).
- **XGBoost (`APPROVED`):** Baseline ML classifier using `joblib` artifacts, versioned feature schemas, and calibrated/raw score separation (§10.3).
- **LightGBM (`DEFERRED`):** Only introduced if benchmarks demonstrate measurable improvement over XGBoost.
- **Isolation Forest (`PROPOSED`):** Future anomaly detection; `anomaly_score` must never be equated to XGBoost `raw_score` or `confidence`.

### 6.3 Detection Policy Layer (**APPROVED FUTURE COMPONENT — NOT IMPLEMENTED**)
Currently, `commit_job_results()` uses a temporary shortcut mapping `HIGH`/`CRITICAL` finding severity to `verdict = 'MALICIOUS'`. The future **Detection Policy Layer** will sit between Evidence Normalization and `commit_job_results()` to apply configurable per-tenant/per-profile rules and populate finding-level `classification`, enabling policy-driven `SUSPICIOUS` and `MALICIOUS` determinations.

---

## 7. Wryaith Desktop & Windows Agent Security Architecture

### 7.1 Privilege Separation & Key Isolation (**APPROVED**)
- **GUI (`PySide6`):** Runs as a standard, **non-elevated** user process. Displays device health, alerts, scan history, quarantine management, and settings. Must **never** have direct access to the device private key.
- **Background Agent (`pywin32` / `asyncio`):** Runs independently as a Windows Service. Holds the device private key in **Windows CNG machine-protected storage**.
- **Service Account (`APPROVED` Direction / `NEEDS CLARIFICATION` for USN):** Prefer **`LocalService`** (least privilege) over `LocalSystem` unless technically justified.
  - *Trade-off (`NEW-11`):* USN Journal change-journal operations require administrative/`SeManageVolumePrivilege` rights (per Windows SDK). If USN Journal is enabled in V1, the service privilege model must explicitly justify the required privilege or scope `ReadDirectoryChangesW` to user-accessible paths under `LocalService`.

### 7.2 Named-Pipe IPC Security (**APPROVED**)
- **Pipe Name:** `\\.\pipe\wryaith_agent`
- **Controls:** Explicit Windows DACL/ACLs restricting pipe access, peer **SID** validation, **Session ID** validation, **executable process path** validation, and **Authenticode signature verification** on connecting client binaries.
- **No Challenge-Response:** Challenge-response authentication on the named pipe was explicitly not selected.

### 7.3 Windows File-Scanning Security & TOCTOU (**APPROVED with Caveats**)
- **Streaming Handle Retention:** Open target files once with `CreateFile` and read/hash incrementally using the same `HANDLE`.
- **TOCTOU Caveat:** Retaining an open handle with `FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE` does **not** prevent in-place content modification by another writer. True content immutability requires restrictive sharing (excluding write/delete, which may fail on locked files) or Volume Shadow Copy (VSS).
- **Reparse Points / Symlinks (`VERIFIED` Caveat):** `FILE_FLAG_OPEN_REPARSE_POINT` applies only to the **final path component**; intermediate junctions/symlinks are still traversed. Always resolve the opened handle via `GetFinalPathNameByHandle` and verify containment within allowed boundaries. `NtCreateFile` with `RootDirectory` / `OBJ_DONT_REPARSE` remains **UNVERIFIED** pending Windows SDK validation.
- **File Identity:** `FILE_ID_INFO` (`VolumeSerialNumber` + 128-bit `FILE_ID_128`) identifies a file on a volume but must be paired with SHA-256 content hashing.

### 7.4 Device Certificate Lifecycle (**APPROVED Direction — UNIMPLEMENTED**)
- **Local Development:** Self-signed CA with **5-year** validity.
- **Production Direction:** Device certificates with **365-day** validity; future cloud KMS/HSM and cloud CA/mTLS. Enrollment, renewal, and revocation workflows remain **UNIMPLEMENTED**.

---

## 8. Qwen3 AI Investigator, Orchestrator & MCP Architecture

### 8.1 Inference Abstraction (**APPROVED**)
- All LLM calls go through an `InferenceProvider` interface.
- **V1 Implementation:** Local Qwen3 8B via Ollama.
- **Future Implementation:** Cloud GPU-hosted Qwen3 8B.

### 8.2 AI Orchestrator & MCP Boundaries (**APPROVED**)
- **Transport:** MCP Python SDK over **in-process / stdio** only (no network-exposed MCP ports in V1).
- **Planned MCP Domains:** File Security, Network Security, Process Security, Threat Intelligence, Investigation (implemented only when backed by real Wryaith services).
- **Security Controls (`APPROVED` / `PROPOSED`):**
  - Read-only tools by default; strict Pydantic/JSON Schema argument validation.
  - Tenant authorization and tool allowlists enforced in the Orchestrator (outside Qwen3).
  - Bounded tool-call loop iterations and per-tool execution timeouts (`PROPOSED`).
  - All tool inputs/outputs treated as untrusted data to mitigate prompt injection (`NEW-12`).

### 8.3 Investigation Result Artifact (**PROPOSED**)
Qwen3 **must never** emit into the Detection Evidence Contract (Structure A/B). Its output uses a separate **Investigation Result** artifact (`investigation_id`, `tenant_id`, `job_id`, `engine.name = "qwen3"`, `prompt_version`, `reasoning_summary`, `tool_calls`, `findings_recommended`, `verdict_recommendation` restricted to `SUSPICIOUS | BENIGN | UNKNOWN` — never `MALICIOUS`, `investigation_timestamp`, `disposition`).
- `findings_recommended` and `verdict_recommendation` are **strictly advisory** and never enter `findings` or `scan_jobs.verdict`.

---

## 9. Wryaith SDK & API Architecture

- **Python SDK (`APPROVED`):** Built on `httpx` with Pydantic v2 contracts mirrored from the FastAPI backend (`WryaithClient(api_key=...)`).
- **API Design (`APPROVED`):** Versioned endpoints (`/api/v1/...`), structured error responses, OpenAPI/Swagger documentation, per-tenant rate limiting (in-process initially), and audit logging.
- **Authentication (`PROPOSED`):** API keys stored as cryptographic hashes in a tenant-isolated `api_keys` table (PRD §15.1, `NEW-08`), never in plaintext.

---

## 10. Scanner Integrations & Limitations

### 10.1 ClamAV Integration (**PROVISIONAL — `NOT EXECUTED`**)
- **Container & Endpoint:** `clamav/clamav:1.5` (image digest pinning deferred to hardening) listening on `127.0.0.1:3310` (localhost only).
- **Protocol:** `zINSTREAM\0` followed by `<4-byte big-endian length><chunk>` (e.g., 256 KB chunks), terminated by `<00 00 00 00>`.
- **Response Handling (`APPROVED`):** Use a monotonic deadline (`time.monotonic() + RESPONSE_TIMEOUT`) checked with `>=`; use `select`/`poll` before `recv`; enforce a **1 MB** response cap; close immediately on oversized/malformed/timed-out responses without draining.
- **StreamMaxLength Reconciliation (`CORRECTED` / `PROPOSED` — `NEW-10`):** Prior drafts listed `StreamMaxLength: 50M` (provisional) alongside a **100 MB** (`100 * 1024 * 1024` bytes) V1 individual file-size policy. A `50M` limit would falsely fail valid 51–100 MB files. `StreamMaxLength` **must be configured `>= 100M`** (binary MiB) to match the 100 MB V1 policy, and validated against `clamd`.
- **Provisional Concurrency:** `MaxThreads: 10`, `MaxQueue: 50` (provisional; require benchmark validation).

### 10.2 YARA Integration (**APPROVED**)
- Executed via `pyYARA` with versioned rule sets and configurable timeouts/memory limits. Errors or timeouts yield `ERROR`/`TIMEOUT`, never `BENIGN`.

### 10.3 Machine Learning Integration (**APPROVED Baseline**)
- **XGBoost** baseline with `joblib` artifacts, `model_version`, and `feature_schema_version`.
- `raw_score` is stored in `detection_data` and must **never** be placed in `findings.confidence_score` unless calibrated to a true probability in `[0, 1]`.

### 10.4 Archive & Decompression Bomb Controls (**PROPOSED** — `NEW-09`)
- Uploaded files and archives are **never executed**.
- Archive inspection must enforce configurable limits in an isolated temporary directory: maximum recursion depth, maximum total uncompressed size, maximum file count per archive, compression ratio threshold (bomb protection), and strict rejection of path-traversal (`../`, absolute paths, symlinks) entries.

### 10.5 URL & Domain Security Module (**PROPOSED** — PRD §11, `NEW-13`)
- Validates URL syntax, extracts domain/IP, checks threat intelligence/reputation, and performs any active fetch/redirect inspection inside a network-isolated environment blocking private IPs, localhost, cloud metadata endpoints (`169.254.169.254`), DNS rebinding, and excessive redirects (SSRF defense).

---

## 11. File Ingestion, Storage, Staging & Batch Processing

### 11.1 V1 File Size Policy (**APPROVED**)
- **Default Maximum Individual File Size:** **100 MB** (`100 * 1024 * 1024` bytes). This is an operational V1 policy, not a permanent architectural limit.
- **Oversized Files:** Rejected explicitly (never silently truncated or marked clean).

### 11.2 Streaming-First & Resumable Chunked Uploads (**APPROVED**)
- **O(1) Memory Hashing:** Compute SHA-256 incrementally using fixed-size buffers (e.g., 64 KB) while streaming directly to disk-backed staging via `StorageInterface` (`storage_path` is server-generated UUID path, never client-supplied).
- **Resumable Chunks:** Tracked in `upload_sessions` and `upload_chunks` with `(session_id, chunk_index)` uniqueness and GiST `no_overlapping_ranges` EXCLUDE constraint. Application code must validate `chunk_offset + chunk_size <= expected_file_size`.
- **Whole-File Verification:** Reassembled/staged file SHA-256 must match `expected_file_hash` before transitioning the job to `ACCEPTED`.

### 11.3 Batch Processing (**APPROVED**)
- **No Hardcoded Batch Ceilings:** No permanent maximum on file count or total batch size (10,000 files is an illustrative stress-test scenario, not a V1 capacity promise).
- Every file in a batch receives its own `job_id`, persistent queue entry, lifecycle, and findings.

---

## 12. Job Lifecycle, Scan Outcome Model & Evidence Contracts

### 12.1 Three Orthogonal Outcome Dimensions (**APPROVED**)
Scan outcomes are modeled as three independent dimensions on `scan_jobs` (legacy `status` column is **DEPRECATED**):

1. **`lifecycle_state`:** `SUBMITTED`, `UPLOADING`, `ACCEPTED`, `QUEUED`, `IN_PROGRESS`, `RETRY_PENDING`, `COMPLETED`, `FAILED`, `CANCELLED`, `DELETED`.
2. **`completeness`:** `COMPLETE`, `PARTIAL`, `UNKNOWN`, `NOT_APPLICABLE`.
3. **`verdict`:** `BENIGN`, `MALICIOUS`, `SUSPICIOUS`, `UNKNOWN`.

**Non-Negotiable Invariants (**APPROVED**):**
- `ACCEPTED` does **not** imply a successful scan.
- `COMPLETED` does **not** automatically imply `BENIGN`.
- `FAILED` does **not** automatically imply `UNKNOWN`: a job can be `lifecycle_state = 'FAILED'`, `completeness = 'PARTIAL'`, and `verdict = 'MALICIOUS'` if confirmed malicious evidence was found before/despite another stage failing (**Issue #4**).
- An incomplete scan (`completeness != 'COMPLETE'`) must **never** receive `verdict = 'BENIGN'`.
- Findings and `scanner_stage_results` history are preserved across retries.
- `completed_at` (**CORRECTED**, **Issue #3**): Has **no** `DEFAULT NOW()`. It is `NULL` on creation and all non-terminal states (`SUBMITTED`..`IN_PROGRESS`, `RETRY_PENDING`), cleared to `NULL` when claimed (`claim_worker_leases()`), and set atomically in the same transaction on terminal transitions (`COMPLETED`, `FAILED`, and future `CANCELLED`).
- `SUSPICIOUS` verdict has **no SQL assignment path** in current `commit_job_results()` (implementation gap pending the future Detection Policy Layer).
- `DELETED` on `scan_jobs` has **no defined transition or `completed_at` rule** (`UNSPECIFIED`; `staging_files.status = 'DELETED'` is defined for file cleanup).

### 12.2 State Transitions & Deferred Issue #2 Topics

```text
SUBMITTED -> UPLOADING -> ACCEPTED -> QUEUED -> IN_PROGRESS
                                                  │      │
                          lease expires           │      │ commit_job_results()
                    ┌─────────────────────────────┘      └────────────────────┐
                    ▼                                                         ▼
         recover_expired_leases()                                  Outcome Evaluation
           ├── retries remain ──► RETRY_PENDING ──(worker claim)──► IN_PROGRESS
           └── retries exhausted ─► FAILED (PARTIAL, UNKNOWN)      ├── COMPLETED (COMPLETE, BENIGN/MALICIOUS)
                                                                   └── FAILED (PARTIAL, MALICIOUS/UNKNOWN)
```

- **Issue #1 (`CORRECTED`):** `RETRY_PENDING` transitions directly to `IN_PROGRESS` when claimed by a worker—never back to `QUEUED`.
- **Cancellation (`DEFERRED`):** `CANCELLED` may occur from `QUEUED`, `IN_PROGRESS`, or `RETRY_PENDING`, and must set `completed_at` atomically when persistence is implemented. No cancellation SQL/API is defined yet.
- **Four Explicitly DEFERRED Issue #2 Sub-Decisions:**
  1. **Retry-Attempt Isolation (`DEFERRED`):** Recommended direction is adding `attempt_id` so stage completeness counts only the current attempt while preserving prior history. Currently, `commit_job_results()` counts all `scanner_stage_results` for `job_id`.
  2. **Required vs. Optional Scanner Stages (`DEFERRED`):** Recommended direction is classifying stages as `REQUIRED` or `OPTIONAL`. Currently, `v_required_stages := 1` is a hardcoded placeholder.
  3. **Cancellation Completeness (`DEFERRED`):** Guidance: pre-scan → `CANCELLED`/`NOT_APPLICABLE`/`UNKNOWN`; mid-scan → `CANCELLED`/`PARTIAL`/`UNKNOWN`; malicious already confirmed → preserve `MALICIOUS`.
  4. **File-Integrity Verification Before `BENIGN` (`DEFERRED`):** Recommended direction is verifying staged file SHA-256 matches `file_hash` before assigning `BENIGN`. Currently unimplemented in `commit_job_results()`.

### 12.3 Detection Evidence Contract — Structure A & Structure B (**APPROVED Issue #6A Rules** + **PROPOSED Envelope**)
- **Structure A (`p_results_data` — `PROPOSED` Envelope / `APPROVED` Timestamp Rule):** Execution-level envelope (`execution_id`, `tenant_id`, `job_id`, `staging_id`, `engine.{name,version,instance_id}`, `stage_order`, `outcome` in `SUCCESS|ERROR|TIMEOUT`, `provenance.{emitted_at,scan_duration_ms,input_hash,config_fingerprint}`, `raw_engine_output` ≤ 10 KB, `findings[]`).
  - (**APPROVED Issue #6A**) `provenance.emitted_at` **must** contain an explicit timezone (`Z` or `±HH:MM`); naive timestamps are rejected; mapped to `findings.discovered_at` in the same transaction with **no `NOW()` fallback**.
  - (**PROPOSED**) `qwen3` is rejected from `engine.name`.
  - (**UNRESOLVED**) `findings` table has no `execution_id` or `stage_order` columns; execution-to-finding traceability requires either storing `execution_id` inside `detection_data` or a future schema change.
- **Structure B (`p_findings` — `APPROVED Issue #6A`):** Must be a JSONB array (`[]` valid; SQL `NULL`, JSON `null`, and non-arrays rejected). Each element requires:
  - `evidence_id` (UUID → `findings.finding_id`)
  - `finding_type` (non-empty string)
  - `severity` (`LOW | MEDIUM | HIGH | CRITICAL` only; no `MALICIOUS` severity)
  - `description` (required non-empty human-readable summary, distinct from `detection_data`)
  - `detection_data` (JSONB object; `{}` when empty)
  - Optional/nullable: `confidence` (numeric in `[0, 1]` only; never uncalibrated `raw_score`/`anomaly_score`), `file_offset` (non-negative BIGINT or null; `0` is valid), `bytes_affected` (non-negative BIGINT or null; `0` is valid).

### 12.4 Duplicate Submissions & Result Cache (**PROPOSED**)
- **Submission Idempotency:** Enforced via `UNIQUE (tenant_id, idempotency_key)` and `INSERT ... ON CONFLICT DO NOTHING`, separate from `request_fingerprint`.
- **Result Cache (`scan_results_cache`):** Keyed on `(file_hash, tenant_id, scan_profile_fingerprint, scanner_engine, scanner_version, signature_version, yara_rule_version, ml_model_version, config_hash)` with `verdict` (`BENIGN | MALICIOUS | SUSPICIOUS | UNKNOWN`).

---

## 13. Database Architecture, Schema & Migration Strategy

### 13.1 Core Extensions & Tenant-Isolated Tables (**APPROVED** / `NOT EXECUTED`)
Prerequisites: `CREATE EXTENSION IF NOT EXISTS btree_gist;`, `CREATE EXTENSION IF NOT EXISTS pgcrypto;`, `CREATE SEQUENCE lease_version_seq START 1;`.

**Eight RLS-Protected Tenant Tables (`FORCE ROW LEVEL SECURITY`):**
1. `scan_jobs` (PK: `job_id`, `UNIQUE (tenant_id, job_id)`)
2. `findings` (`tenant_id` + composite FK `(tenant_id, job_id)` → `scan_jobs`)
3. `scanner_stage_results` (`tenant_id` + composite FK `(tenant_id, job_id)` → `scan_jobs`)
4. `upload_sessions` (`UNIQUE (tenant_id, session_id)`, composite FK `(tenant_id, job_id)` → `scan_jobs`)
5. `upload_chunks` (`tenant_id` + composite FK `(tenant_id, session_id)` → `upload_sessions`, GiST `no_overlapping_ranges`)
6. `staging_files` (PK: `(tenant_id, staging_id)`, composite FK `(tenant_id, job_id)` → `scan_jobs`)
7. `worker_leases` (`tenant_id` + composite FK `(tenant_id, job_id)` → `scan_jobs`, partial unique index `unique_active_lease_idx` on `job_id WHERE lease_status = 'ACTIVE'`)
8. `scan_results_cache` (`tenant_id` FK → `tenants`)

Root/supporting tables: `tenants` (column `name`), `batches` (`tenant_id` + `UNIQUE (tenant_id, batch_id)` — **PROPOSED** for RLS evaluation alongside future tables, distinct from the 8 **APPROVED** RLS tables above). Additional V1 tables required by PRD §15.1 (`users`, `roles`, `api_keys`, `devices`, `investigations`, `reports`, `audit_events`, `model_versions`, `rule_versions`) are **PROPOSED** (`NEW-08`).

### 13.2 Schema Corrections Applied in This Consolidation (**CORRECTED / PROPOSED — `NOT EXECUTED`**)
1. **`staging_files.status` CHECK (`NEW-05`):** Added `'RESTORED'` to `CHECK (status IN ('PENDING', 'UPLOADING', 'SCANNED', 'CLEANED', 'QUARANTINED', 'RESTORED', 'EXPIRED', 'DELETED'))`.
2. **Composite `staging_files` FKs (Issue #20):** Removed invalid single-column `REFERENCES staging_files(staging_id)` on `scanner_stage_results.staging_id`, and corrected `fk_stage_results_staging` and `fk_findings_staging` to use `ON DELETE SET NULL (staging_id)` so `tenant_id` (`NOT NULL`) is not nulled on delete.
3. **Redundant FK Cleanup (Issue #20):** Removed redundant single-column `REFERENCES upload_sessions(session_id)` on `upload_chunks.session_id` in favor of `fk_upload_chunks_tenant_session`.
4. **Indexes (`NEW-07`):** Index `scan_jobs(tenant_id, lifecycle_state)` and partial idempotency index on `lifecycle_state` alongside legacy `status` indexes during deprecation.

### 13.3 Migration Strategy (**CORRECTED / PROPOSED**)
- **Fresh Schema vs. Existing DB (Issue #16):** Fresh installs execute canonical `CREATE TABLE` + `ENABLE/FORCE ROW LEVEL SECURITY` + `CREATE POLICY`. Existing databases must use versioned Alembic migrations that inspect existing columns/constraints first.
- **Safe Backfill Order (Issues #17–#19):**
  1. Run pre-migration orphan and tenant-mismatch checks (`LEFT JOIN scan_jobs j ON ... WHERE j.job_id IS NULL`) before adding columns.
  2. Add nullable `tenant_id`, backfill from parent, verify zero `NULL`s/mismatches.
  3. Add `UNIQUE` constraints and composite FKs.
  4. Apply `NOT NULL` on `tenant_id`, enable `FORCE ROW LEVEL SECURITY`, create policies, and create indexes.
  5. Use Alembic revision tracking or `DO $$ ... IF NOT EXISTS` guards so migrations are idempotent.

---

## 14. PostgreSQL Security, RLS, Roles & PL/pgSQL Functions

### 14.1 Tenant Context & Connection Pooling (**APPROVED**)
- **Exact GUC Name:** `app.current_tenant` (never `app.tenant_id`).
- **Transaction-Local Scope Only:** Every tenant transaction must begin with `SET LOCAL app.current_tenant = '<uuid>'` or `SELECT set_config('app.current_tenant', '<uuid>', true)`. Session-level `SET` is prohibited due to connection-pool leakage.
- **Unset / Empty Context:** Policies use `tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid`, which evaluates to `NULL` (deny all) when unset or empty.

### 14.2 RLS Policies & Role Separation (**APPROVED**)
- All 8 tenant tables use `ENABLE ROW LEVEL SECURITY`, `FORCE ROW LEVEL SECURITY`, and:
  ```sql
  CREATE POLICY tenant_isolation ON <table_name>
      FOR ALL
      USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
      WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
  ```
- **Permissive Policy Rule (Issue #12):** PostgreSQL permissive policies combine with `OR`. Never add a permissive `USING (true)` policy alongside `tenant_isolation`.
- **FORCE RLS Limitation (Issue #10):** `FORCE ROW LEVEL SECURITY` applies to table owners, but **never** blocks superusers or `BYPASSRLS` roles.
- **Role Separation (Issue #15):**
  - `wryaith_app` (`NOLOGIN`) → granted DML privileges; `wryaith_app_user` (`LOGIN`, member of `wryaith_app`, **not** superuser, **not** table owner, **no** `BYPASSRLS`).
  - `wryaith_maint` (`NOLOGIN WITH BYPASSRLS`) → activated explicitly via `SET ROLE wryaith_maint;` by `wryaith_maint_user` only for authorized maintenance.

### 14.3 `commit_job_results()` Audit & Required Fixes (**APPROVED Issue #6A** + **PROPOSED Fixes**)
- **Security Mode (Issue #6A / P-012):** Uses PostgreSQL's default `SECURITY INVOKER` (do not add redundant syntax). Do **not** add `search_path` without schema/role investigation (**DEFERRED**, P-013).
- **Approved Validations Preserved:**
  - Validates Structure A object, `provenance` object, and timezone-aware `provenance.emitted_at` (no `NOW()` fallback).
  - Validates `p_findings` is a JSONB array (`[]` valid; SQL `NULL`, JSON `null`, non-array rejected) and all Structure B fields/ranges.
  - Locks `scan_jobs` (`FOR UPDATE`) requiring `lifecycle_state = 'IN_PROGRESS'`, then validates `v_actual_tenant_id = p_tenant_id` (consistent lock order: `scan_jobs` → `worker_leases`).
  - Locks `worker_leases` (`ACTIVE`), validates `lease_version`, `worker_id`, and `lease_expiry > v_current_time`.
  - Checks `v_has_high_or_critical` before stage-failure checks so `MALICIOUS` is never downgraded on partial/failed scans.
  - Releases lease with `GET DIAGNOSTICS v_affected_rows = ROW_COUNT; IF v_affected_rows != 1 THEN RAISE EXCEPTION`.
- **Mandatory Fixes Identified in Audit (`PROPOSED` — `NEW-03`, `NEW-04`, `NEW-06`):**
  1. Declare `v_current_time` as `timestamptz` (not `timestamp`).
  2. Validate `p_scanner_engine` against approved engines (`clamav`, `yara`, `xgboost`, `lightgbm`, `isolation_forest`; reject `qwen3`).
  3. Validate `p_results_data->>'outcome' IN ('SUCCESS', 'ERROR', 'TIMEOUT')`, map `ERROR`/`TIMEOUT` → `scanner_stage_results.status = 'FAILED'` (fixing the hardcoded `'COMPLETED'` bug), and derive `end_time = v_current_time`, `start_time = v_current_time - (scan_duration_ms || ' milliseconds')::interval`, and `execution_time_ms = scan_duration_ms` from `provenance.scan_duration_ms` instead of hardcoding `60000`.
  4. Add defensive `ROW_COUNT != 1` check on `UPDATE scan_jobs`.

### 14.4 `claim_worker_leases()` & `recover_expired_leases()` Fixes (**PROPOSED**)
- **`claim_worker_leases()` (`NEW-01`):** Remove non-existent `error_message` column from `INSERT INTO worker_leases`; change `v_current_time` to `timestamptz`.
- **`recover_expired_leases()` (`NEW-02`):** Change `RETURN 'Recovered job ...'` to `RETURN NEXT 'Recovered job ...'` (required for `RETURNS SETOF text`); change `v_current_time` to `timestamptz`.

---

## 15. Security Architecture & Threat Model Summary

1. **Tenant Isolation:** Authenticated API/agent identity → transaction-scoped `SET LOCAL app.current_tenant` → `FORCE ROW LEVEL SECURITY` on 8 tables → composite FKs `(tenant_id, job_id)` / `(tenant_id, session_id)` → non-superuser/non-BYPASSRLS `wryaith_app_user`.
2. **File Containment:** Server-generated UUID `storage_path`, O(1) streaming SHA-256, no file execution, archive bomb/traversal limits (`PROPOSED`), isolated scanning containers.
3. **Quarantine Restoration (`PROPOSED`):** Short-lived JWT (5–15 min) with separate `act` (actor) and `tenant_id` claims, `jti` denylist (`jwt_revoked_tokens`), RLS verification, and `staging_files.status = 'RESTORED'`.
4. **AI / MCP Safety:** Qwen3 isolated from shell/filesystem/verdict authority; read-only default MCP tools; strict output schema validation.
5. **Windows Endpoint Boundary:** Non-elevated GUI ↔ `\\.\pipe\wryaith_agent` (ACL + SID + session + path + Authenticode) ↔ `LocalService` agent + CNG machine-protected key.

---

## 16. Testing Strategy & Security Validation (`NOT EXECUTED`)

- **Database / RLS Tests (Issues #21–#25):**
  - Use single outer transaction with `SAVEPOINT` / `ROLLBACK TO SAVEPOINT` (no nested `BEGIN`).
  - Fix §A.8 fixture bugs (`tenants.name` instead of `tenant_name`; supply `NOT NULL` `detection_data` and `discovered_at` on `findings`).
  - Execute as `wryaith_app_user` (verify `rolsuper = false`, `rolbypassrls = false`, not table owner, `has_table_privilege` on all 8 tables).
  - Expand tests beyond `scan_jobs`/`findings` to cover `UPDATE`/`DELETE` and all remaining tenant tables including **`worker_leases` and `scan_results_cache`** (Issue #24 — **PENDING**).
  - Execute against a real **PostgreSQL 16** instance (Issue #25 — **NOT EXECUTED**).
- **Integration & Load Tests (`DEFERRED` / `NOT EXECUTED`):** ClamAV `zINSTREAM` (including 50–100 MB files), worker crash/lease recovery, interrupted chunked uploads, and optional 10,000-file stress test.

---

## 17. Operational, Reliability & Cloud Migration Architecture

- **Health Checks (`APPROVED`):** Liveness, Readiness, Startup with strict `>=` monotonic deadline enforcement.
- **Docker Volume Backup (`PROPOSED`):** Stage → Verify → Restore → Validate pattern for ClamAV/data volumes.
- **Resource Management (`PROVISIONAL`):** Monitor RAM, CPU, disk, active jobs, worker memory, and queue depth. Draft numbers (`MAX_WORKERS = 4`, tenant quota `100`, HTTP 429 at queue `1,000`) are **PROVISIONAL** examples, not fixed production limits.
- **Future Cloud Migration (`APPROVED` Direction):** Swap `StorageInterface` → Cloud Object Storage, `InferenceProvider` → Cloud GPU Qwen3, local PostgreSQL → Managed PostgreSQL 16 with RLS, and introduce Redis/Arq or Kubernetes only when justified by measured load.

---

## 18. Summary of Deferred & Unresolved Decisions

| Item | Status | Notes |
|---|---|---|
| Retry-attempt isolation (`attempt_id`) | **DEFERRED** | Issue #2A / #6A |
| Required vs. optional scanner stages | **DEFERRED** | Issue #2B / #6A (`v_required_stages := 1` is placeholder) |
| Cancellation persistence & completeness | **DEFERRED** | Issue #2C / #3 / #6A |
| Pre-`BENIGN` file-integrity verification | **DEFERRED** | Issue #2D / #8 / #6A |
| `search_path` clause on SQL functions | **DEFERRED** | Issue #6A / P-013 |
| Wryaith Web, Cloud Relay, Redis/Arq, Qwen3 fine-tuning | **DEFERRED** | Scope / Stack decisions |
| `LocalService` vs. USN Journal privilege model | **NEEDS CLARIFICATION** | `NEW-11` |
| PostgreSQL 16 RLS & PL/pgSQL execution | **NOT EXECUTED** | Issues #24–#25 |

