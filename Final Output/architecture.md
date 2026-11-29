# Wryaith — Consolidated System Architecture

**Document Version:** 2.1 (Approved Baseline — Stage 8 Integration)  
**Date:** 29 November 2026  
**Status:** **APPROVED ARCHITECTURE BASELINE — NOT IMPLEMENTED — NOT EXECUTED**  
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
5. **Persistence & Verdict Assignment (`DEC-GAP01` `APPROVED`):** `record_stage_result()` persists each scanner-stage result and finding durably as it completes, and `finalize_job_attempt()` atomically evaluates completeness and verdict and releases the worker lease in PostgreSQL 16.
6. **AI Investigation (Optional / Asynchronous):** Qwen3 8B investigates persisted evidence via MCP tools and emits an **Investigation Result** artifact (§8.3).

### 6.2 Detection Technologies & V1 Policy (`DEC-2B` Profile B `APPROVED`)
- **ClamAV (`APPROVED` — `REQUIRED`):** Signature-based scanning via `clamd` `zINSTREAM` (§10.1).
- **YARA (`APPROVED` — `REQUIRED`):** Pattern/rule matching via `pyYARA` with versioned rule sets (§10.2).
- **XGBoost (`APPROVED` — `OPTIONAL`, enabled and invoked by default when eligible):** Baseline ML classifier using `joblib` artifacts, training/evaluation pipeline (`APPROVED` Stage 7A), versioned feature schemas, and calibrated/raw score separation (§10.3).
- **LightGBM (`DEFERRED`):** Only introduced if benchmarks demonstrate measurable improvement over XGBoost.
- **Isolation Forest (`PROPOSED`):** Future anomaly detection; `anomaly_score` must never be equated to XGBoost `raw_score` or `confidence`.

### 6.3 Detection Policy Layer (**APPROVED FUTURE COMPONENT — NOT IMPLEMENTED**)
Currently, `finalize_job_attempt()` (superseding single-stage `commit_job_results()`) uses a temporary shortcut mapping `HIGH`/`CRITICAL` finding severity to `verdict = 'MALICIOUS'`. The future **Detection Policy Layer** will sit between Evidence Normalization and `finalize_job_attempt()` to apply configurable per-tenant/per-profile rules and populate finding-level `classification`, enabling policy-driven `SUSPICIOUS` (including from elevated XGBoost scores) and `MALICIOUS` determinations.

---

## 7. Wryaith Desktop & Windows Agent Security Architecture

### 7.1 Privilege Separation & Key Isolation (**APPROVED**)
- **GUI (`PySide6`):** Runs as a standard, **non-elevated** user process. Displays device health, alerts, scan history, quarantine management, and settings. Must **never** have direct access to the device private key.
- **Background Agent (`pywin32` / `asyncio`):** Runs independently as a Windows Service. Holds the device private key in **Windows CNG machine-protected storage**.
- **Service Account (`DEC-WIN` `APPROVED` — Option A):** Run as **`LocalService`** (least privilege; avoid `LocalSystem`) with **`ReadDirectoryChangesW`** for V1 watched-directory monitoring; USN Journal integration is **DEFERRED**.
  - **Directory ACLs & Volume Scope:** Installer/onboarding grants `LocalService` explicit `FILE_LIST_DIRECTORY` / `FILE_READ_DATA` read ACLs on watched directories. V1 real-time monitoring is restricted to **local fixed NTFS/ReFS volumes** (no network shares or persistent removable-drive watches).
  - **Reconciliation & Durability Limits:** `ReadDirectoryChangesW` is an in-memory live watcher and cannot guarantee durable detection of every filesystem change (transient files created and deleted while offline or during an overflow are not captured). The agent must run **startup reconciliation** on service start and **overflow recovery** whenever `lpBytesReturned == 0` / `ERROR_NOTIFY_ENUM_DIR` occurs.
  - **Async I/O Cancellation (`CancelIoEx`):** Handle both normal I/O completion and `ERROR_OPERATION_ABORTED`. `CancelIoEx` returning `ERROR_NOT_FOUND` does **not** establish operation completion; never free `OVERLAPPED` structures or notification buffers until completion is established via `GetOverlappedResult` / IOCP. Keep the PySide6 GUI responsive while the service handles cancellation asynchronously.
  - **Error Classification:** Distinguish folder deletion, revoked permissions, temporary access failures, and invalid handles; **temporary access failures must not automatically permanently remove a watch**.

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

