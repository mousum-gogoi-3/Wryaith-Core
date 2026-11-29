# Wryaith --- Consolidated Project Memory

**Prepared:** 29 November 2026\
**Purpose:** Preserve the project context, goals, decisions, technical
direction, incidents, and working preferences available from prior
Wryaith conversations.

> This is a consolidated memory record, not a claim that the described
> system has been built. Design decisions, prior proposals, and
> implementation evidence are deliberately distinguished.

## 1. Project identity and vision

-   **Project name:** Wryaith.
-   Earlier names/ideas included Sentinel AI and DevSentinel.
-   **Goal:** Build an industry-quality AI cybersecurity platform with
    shared security intelligence and detection capabilities.
-   The platform should support endpoint protection and
    developer/application security, not merely file scanning.
-   The architecture should start local-first and free-first, while
    remaining modular enough to move selected components to cloud
    infrastructure later.
-   The user wants a serious, technically sound product rather than a
    superficial demo.

## 2. Product vision and scope history

### Current working scope recorded in the latest project memory

1.  **Wryaith Desktop**
    -   Windows desktop application and local agent.
    -   Personal PC protection.
    -   Real-time local detection and alerts.
    -   Scanning, evidence collection, and investigation capabilities.
    -   GUI should be separate from the privileged agent/service.
2.  **Wryaith SDK/API**
    -   Developer integration to protect websites, APIs, backends, and
        other software systems.
    -   Should support application/server security rather than only file
        scanning.
    -   Exact coverage depends on what the SDK instruments and what
        additional host/network agents are installed.
3.  **Wryaith Web**
    -   Web was included in earlier discussions.
    -   Earlier recorded preference: only Web should be public; Desktop
        and SDK initially local/private.
    -   Earlier product-boundary discussion: Web handles file/message
        scanning and tasks; Desktop handles real-time endpoint
        detection; SDK is a separate product.
    -   Later working direction removed Web from the current build scope
        and deferred it for future integration without requiring a
        redesign.
    -   Treat Web as deferred unless the user explicitly changes the
        current scope.

### Important coverage distinction

Earlier discussion noted that full system coverage may require the SDK
plus a local security agent. An SDK alone cannot automatically observe
every host-level process, file, or network event. Architecture and
marketing language must not overstate coverage.

## 3. Development principles and constraints

-   Build locally first.
-   Free-first; avoid paid hosted APIs initially.
-   **Qwen3 only** as the selected LLM family; the user explicitly
    decided not to use Hermes.
-   Fine-tune Qwen3 later; this is a future goal, not a completed task.
-   Keep the architecture modular and cloud-movable.
-   Start with a modular monolith rather than premature microservices.
-   Design the architecture first, then implement.
-   Keep plan, documentation, code, tests, and verified runtime behavior
    distinct.
-   The user wants beginner-friendly explanations without unnecessary
    buzzwords.
-   Do not rush decisions or write prompts before the user has finished
    explaining their plan.

## 4. Architecture and technology direction previously recorded

These were the agreed or strongly established stack choices in the prior
architecture draft. A fresh architecture review may confirm or revise
them; do not assume every item is implemented.

### Backend and data

-   Python 3.12+
-   FastAPI
-   Pydantic v2
-   Uvicorn
-   PostgreSQL 16
-   PostgreSQL RLS and JSONB
-   SQLAlchemy
-   Alembic
-   Local filesystem initially behind a `StorageInterface`
-   In-process rate limiting and job runner initially
-   Redis/Arq deferred until scale or measured need justifies them

### AI and detection

-   Qwen3 8B through Ollama locally at first
-   Future cloud GPU inference through an `InferenceProvider`
    abstraction
-   No Hermes
-   Qwen3 fine-tuning later
-   XGBoost baseline
-   joblib model persistence and model version tracking
-   LightGBM deferred unless justified
-   YARA through pyYARA
-   ClamAV through clamd

### Desktop and Windows agent

-   PySide6 GUI
-   Windows asyncio agent
-   Windows service through pywin32
-   Named pipe: `\\.\pipe\wryaith_agent`
-   GUI should run normally, without elevation.
-   Agent/service holds device private key; GUI must not have direct key
    access.
-   Prefer LocalService for the service; use LocalSystem only if
    required and justified.
-   Windows CNG machine-protected key storage.
-   Named-pipe controls include ACLs, SID/session/process path, and
    Authenticode verification.