### 10.1 ClamAV Integration (`DEC-CLAM` `APPROVED` Option A — `NOT EXECUTED`)
- **Container & Endpoint:** `clamav/clamav:1.5` (image digest pinning deferred to hardening) listening on `127.0.0.1:3310` (localhost only).
- **Protocol:** `zINSTREAM\0` followed by `<4-byte big-endian length><chunk>` (e.g., 256 KB chunks), terminated by `<00 00 00 00>`.
- **Size & Archive Configuration (`M` = binary MiB):**
  - `StreamMaxLength 105M` (**`APPROVED`**, supports the full `100 MiB` V1 individual-file policy; `zINSTREAM` chunking does **not** reset cumulative stream size).
  - `MaxFileSize 105M` (**`APPROVED`**).
  - `AlertExceedsMax yes` (**`APPROVED`** — mandatory so truncated/limit-exceeded archives emit `Heuristics.Limits.Exceeded FOUND` instead of silently returning `OK`).
  - **Provisional Benchmark-Dependent Settings:** `MaxScanSize 400M` (initial provisional value), `MaxRecursion 16`, `MaxFiles 10000`, `MaxThreads 10`, `MaxQueue 50` (subject to live ClamAV 1.5 validation and archive/archive-bomb benchmarking; no rough disk estimate is treated as a verified requirement).
- **Response Handling (`APPROVED`):** Use a monotonic deadline (`time.monotonic() + RESPONSE_TIMEOUT`) checked with `>=`; use `select`/`poll` before `recv`; enforce a **1 MB** response cap; close immediately on oversized/malformed/timed-out responses without draining.
- **Outcome Invariant:** `Heuristics.Limits.Exceeded FOUND`, `INSTREAM size limit exceeded`, stream-limit errors, socket failures, timeouts, malformed responses, and oversized responses **must never** result in `BENIGN` (map to `outcome = 'ERROR'`/`'TIMEOUT'` → `scanner_stage_results.status = 'FAILED'`).

### 10.2 YARA Integration & Integrity (`DEC-2D` `APPROVED` Option A)
- Executed via `pyYARA` (`yara-python`) with versioned rule sets and configurable timeouts/memory limits. Errors or timeouts yield `ERROR`/`TIMEOUT`, never `BENIGN`.
- **Small-File vs. Large-File Scanning:**
  - Small files (below a configurable, benchmark-dependent threshold—not a permanent constant) may use `Rules.match(data=...)`, hashing and scanning the exact same in-memory bytes.
  - Large files (up to `100 MiB`) may use a trusted, read-only staging path and `Rules.match(filepath=...)`, with bounded concurrency and RAM budgets if `data=` is used for large files.
  - **Explicit Limitation:** Path-based `Rules.match(filepath=...)` carries a residual TOCTOU risk because `libyara` opens the path itself; pre-scan and post-scan hashing are **not** mathematical proof that `libyara` scanned the exact hashed bytes, and software checks cannot protect against a compromised host OS or privileged attacker.

### 10.3 Machine Learning Integration — XGBoost (`DEC-XGB` & `DEC-2B` Profile B `APPROVED`)
- **V1 Direction (`APPROVED`):** XGBoost model training, training/evaluation pipeline development, and V1 integration are **`APPROVED`**. Under **Profile B**, XGBoost is **`OPTIONAL`** (enabled and invoked by default when eligible; its failure does not block `COMPLETE`/`BENIGN`). Do **not** promote Profile B to Profile A automatically.
- **Data & Evaluation Requirements (`APPROVED` Principles / `DEC-XGB-THRESH` `DEFERRED`):**
  - Document dataset provenance and label quality; enforce zero-overlap train/validation/test separation.
  - Measure precision, recall, false-positive rate (FPR), and false-negative rate (FNR) separately; exact numeric acceptance thresholds remain **`DEFERRED`** until held-out evaluation.