-   Challenge-response was not selected in the recorded design.

### SDK and packaging

-   Python SDK
-   `httpx`
-   Pydantic contracts mirrored with the backend
-   PyInstaller for Windows packaging

### Local infrastructure

-   Docker Compose for PostgreSQL and ClamAV.
-   No React/Node frontend in the current Desktop + SDK build scope.
-   Web integration is deferred.

## 5. ClamAV integration details from the prior draft

Recorded values and design notes: - Docker image: `clamav/clamav:1.5` -
Host connection: `127.0.0.1:3310` - Protocol: `zINSTREAM` with NUL
framing - `StreamMaxLength`: 50M, provisional - `MaxThreads`: 10 -
`MaxQueue`: 50 - Response limit: 1 MB - Strict deadline check uses
`>=` - INSTREAM chunk size: 256 KB - Image digest pinning was deferred
to a later hardening step. - A volume copy-up / Stage-Verify-Restore
backup pattern appeared in the draft.

These values are provisional design notes, not proof of a tested
integration. In particular, the 50M stream limit needs reconciliation
with the 100 MB application-level individual-file policy.

## 6. File scanning, batch, and resource requirements

-   V1 default maximum **individual file size**: 100 MB.
-   This is an operational policy, not a permanent architecture limit.
-   There is no permanent arbitrary file-count or total-batch-size
    ceiling.
-   10,000 files was an example workload, not a V1 target workload or
    fixed acceptance promise.
-   Future support for larger files and constrained-resource scanning is
    desirable.
-   SHA-256 hashing should be streamed with O(1) memory.
-   Earlier design notes included duplicate-hash handling, resumable
    chunks, upload sessions, staging files, worker leases, retries, and
    resource-aware scheduling.
-   Resource management concepts included RAM, CPU, disk, active jobs,
    worker memory, timeouts, and upload bandwidth.
-   Earlier numeric examples such as 4 workers, tenant quota 100, and
    HTTP 429 above queue size 1,000 were draft examples, not approved
    fixed values.
-   A job being `ACCEPTED` is not the same as a successful scan.

## 7. Security architecture decisions

### Device and Windows trust boundary

-   Device agent holds the private key.
-   GUI does not access the private key.
-   Local development self-signed CA validity: 5 years.
-   Production device certificate validity: 365 days.
-   Production cloud KMS/HSM is a future direction.
-   Windows CNG machine-protected key.
-   GUI is non-elevated.
-   Service should use LocalService where possible.
-   Named pipe: `\\.\pipe\wryaith_agent`.
-   Named-pipe security includes ACLs, SID/session/process path, and
    Authenticode verification.
-   No challenge-response in the approved recorded approach.
-   Cloud CA and mTLS are future work; no web relay was in current
    scope.

### Database tenant isolation

-   Tenant RLS uses the exact transaction-scoped PostgreSQL setting
    `app.current_tenant`.
-   Do not substitute `app.tenant_id`.
-   Use transaction-local context; the recorded implementation direction
    uses `SET LOCAL app.current_tenant`.
-   FORCE ROW LEVEL SECURITY applies to eight tenant tables:
    1.  `scan_jobs`
    2.  `findings`
    3.  `scanner_stage_results`
    4.  `upload_sessions`
    5.  `upload_chunks`
    6.  `staging_files`
    7.  `worker_leases`
    8.  `scan_results_cache`
-   Runtime app role must not be superuser, table owner, or have
    `BYPASSRLS`.
-   A separate privileged maintenance role may have `BYPASSRLS`,
    activated explicitly using `SET ROLE wryaith_maint`.
-   Tenant-aware composite foreign key:
    `(tenant_id, job_id) → scan_jobs(tenant_id, job_id)`.
-   Keep `job_id` as primary key and retain `UNIQUE(tenant_id, job_id)`
    for the composite reference.

## 8. Approved Issue #6A decisions

These are approved **design/documentation decisions** from the project
discussions. They are not proof of runtime SQL, migrations, or tests.

### 8.1 `commit_job_results()` lifecycle and transaction behavior

-   The function must require lifecycle state `IN_PROGRESS` before
    accepting scanner results.
-   `p_results_data` contains the complete Structure A execution
    envelope.
-   `p_findings` contains normalized Structure B finding records.
-   Lease release must affect exactly one row; otherwise raise an
    exception and roll back.