- **Versioning, Inference & Score Separation:**
  - Record `model_version` and `feature_schema_version` for every inference; reject incompatible feature schemas rather than running invalid inference.
  - Manage `joblib` artifacts via `model_versions` with atomic activation and rollback, within configured CPU, RAM, and latency budgets.
  - Preserve `raw_score` in `detection_data`; never treat uncalibrated raw scores as calibrated `confidence`; model predictions alone do **not** establish confirmed `MALICIOUS` (elevated scores may contribute to `SUSPICIOUS` via the future Detection Policy Layer).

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
- `SUSPICIOUS` verdict has **no SQL assignment path** in current `finalize_job_attempt()` / legacy `commit_job_results()` (implementation gap pending the future Detection Policy Layer).
- `DELETED` on `scan_jobs` has **no defined transition or `completed_at` rule** (`UNSPECIFIED`; `staging_files.status = 'DELETED'` is defined for file cleanup).

### 12.2 State Transitions & Approved Issue #2 Resolutions (`DEC-2A..2D`, `DEC-GAP01` `APPROVED`)

```text
SUBMITTED -> UPLOADING -> ACCEPTED -> QUEUED -> IN_PROGRESS (Attempt N)
                                                  │      │
                          lease expires           │      │ record_stage_result() [per stage]
                    ┌─────────────────────────────┘      │   └─► finalize_job_attempt()
                    ▼                                    ▼
         recover_expired_leases()                  Outcome Evaluation
           ├─ closes attempt as ABANDONED            ├── COMPLETED (COMPLETE, BENIGN/MALICIOUS)
           ├─ retries remain ──► RETRY_PENDING       └── FAILED (PARTIAL, MALICIOUS/UNKNOWN)
           │      └─(worker claim: new attempt_id)─► IN_PROGRESS (Attempt N+1)
           └─ retries exhausted ─► FAILED (PARTIAL, UNKNOWN/MALICIOUS)
```

- **Issue #1 (`CORRECTED`):** `RETRY_PENDING` transitions directly to `IN_PROGRESS` when claimed by a worker—never back to `QUEUED`.
- **Issue #2A — Independent Scan Attempts (`DEC-2A` `APPROVED` Option A):**
  - `attempt_id UUID` is independent of `worker_leases.lease_id` (`scan_jobs 1:N scan_attempts 1:N worker_leases`).
  - Each retry creates a **new** `attempt_id` (never reused across retries); `recover_expired_leases()` closes abandoned attempts (`status = 'ABANDONED'`, `ended_at = v_current_time`) and never overwrites finalized or terminal attempts.
  - Historical `scanner_stage_results` and `findings` are preserved across retries; workers generate fresh `evidence_id` UUIDs for distinct findings from separate executions.
  - `completeness` is computed strictly over the current `attempt_id`, while confirmed `MALICIOUS` evidence is preserved across **all** attempts.
- **Issue #2B — Required vs. Optional Stages (`DEC-2B` `APPROVED` Profile B):**
  - `REQUIRED`: `ClamAV`, `YARA` — failure, timeout, or unavailability forces `completeness = 'PARTIAL'` and blocks `BENIGN`.
  - `OPTIONAL`: `XGBoost` — enabled and invoked by default when eligible; its failure does not invalidate `COMPLETE` if all `REQUIRED` stages succeed.
  - `DISABLED`: Deliberately skipped under the applicable profile.
  - Each job snapshots its versioned `stage_policy` at `ACCEPTED` so retries retain the original policy. Profile B is **not** automatically promoted to Profile A.
- **Issue #2C — Transactional Cancellation (`DEC-2C` `APPROVED` Option A):**
  - `cancel_scan_job()` uses the global lock order `scan_jobs → upload_sessions → scan_attempts → worker_leases`.
  - In `SUBMITTED`/`UPLOADING`: sets `scan_jobs.lifecycle_state = 'CANCELLED'` and `upload_sessions.status = 'CANCELLED'` (`NOT_APPLICABLE`, `UNKNOWN`, `completed_at = v_current_time`); upload completion checks both `upload_sessions` and parent `scan_jobs` state, and chunk handlers reject inactive/cancelled sessions.
  - In `ACCEPTED`/`QUEUED`: sets `CANCELLED`, `NOT_APPLICABLE`, `UNKNOWN`, `completed_at = v_current_time`.
  - In `IN_PROGRESS`/`RETRY_PENDING`: sets `CANCELLED`, `PARTIAL`, preserves `MALICIOUS` if confirmed findings exist (else `UNKNOWN`), marks active attempt `CANCELLED` and active lease `RECLAIMED`, and sets `completed_at = v_current_time`.
  - Never overwrites terminal states or an existing `completed_at`.
  - Because DB cancellation alone does not stop an OS scanner process, workers use cooperative cancellation signaling and process-stop confirmation; staging files are never cleaned while workers hold handles, and `MALICIOUS` quarantine files/investigation references are preserved.