-   PostgreSQL defaults functions to `SECURITY INVOKER` when no security
    mode is specified. Explicitly adding `SECURITY INVOKER` is
    unnecessary; keep the declaration unchanged.
-   Do not add a `search_path` clause until schema, role privileges, and
    object resolution have been investigated.
-   Function behavior and runtime role restrictions still need actual
    database verification.

### 8.2 Structure A timestamp

-   `Structure A.provenance.emitted_at` must include an explicit
    timezone.
-   Accepted timezone forms include `Z` or a numeric UTC offset such as
    `+05:30`.
-   Naive timestamps must be rejected.
-   `commit_job_results()` extracts `provenance.emitted_at` from
    `p_results_data`.
-   It maps the value to `findings.discovered_at` in the same
    transaction.
-   Missing or invalid timestamp must fail the transaction.
-   No fallback to `NOW()` or current time is allowed.
-   The user had manually added and verified the timestamp variable,
    Structure A shape validation, extraction, and
    `findings.discovered_at` mapping in `docs/architecture.md` at one
    point. The later architecture overwrite means the current canonical
    document still needs source-of-truth reconciliation.

### 8.3 Structure B canonical fields and semantics

Required: - `evidence_id` - `finding_type` - `severity` -
`description` - `detection_data`

Optional/nullable: - `confidence` - `file_offset` - `bytes_affected`

Rules: - `evidence_id` maps to `findings.finding_id`. - `finding_type`
must be non-empty. - `severity` is limited to `LOW`, `MEDIUM`, `HIGH`,
`CRITICAL`. - `description` is required and is a human-readable summary
of the finding. - `description` is distinct from `detection_data`. -
`detection_data` must be a JSONB object; `{}` is valid when no extra
data exists. - `confidence` is optional and nullable. - When non-null,
confidence must be a numeric probability in inclusive range \[0, 1\]. -
Only meaningful probability values belong in confidence. Do not use
uncalibrated `raw_score` or `anomaly_score`. - `file_offset` is nullable
BIGINT/non-negative integer; zero is valid. - `bytes_affected` is
nullable BIGINT/non-negative integer; zero is valid. - Negative values
are rejected.

### 8.4 `p_findings` input validation

-   `p_findings` must be a JSONB array.
-   Empty array `[]` is valid.
-   Reject SQL NULL.
-   Reject JSON null.
-   Reject any non-array JSON value.

### 8.5 Deferred Issue #6A topics

The following were explicitly not settled: - Retry attempt isolation. -
Required versus optional scanner stages. - Complete cancellation
semantics. - Exact integrity verification required before a BENIGN
verdict. - Other related lifecycle and partial-failure policies.

Do not silently mark these as approved.

## 9. Architecture document incident and recovery context

-   The repo root is `D:\Wryaith`.
-   The PRD exists/referenced as `docs\prd.txt` (previously reported at
    about 50,793 bytes).
-   `docs\architecture.md` was accidentally overwritten by Claude Code.
-   Claude Code used a write operation instead of a targeted edit.
-   Tool output reported roughly 4,826 lines removed.
-   At the time, `git status --short` showed:
    -   `?? audit_arch.py`
    -   `?? docs/`
-   This meant the documentation was untracked and Git could not restore
    the previous file.
-   `audit_arch.py` exists and must not be run unless the user
    explicitly changes that instruction.
-   A Claude file-history backup entry in a transcript showed:
    -   backup filename `9bc7753c1421d409@v63`
    -   version 63
    -   backup time `2026-11-29T10:05:05.997Z`
    -   real parent directory `D:\Wryaith\docs`
-   That v63 timestamp was after the incident and was suspected to
    contain the damaged state.
-   Older sibling versions such as `@v62` and `@v61` were suggested for
    inspection.
-   User uploaded `9bc7753c1421d409@v62`.
-   Inspection found about 250,357 bytes and 4,833 lines, beginning with
    "Wryaith Architecture Document" and ending with an architecture
    closing statement.
-   It contained many Issue #6A changes, including `v_emitted_at`,
    emitted_at validation, `SET LOCAL app.current_tenant`,
    `confidence_score NUMERIC`, range/nonnegative constraints,
    `p_findings` JSON array validation, and Structure B description
    validation.
-   The file is a strong recovery candidate, but its original timestamp
    and completeness were not independently authenticated.