- **Issue #2D — Pre-`BENIGN` File-Integrity Verification (`DEC-2D` `APPROVED` Option A):**
  - Requires trusted read-only staging, restrictive ACLs, stable file identity checks, simultaneous hashing during `zINSTREAM`/small-file `data=` scanning, pre/post checks for large-file `filepath=` YARA scanning (with explicit residual TOCTOU caveat), SQL verification that all `REQUIRED` stages report `provenance.input_hash == scan_jobs.file_hash`, and verified `outcome = 'SUCCESS'`.
  - Software integrity checks do not protect against a compromised host OS or privileged attacker.

### 12.3 Detection Evidence Contract — Structure A & Structure B (**APPROVED Issue #6A Rules** + **PROPOSED Envelope**)
- **Structure A (`p_results_data` — `PROPOSED` Envelope / `APPROVED` Timestamp Rule):** Execution-level envelope (`execution_id`, `tenant_id`, `job_id`, `staging_id`, `engine.{name,version,instance_id}`, `stage_order`, `outcome` in `SUCCESS|ERROR|TIMEOUT`, `provenance.{emitted_at,scan_duration_ms,input_hash,config_fingerprint}`, `raw_engine_output` ≤ 10 KB, `findings[]`).
  - (**APPROVED Issue #6A**) `provenance.emitted_at` **must** contain an explicit timezone (`Z` or `±HH:MM`); naive timestamps are rejected; mapped to `findings.discovered_at` in the same transaction with **no `NOW()` fallback**.
  - (**PROPOSED**) `qwen3` is rejected from `engine.name`.
  - (**UNRESOLVED**) `findings` table has no `execution_id` or `stage_order` columns; execution-to-finding traceability requires either storing `execution_id` inside `detection_data` or a future schema change.
- **Structure B (`p_findings` — `APPROVED Issue #6A`):** Must be a JSONB array (`[]` valid; SQL `NULL`, JSON `null`, and non-arrays rejected). Each element is persisted by `record_stage_result()` (superseding single-stage `commit_job_results()`) and requires:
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

**RLS-Protected Tenant Tables (`FORCE ROW LEVEL SECURITY`):**
1. `scan_jobs` (PK: `job_id`, `UNIQUE (tenant_id, job_id)`; snapshots `stage_policy` at `ACCEPTED`)
2. `scan_attempts` (`DEC-2A` `APPROVED`: PK `attempt_id`, `tenant_id` + composite FK `(tenant_id, job_id)` → `scan_jobs`, `attempt_number`, `status` in `IN_PROGRESS|COMPLETED|FAILED|ABANDONED|CANCELLED`, `started_at`, `ended_at` — subject to `FORCE RLS` + `tenant_isolation` policy)
3. `findings` (`tenant_id` + `attempt_id` FK → `scan_attempts` + composite FK `(tenant_id, job_id)` → `scan_jobs`)
4. `scanner_stage_results` (`tenant_id` + `attempt_id` FK → `scan_attempts` + composite FK `(tenant_id, job_id)` → `scan_jobs`, `UNIQUE (attempt_id, scanner_engine, stage_order)`)
5. `upload_sessions` (`UNIQUE (tenant_id, session_id)`, composite FK `(tenant_id, job_id)` → `scan_jobs`)
6. `upload_chunks` (`tenant_id` + composite FK `(tenant_id, session_id)` → `upload_sessions`, GiST `no_overlapping_ranges`)
7. `staging_files` (PK: `(tenant_id, staging_id)`, composite FK `(tenant_id, job_id)` → `scan_jobs`)
8. `worker_leases` (`tenant_id` + `attempt_id` FK → `scan_attempts` + composite FK `(tenant_id, job_id)` → `scan_jobs`, partial unique index `unique_active_lease_idx` on `job_id WHERE lease_status = 'ACTIVE'`)
9. `scan_results_cache` (`tenant_id` FK → `tenants`)

Root/supporting tables: `tenants` (column `name`), `batches` (`tenant_id` + `UNIQUE (tenant_id, batch_id)` — **PROPOSED** for RLS evaluation alongside future tables, distinct from the original 8 **APPROVED** RLS tables + `scan_attempts`). Additional V1 tables required by PRD §15.1 (`users`, `roles`, `api_keys`, `devices`, `investigations`, `reports`, `audit_events`, `model_versions`, `rule_versions`) are **PROPOSED** (`NEW-08`), with `model_versions` required for XGBoost V1 lifecycle (`DEC-XGB`).

### 13.2 Schema Corrections Applied in This Consolidation (**CORRECTED / `APPROVED` Additions — `NOT EXECUTED`**)
1. **`staging_files.status` CHECK (`NEW-05`):** Added `'RESTORED'` to `CHECK (status IN ('PENDING', 'UPLOADING', 'SCANNED', 'CLEANED', 'QUARANTINED', 'RESTORED', 'EXPIRED', 'DELETED'))`.
2. **Composite `staging_files` FKs (Issue #20):** Removed invalid single-column `REFERENCES staging_files(staging_id)` on `scanner_stage_results.staging_id`, and corrected `fk_stage_results_staging` and `fk_findings_staging` to use `ON DELETE SET NULL (staging_id)` so `tenant_id` (`NOT NULL`) is not nulled on delete.
3. **Redundant FK Cleanup (Issue #20):** Removed redundant single-column `REFERENCES upload_sessions(session_id)` on `upload_chunks.session_id` in favor of `fk_upload_chunks_tenant_session`.
4. **Indexes (`NEW-07`):** Index `scan_jobs(tenant_id, lifecycle_state)` and partial idempotency index on `lifecycle_state` alongside legacy `status` indexes during deprecation.
5. **Attempt & Stage-Policy Columns (`DEC-2A`, `DEC-2B` `APPROVED`):** Added `scan_attempts` table, `attempt_id` FKs on `worker_leases`/`scanner_stage_results`/`findings`, `stage_policy JSONB` on `scan_jobs`, `UNIQUE (attempt_id, scanner_engine, stage_order)`, and extended `scanner_stage_results.status` CHECK to include `'SKIPPED'`, `'UNAVAILABLE'`, and `'TIMED_OUT'`.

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
- All 9 RLS-protected tenant tables (the original 8 tables plus `scan_attempts`) use `ENABLE ROW LEVEL SECURITY`, `FORCE ROW LEVEL SECURITY`, and:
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

### 14.3 Multi-Stage Persistence: `record_stage_result()` & `finalize_job_attempt()` (`DEC-GAP01` `APPROVED` Option 2 — Supersedes Single-Stage `commit_job_results()`)
- **Legacy Note:** Single-stage `commit_job_results()` from prior drafts is **SUPERSEDED** as the primary V1 persistence mechanism because it released `worker_leases` after Stage 1 whenever `v_required_stages > 1`. All approved **Issue #6A** rules are preserved inside `record_stage_result()` and `finalize_job_attempt()`.
- **Security Mode (Issue #6A / P-012):** Default `SECURITY INVOKER` (do not add redundant syntax). Do **not** add `search_path` without schema/role investigation (**`DEC-P013` `DEFERRED`**).
- **Global Lock Order (`DEC-2C` `APPROVED`):** Every function modifying multiple related records (`claim_worker_leases()`, `recover_expired_leases()`, `record_stage_result()`, `finalize_job_attempt()`, `cancel_scan_job()`, and upload completion) **must** acquire row locks in the partial order: `scan_jobs → upload_sessions → scan_attempts → worker_leases` (skipping tables not touched by that operation), and recheck lease state and expiry *after* acquiring locks.
- **`record_stage_result()` (`DEC-GAP01` + Issue #6A):**
  - Validates Structure A object, `provenance` object, timezone-aware `provenance.emitted_at` (no `NOW()` fallback), `p_scanner_engine` allowlist (`clamav`, `yara`, `xgboost`, `lightgbm`, `isolation_forest`; reject `qwen3`), `p_results_data->>'outcome' IN ('SUCCESS', 'ERROR', 'TIMEOUT')`, `p_findings` JSONB array (`[]` valid; SQL `NULL`, JSON `null`, non-array rejected), and all Structure B fields/ranges.
  - Locks `scan_jobs` (`IN_PROGRESS`, `v_actual_tenant_id = p_tenant_id`) → `scan_attempts` (`p_attempt_id`, `status = 'IN_PROGRESS'`) → `worker_leases` (`ACTIVE`, `lease_version`, `worker_id`, `attempt_id = p_attempt_id`, `lease_expiry > v_current_time`).
  - Persists one `scanner_stage_results` row (`ERROR`/`TIMEOUT` → `'FAILED'`/`'TIMED_OUT'`, `SUCCESS` → `'COMPLETED'`; derives `end_time = v_current_time`, `start_time = v_current_time - (scan_duration_ms || ' milliseconds')::interval`, `execution_time_ms = scan_duration_ms`) and `findings` rows (`emitted_at` → `discovered_at`, fresh `evidence_id` per attempt) durably **before** the next stage begins, enforcing idempotency via `UNIQUE (attempt_id, scanner_engine, stage_order)`. Does **not** release the lease or finalize `scan_jobs`.
- **`finalize_job_attempt()` (`DEC-GAP01` + Issue #6A + `DEC-2B`/`DEC-2D`):**
  - Locks `scan_jobs` → `scan_attempts` → `worker_leases` using the same ownership/fencing checks (rejecting inactive, abandoned, or stale attempts).
  - Checks `v_has_high_or_critical` across **all** attempts for `job_id` so confirmed `MALICIOUS` evidence is never lost on retry or stage failure.
  - Evaluates `completeness` strictly over the current `attempt_id` against `scan_jobs.stage_policy` (Profile B: `ClamAV` + `YARA` `REQUIRED`; `XGBoost` `OPTIONAL`) and verifies `provenance.input_hash == scan_jobs.file_hash` + `outcome = 'SUCCESS'` for all `REQUIRED` stages before `BENIGN`.
  - Updates `scan_attempts` (`COMPLETED`/`FAILED`), updates `scan_jobs` (`COMPLETED`/`FAILED`, `completed_at = v_current_time`, asserting `ROW_COUNT = 1`), and releases the lease (`GET DIAGNOSTICS v_affected_rows = ROW_COUNT; IF v_affected_rows != 1 THEN RAISE EXCEPTION`).

### 14.4 `claim_worker_leases()`, `recover_expired_leases()` & `cancel_scan_job()` (`APPROVED` / `NEW-01`–`04` Fixes)
- **`claim_worker_leases()`:** Remove non-existent `error_message` column (`NEW-01`); use `timestamptz` (`NEW-04`); create a **new** `scan_attempts` row (`attempt_number = retry_count + 1`, never reusing an old `attempt_id`) and link `worker_leases.attempt_id` (`DEC-2A`).
- **`recover_expired_leases()`:** Use `RETURN NEXT` (`NEW-02`) and `timestamptz` (`NEW-04`); lock `scan_jobs → scan_attempts → worker_leases`; mark lease `RECLAIMED`, close abandoned attempt (`status = 'ABANDONED'`, `ended_at = v_current_time`, never overwriting finalized/terminal attempts), preserve findings/stage history, and transition `scan_jobs` to `RETRY_PENDING` or `FAILED` (`DEC-2A`).
- **`cancel_scan_job()`:** Follows global lock order `scan_jobs → upload_sessions → scan_attempts → worker_leases` per §12.2 (`DEC-2C`).

---

## 15. Security Architecture & Threat Model Summary

1. **Tenant Isolation:** Authenticated API/agent identity → transaction-scoped `SET LOCAL app.current_tenant` → `FORCE ROW LEVEL SECURITY` on all 9 tenant tables (original 8 + `scan_attempts`) → composite FKs `(tenant_id, job_id)` / `(tenant_id, session_id)` → non-superuser/non-BYPASSRLS `wryaith_app_user`.
2. **File Containment:** Server-generated UUID `storage_path`, O(1) streaming SHA-256, no file execution, archive bomb/traversal limits (`PROPOSED`), isolated scanning containers.
3. **Quarantine Restoration (`PROPOSED`):** Short-lived JWT (5–15 min) with separate `act` (actor) and `tenant_id` claims, `jti` denylist (`jwt_revoked_tokens`), RLS verification, and `staging_files.status = 'RESTORED'`.
4. **AI / MCP Safety:** Qwen3 isolated from shell/filesystem/verdict authority; read-only default MCP tools; strict output schema validation.
5. **Windows Endpoint Boundary:** Non-elevated GUI ↔ `\\.\pipe\wryaith_agent` (ACL + SID + session + path + Authenticode) ↔ `LocalService` agent + CNG machine-protected key.

---

## 16. Testing Strategy & Pre-Production Validation Gate (`DEC-PGSQL` `APPROVED` Gate — `NOT EXECUTED`)

- **Mandatory Pre-Production Gate (`DEC-PGSQL` `APPROVED` — `NOT EXECUTED`):**
  - **PostgreSQL 16 (`PG-01..11`):** Execute all DDL, RLS (`SELECT`/`INSERT`/`UPDATE`/`DELETE` + `FORCE RLS` + `SET LOCAL app.current_tenant` across all tenant tables including `scan_attempts`, `worker_leases`, `scan_results_cache`), role/privilege checks (`wryaith_app_user` `NOSUPERUSER`/`NOBYPASSRLS`/non-owner + `SET ROLE wryaith_maint`), Issue #6A contracts, multi-stage `record_stage_result()` + `finalize_job_attempt()`, `recover_expired_leases()`, and `cancel_scan_job()` race tests on an isolated PostgreSQL 16 instance (`NOT EXECUTED`).
  - **Live ClamAV 1.5 (`NOT EXECUTED`):** Test `zINSTREAM` 100 MiB boundary, `AlertExceedsMax yes` (`Heuristics.Limits.Exceeded`), archive/archive-bomb limits, and timeout/socket drop handling.
  - **Windows 11 `LocalService` (`NOT EXECUTED`):** Test `ReadDirectoryChangesW` directory ACLs, startup/overflow reconciliation, `CancelIoEx` async shutdown, CNG key isolation, and `\\.\pipe\wryaith_agent` peer validation.
  - **XGBoost (`NOT EXECUTED`):** Validate zero-overlap train/val/test split, precision/recall/FPR/FNR evaluation, `feature_schema_version` rejection, and `model_versions` rollback/latency benchmarks.
- **Database Test Hygiene (Issues #21–#23):** Use single outer transaction with `SAVEPOINT` / `ROLLBACK TO SAVEPOINT` (no nested `BEGIN`), fix §A.8 fixtures (`tenants.name`, `detection_data`, `discovered_at`), and verify `rolsuper = false`, `rolbypassrls = false`, non-owner, and `has_table_privilege` on all tenant tables.

---

## 17. Operational, Reliability & Cloud Migration Architecture

- **Health Checks (`APPROVED`):** Liveness, Readiness, Startup with strict `>=` monotonic deadline enforcement.
- **Docker Volume Backup (`PROPOSED`):** Stage → Verify → Restore → Validate pattern for ClamAV/data volumes.
- **Resource Management (`PROVISIONAL`):** Monitor RAM, CPU, disk, active jobs, worker memory, and queue depth. Draft numbers (`MAX_WORKERS = 4`, tenant quota `100`, HTTP 429 at queue `1,000`) are **PROVISIONAL** examples, not fixed production limits.
- **Future Cloud Migration (`APPROVED` Direction):** Swap `StorageInterface` → Cloud Object Storage, `InferenceProvider` → Cloud GPU Qwen3, local PostgreSQL → Managed PostgreSQL 16 with RLS, and introduce Redis/Arq or Kubernetes only when justified by measured load.

---

## 18. Summary of Deferred Decisions & Unexecuted Validation

| Item | Status | Notes |
|---|---|---|
| `DEC-XGB-THRESH`: Exact XGBoost dataset selection & numeric P/R/FPR/FNR acceptance thresholds | **DEFERRED** | Deferred until held-out evaluation & ROC/PR trade-off analysis; provenance, zero-overlap split & separate metrics are required. |
| `DEC-P013`: `search_path` clause on SQL functions | **DEFERRED** | Issue #6A / P-013 — pending live PostgreSQL 16 extension-schema & object-resolution inspection. |
| Wryaith Web, Cloud Relay, Redis/Arq, LightGBM, Qwen3 fine-tuning, USN Journal | **DEFERRED** | Scope / Stack decisions. |
| `DEC-PGSQL`: PostgreSQL 16 (`PG-01..11`), ClamAV 1.5, Win11 `LocalService`, XGBoost benchmarks | **NOT EXECUTED** | Mandatory pre-production validation gate (`APPROVED` as gate, `NOT EXECUTED`). |