-   User then considered restarting architecture design from the
    beginning while retaining old knowledge and problem history.

## 10. Current architecture restart workflow being considered

-   User is considering Antigravity for architecture design.
-   Claude Code is intended for implementation later.
-   ChatGPT can help review, challenge assumptions, and preserve
    decisions.
-   Important framing: Antigravity should treat its work as the
    first/initial official architecture from its perspective. The user
    internally views it as a new evolution, but Antigravity should not
    be told to continue a prior V2 or assume it knows earlier
    architecture.
-   User explicitly stopped the assistant from drafting another prompt
    and said to listen to their plan first.
-   Therefore, the next assistant should listen to the user's plan and
    not write a prompt until the user asks.

## 11. Local development environment

-   Repository: `D:\Wryaith`
-   Claude Code CLI is run from `D:\Claude`.
-   FreeLLMAPI gateway: `127.0.0.1:31415`.
-   Claude Code version previously reported: `2.1.331`, later `2.1.332`.
-   FreeLLMAPI URL environment variable needs to be set again after
    restart.
-   OpenCode `v2.4.0` had been installed earlier; user later
    considered/used Claude Code instead.
-   PC: ASUS V16.
-   GPU: NVIDIA RTX 5060 Laptop GPU.
-   Internal SSD: 512 GB.
-   User prefers D: drive for projects, models, and tools because C:
    space is limited.
-   Python 3.12.10 is available, alongside Python 3.14.
-   PowerShell scripts were blocked previously.
-   No confirmed runtime Wryaith application implementation was present
    in the latest known checkpoint.

## 12. User's project-work preferences

-   Explain technical topics in simple, practical language.
-   Give step-by-step instructions, especially for terminal and coding
    workflows.
-   Avoid unnecessary buzzwords and unexplained abbreviations.
-   Clearly distinguish:
    -   discussed
    -   proposed
    -   approved
    -   documented
    -   coded
    -   tested
    -   verified
-   Do not claim implementation from documentation alone.
-   For Wryaith project conversations, user asked for a concise ending
    checkpoint covering:
    -   what was discussed/decided
    -   what was actually implemented versus merely planned
    -   what remains
    -   next step
-   User prefers manual edits in VS Code and read-only verification in
    PowerShell in the current workflow.
-   Do not address the user by name unless explicitly requested.

## 13. Current known project status snapshot

  -----------------------------------------------------------------------
  Area                                Known status
  ----------------------------------- -----------------------------------
  Product vision                      Established, with Web deferred in
                                      current scope

  Desktop + SDK/API direction         Established at high level

  Local-first / free-first            Established

  Qwen3-only direction                Established; no Hermes

  Technical stack                     Prior architecture direction
                                      exists; subject to fresh review

  Issue #6A contracts and persistence Multiple approved design decisions
  semantics                           

  Architecture document               Damaged; `@v62` candidate inspected
                                      but not authenticated as canonical

  PRD                                 `docs\prd.txt` was reported to
                                      exist

  Runtime backend / database          No confirmed implementation in
                                      latest checkpoint

  RLS and SQL function                Design decisions only; no confirmed
                                      runtime verification

  Windows agent/service               Design direction only

  ClamAV integration                  Provisional configuration notes; no
                                      confirmed tested integration

  Qwen3 inference                     Planned local setup; no confirmed
                                      Wryaith integration

  Antigravity architecture restart    Being considered; user plan not yet
                                      provided

  Claude Code implementation          Intended later, after architecture
                                      approval
  -----------------------------------------------------------------------

## 14. Important do-not-forget constraints

-   Never introduce Hermes as the selected model.
-   Do not treat Web as current scope unless the user reintroduces it.
-   Do not claim SDK alone provides complete host-level protection.
-   Do not turn the 10,000-file example into a V1 target.
-   Preserve the 100 MB V1 default as an individual-file limit unless
    the user changes it.
-   Use `app.current_tenant`, not `app.tenant_id`.
-   Preserve the approved Issue #6A field semantics and validation
    rules.
-   Keep `SECURITY INVOKER` declaration unchanged unless new evidence
    justifies a change.
-   Do not add `search_path` without investigation.
-   Do not treat design documentation as runtime implementation.
-   Do not run `audit_arch.py` unless explicitly authorized.
-   Do not write the next Antigravity prompt until the user has
    explained their plan and asks for it.
