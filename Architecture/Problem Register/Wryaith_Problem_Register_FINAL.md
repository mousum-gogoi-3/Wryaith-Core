# Wryaith --- Problem Register and Fix Checklist

**Prepared:** 29 November 2026\
**Purpose:** Consolidate known defects, risks, inconsistencies,
unresolved design questions, and work still required before
implementation.

> **Important status rule:** This document is a working register, not
> proof that every item is a confirmed defect. It separates known
> incidents and corrections from open design questions and deferred
> work. A design decision being documented does not mean it has been
> implemented or tested in software.

## 1. Executive status

-   Wryaith is still primarily in the planning and
    architecture-documentation stage.
-   No confirmed runtime implementation of the new architecture is
    recorded in the available project history.
-   The architecture document suffered a destructive overwrite. A
    4,833-line candidate backup was recovered from an uploaded `@v62`
    file, but its provenance and exact completeness have not been
    independently verified.
-   The user is considering a clean architecture-design restart with
    Antigravity treating it as its first/initial architecture. Claude
    Code is intended for implementation later. The user asked the
    assistant to listen to their plan before writing another prompt; do
    not assume that plan or author prompts until requested.
-   Existing decisions and technical knowledge must be preserved, but
    stale proposals must not silently become approved requirements.

## 2. Confirmed incidents and document integrity

### P-001 --- Architecture document was destructively overwritten

**Status:** CONFIRMED INCIDENT; recovery candidate exists\
**Severity:** Critical for project documentation

-   Claude Code used a write operation on `docs/architecture.md` instead
    of a targeted edit.
-   Tool output reported approximately 4,826 lines removed and only a
    few lines added.
-   The document was untracked (`?? docs/`), so Git had no tracked
    history from which to restore it.
-   A later read-only report described the damaged file as about 1,929
    bytes and 8 lines (9 lines when read because of the missing final
    newline).
-   `audit_arch.py` exists, but the user instructed that it must not be
    run.
-   An uploaded file named `9bc7753c1421d409@v62` was inspected: about
    250,357 bytes and 4,833 lines, with a Wryaith architecture-document
    heading and closing text. It appears to contain many Issue #6A
    corrections.
-   The uploaded candidate's original timestamp, exact relationship to
    the lost document, and completeness have not been independently
    verified.

**Fix / prevention** - Preserve the candidate backup as a recovery
source; do not overwrite it. - Compare it against known approved
decisions and any surviving copies before treating it as
authoritative. - Establish Git tracking and commits for documentation
before further editing. - Require read-before-edit, targeted diffs, and
post-edit diff review. - Prohibit replacing a large architecture
document with a short rewrite unless the user explicitly authorizes a
complete rewrite. - Keep dated backups or use version control before
each substantial architecture change.

### P-002 --- No reliable Git recovery was available

**Status:** CONFIRMED for the investigated repository state

-   At the time of investigation, `git status --short` showed
    `?? audit_arch.py` and `?? docs/`.
-   The architecture file was not tracked, so ordinary Git history could
    not restore it.

**Fix** - Initialize/verify repository tracking for architecture and PRD
files. - Commit a known-good baseline before editing. - Confirm
`.gitignore` does not exclude required documentation.

### P-003 --- Architecture source-of-truth is unsettled

**Status:** OPEN

-   The recovered `@v62` file is a strong candidate, not a fully
    authenticated canonical source.
-   The damaged current file and recovered candidate may differ.
-   The user is considering a new architecture design pass. Whether the
    recovered file becomes reference material, is superseded, or is
    merged has not yet been decided.

**Fix** - User must choose the source-of-truth strategy. - Maintain a
decision log and traceability from approved requirements to the new
architecture. - Do not describe the recovered file as definitively
restored.

## 3. Scope and product-boundary issues to resolve

### P-004 --- Product scope must be expressed consistently

**Status:** NEEDS RECONCILIATION

Known scope statements across project discussions: - Wryaith Desktop:
Windows desktop application/agent for local protection and real-time
detection/alerts. - Wryaith SDK/API: developer integration to protect
websites, APIs, backends, and other software systems. - Earlier
discussions included Wryaith Web, with the Web product public while
Desktop and SDK were initially local/private. - Later project direction
recorded Web as removed from the current build scope and deferred for
later integration.

**Fix** - The new architecture must state the current product boundary
unambiguously. - Preserve the distinction between Desktop, SDK/API, and
any future Web product. - Do not accidentally make the Web app a current
implementation requirement. - Clarify whether Desktop and SDK are
initially local/private and what "public" means for any future Web
surface. - Define which product owns scanning, monitoring,
investigation, policy, and response responsibilities.

### P-005 --- "Full system protection" can be overstated

**Status:** OPEN ARCHITECTURE CLARIFICATION

Earlier discussion distinguished: - Web/file/message scanning and task
handling. - Desktop real-time endpoint detection. - SDK-based
application/server protection. - Full system coverage may require the
SDK plus a local security agent; an SDK alone cannot automatically
observe every host-level activity.

**Fix** - Document coverage boundaries and required integrations. -
Avoid claiming the SDK alone provides full endpoint protection. -
Specify which telemetry requires an installed agent, SDK
instrumentation, network sensor, or external integration.

### P-006 --- Local-first and cloud-movable goals need enforceable boundaries

**Status:** APPROVED GOAL; DESIGN DETAILS TO VERIFY

-   Build locally first and avoid paid hosted APIs initially.
-   Keep the architecture movable to cloud later without redesign.
-   Qwen3 is the selected model family; do not introduce Hermes.
-   Fine-tuning Qwen3 is a later goal, not a current completed
    capability.

**Fix** - Define provider interfaces and configuration boundaries. -
Keep local infrastructure replaceable without coupling business logic to
Ollama, a local filesystem, or one deployment topology. - Mark cloud
deployment, cloud GPU inference, KMS/HSM, and public services as
future/deferred where appropriate. - Do not describe cloud portability
as achieved until tested.

## 4. Data contracts and persistence --- Issue #6A

The following are approved design decisions in the project record. They
are not evidence of runtime SQL execution or application implementation.

### P-007 --- Enforce the job lifecycle before committing results

**Status:** APPROVED DESIGN; RUNTIME VERIFICATION REQUIRED

-   `commit_job_results()` must require the job lifecycle state
    `IN_PROGRESS` before accepting scanner results.
-   Invalid lifecycle state must fail the transaction.

**Fix** - Ensure the function and calling workflow enforce the approved
state transition. - Add database integration tests for valid and invalid
states. - Verify concurrent workers cannot commit stale or duplicate
results.

### P-008 --- Tenant isolation must remain enforced on all eight tenant tables

**Status:** APPROVED DESIGN; RUNTIME VERIFICATION REQUIRED

FORCE ROW LEVEL SECURITY is retained on: 1. `scan_jobs` 2. `findings` 3.
`scanner_stage_results` 4. `upload_sessions` 5. `upload_chunks` 6.
`staging_files` 7. `worker_leases` 8. `scan_results_cache`

Tenant context uses the exact transaction-scoped setting
`app.current_tenant`, not `app.tenant_id`.

**Fix** - Ensure each tenant transaction sets context with
transaction-local semantics (the recorded design uses
`SET LOCAL app.current_tenant`). - Verify every tenant query executes
inside the correct transaction context. - Test cross-tenant reads,
writes, updates, deletes, and foreign-key paths. - Ensure
connection-pool reuse cannot leak tenant context. - Verify FORCE RLS is
actually enabled on all eight tables.

### P-009 --- Runtime application role must not bypass RLS

**Status:** APPROVED DESIGN; DEPLOYMENT VERIFICATION REQUIRED

-   Runtime app role must not be superuser, table owner, or have
    `BYPASSRLS`.
-   A separate privileged maintenance role may have `BYPASSRLS`.
-   Maintenance privilege is explicitly activated with
    `SET ROLE wryaith_maint`.

**Fix** - Create and verify distinct roles and grants. - Test role
attributes in the deployed database. - Ensure ordinary application code
cannot silently assume maintenance privileges. - Audit all migrations
and maintenance workflows.

### P-010 --- Tenant-aware foreign-key integrity is required

**Status:** APPROVED DESIGN; RUNTIME VERIFICATION REQUIRED

-   Use `(tenant_id, job_id) → scan_jobs(tenant_id, job_id)`.
-   Retain `job_id` as the primary key and add/retain
    `UNIQUE(tenant_id, job_id)` for the composite reference.

**Fix** - Verify all dependent tables use the composite tenant-aware
relationship where required. - Test attempts to reference another
tenant's job. - Check indexes and migration ordering.

### P-011 --- Lease release must be exact

**Status:** APPROVED DESIGN; RUNTIME VERIFICATION REQUIRED

-   Lease release must affect exactly one row.
-   If it affects zero or multiple rows, raise an exception and roll
    back.

**Fix** - Implement exact row-count validation. - Add tests for missing
lease, correct lease, and unexpected multi-row effects. - Confirm
rollback leaves job and lease state consistent.

### P-012 --- Do not add unnecessary SECURITY INVOKER syntax

**Status:** APPROVED DECISION

-   PostgreSQL defaults functions to `SECURITY INVOKER` when no security
    mode is specified.
-   Keep the function declaration unchanged; document the default if
    useful.

**Fix** - Do not add explicit syntax solely for appearance. - Still
verify runtime role ownership and privileges.

### P-013 --- Do not add a search_path clause without investigation

**Status:** DEFERRED / INVESTIGATION REQUIRED

-   No `search_path` clause should be added until schema, role
    privileges, and object resolution have been investigated.

**Fix** - Review schema qualification, role-controlled object creation,
and function resolution before deciding. - Record the result; do not
guess.

### P-014 --- Canonical Structure A timestamp must be timezone-aware

**Status:** APPROVED DESIGN; RUNTIME VALIDATION REQUIRED

-   `Structure A.provenance.emitted_at` must include an explicit
    timezone: `Z` or a numeric UTC offset such as `+05:30`.
-   Naive timestamps must be rejected.
-   `commit_job_results()` extracts `provenance.emitted_at` from
    `p_results_data`.
-   The value is persisted to `findings.discovered_at` in the same
    transaction.
-   Missing or invalid timestamp must fail the transaction.
-   No fallback to `NOW()` or current time is permitted.

**Fix** - Validate syntax and timezone awareness at the contract
boundary and database boundary as appropriate. - Test UTC `Z`,
positive/negative offsets, naive timestamps, missing values, malformed
values, and rollback. - Ensure the same validated timestamp is mapped to
`discovered_at`.

### P-015 --- Canonical Structure B must remain consistent

**Status:** APPROVED DESIGN; RUNTIME VALIDATION REQUIRED

Required fields: - `evidence_id` - `finding_type` - `severity` -
`description` - `detection_data`

Optional/nullable fields: - `confidence` - `file_offset` -
`bytes_affected`

Approved semantics: - `evidence_id` maps to `findings.finding_id`. -
`finding_type` must be non-empty. - `severity` is one of `LOW`,
`MEDIUM`, `HIGH`, `CRITICAL`. - `description` is a required
human-readable summary, distinct from `detection_data`. -
`detection_data` must be a JSON object; use `{}` when there is no
additional data. - `confidence` may be absent or null. When non-null, it
must be a meaningful probability in the inclusive range 0 to 1. Do not
treat uncalibrated `raw_score` or `anomaly_score` as confidence. -
`file_offset` and `bytes_affected` are nullable, non-negative integers;
zero is valid and negative values are rejected.

**Fix** - Keep Pydantic, SQL constraints, SQL function validation, and
documentation aligned. - Test missing required keys, nullability, wrong
JSON types, invalid severity, empty finding type, confidence bounds,
negative integers, and zero values. - Confirm the mapping to database
columns is explicit and consistent.

### P-016 --- `p_findings` must be a JSON array

**Status:** APPROVED DESIGN; RUNTIME VALIDATION REQUIRED

-   `p_findings` must be a JSONB array.
-   `[]` is valid.
-   Reject SQL NULL, JSON null, and non-array values.

**Fix** - Enforce before iterating or inserting. - Test each invalid
input and verify transaction rollback.

### P-017 --- Distinguish execution envelope from finding records

**Status:** APPROVED DESIGN

-   `p_results_data` contains the complete Structure A execution
    envelope.
-   `p_findings` contains normalized Structure B finding records.

**Fix** - Keep these contracts separate in API schemas, function
parameters, validation, and tests. - Avoid placing finding-array
semantics inside the execution envelope unless explicitly specified.

### P-018 --- Confidence must not be confused with raw model scores

**Status:** APPROVED DESIGN; CALIBRATION POLICY STILL IMPORTANT

-   Optional and nullable.
-   If present and non-null, numeric probability in \[0, 1\].
-   Only meaningful probability values qualify.

**Fix** - Do not populate `confidence` directly from arbitrary
detector/model scores. - Define calibration or omit confidence when
probability meaning is not justified. - Test boundary values 0 and 1.

## 5. Scanning, batching, and resource-management risks

### P-019 --- Preserve correct file-size and batch semantics

**Status:** APPROVED REQUIREMENT; IMPLEMENTATION NOT CONFIRMED

-   V1 default maximum individual file size is 100 MB.
-   This is an operational policy, not a permanent architecture ceiling.
-   There is no permanent arbitrary file-count or total-batch-size
    ceiling.
-   10,000 files is an example workload, not a V1 target workload or
    fixed acceptance promise.
-   Larger-file support may become configurable later.

**Fix** - Correct any architecture wording that describes 10,000 files
as a V1 target. - Apply the 100 MB default to an individual file, not as
an accidental batch-total limit. - Define how oversized individual files
are rejected or handled. - Keep future large-file support possible
without promising it in V1.

### P-020 --- Resource management and backpressure need precise design

**Status:** DESIGN DETAILS REQUIRE REVIEW

Known concepts in the earlier draft: - Monitor RAM, CPU, disk, active
jobs, worker memory, timeouts, and upload bandwidth. - Stream SHA-256
hashing with O(1) memory. - Queue backpressure and worker limits. -
Earlier draft examples included HTTP 429 when queue exceeds 1,000,
worker count 4, and tenant quota 100. These are examples/proposals, not
approved production values.

**Fix** - Decide which metrics are mandatory and how they are
measured. - Treat numerical limits as configurable and evidence-based. -
Define admission control, fairness, queue saturation, retry behavior,
cancellation, and resource cleanup. - Avoid hard-coded example values
becoming accidental requirements. - Test under constrained RAM/CPU and
concurrent workloads.

### P-021 --- Upload staging and integrity workflow needs verification

**Status:** DESIGN REVIEW REQUIRED

Earlier draft discussed: - Upload sessions and chunks. - Staging
files. - Duplicate-hash handling. - Resumable chunks. -
Stage/Verify/Restore or volume copy-up backup pattern.

**Fix** - Define ownership, atomicity, cleanup, expiry, and crash
recovery for staged data. - Verify hashes and chunk ordering before
scanning. - Ensure tenant isolation across upload
sessions/chunks/staging records. - Define safe restoration behavior and
test partial failures. - Do not claim resumability or integrity
guarantees until implemented and tested.

### P-022 --- Job leases, retries, and cancellation remain incomplete

**Status:** OPEN / SOME ITEMS DEFERRED

-   Job lifecycle values in prior draft included `ACCEPTED`, `QUEUED`,
    `RUNNING`, `COMPLETED`, `INFECTED`, `FAILED`, `REJECTED_SIZE_LIMIT`,
    `RETRY_PENDING`, and `CANCELLED`.
-   "Accepted" must not be represented as a successful scan.
-   Retry attempt isolation and cancellation completeness were
    explicitly deferred.

**Fix** - Define legal state transitions and terminal states. - Decide
retry attempt isolation and idempotency. - Define lease expiry,
heartbeat, takeover, and duplicate-worker behavior. - Define what
cancellation guarantees and how subprocesses/uploads are stopped. -
Ensure incomplete scans cannot be reported as clean or successful.

### P-023 --- Scanner-stage requirements and final verdict rules are unresolved

**Status:** DEFERRED / OPEN

Deferred questions include: - Which scanner stages are required versus
optional. - What exact integrity verification is required before a
BENIGN result. - How partial scanner failures affect the final verdict.

**Fix** - Define policy for required/optional stages and degraded
operation. - Define a fail-safe final verdict policy. - Never label a
file BENIGN merely because one scanner returned clean while required
checks were skipped or failed. - Record scanner provenance and stage
outcomes.

## 6. Security and operating-system integration risks

### P-024 --- Windows agent privilege boundary must be preserved

**Status:** APPROVED DIRECTION; IMPLEMENTATION NOT CONFIRMED

-   Device agent holds the private key; GUI must not access it.
-   GUI runs non-elevated.
-   Windows service should use LocalService where possible; avoid
    LocalSystem unless necessary.
-   Named pipe: `\\.\pipe\wryaith_agent`.
-   Pipe security design includes ACLs, SID/session/process path, and
    Authenticode verification; challenge-response was not selected.

**Fix** - Verify service and GUI separation. - Enforce named-pipe ACLs
and peer validation. - Test unauthorized local processes, other
users/sessions, replaced binaries, and privilege boundaries. - Protect
device keys with Windows CNG machine-protected storage. - Document why
each privileged operation is needed.

### P-025 --- Device certificate lifecycle is not a finished implementation

**Status:** APPROVED DIRECTION; FUTURE/UNIMPLEMENTED

-   Local development self-signed CA: 5 years.
-   Production device certificates: 365 days, with cloud KMS/HSM
    planned.
-   Cloud CA and mTLS are future work.

**Fix** - Define enrollment, renewal, revocation, rotation, recovery,
and compromise response. - Do not use development CA settings in
production. - Treat KMS/HSM and cloud mTLS as future infrastructure
until actually built.

### P-026 --- ClamAV integration parameters need operational validation

**Status:** PROVISIONAL DESIGN VALUES

Earlier draft values: - Docker image `clamav/clamav:1.5`. - Host
connection `127.0.0.1:3310`. - `zINSTREAM` NUL framing. -
`StreamMaxLength` 50M provisional. - `MaxThreads` 10. - `MaxQueue` 50. -
Response limit 1 MB. - Strict deadline comparison `>=`. - 256 KB
INSTREAM chunks. - Image digest pinning later.

**Fix** - Validate protocol framing and timeout behavior with real
clamd. - Confirm limits match the 100 MB individual-file policy; the
provisional 50M stream limit may otherwise reject files below the
application limit. - Reconcile scanner stream limits with upload limits
and document units (MB vs MiB). - Test queue-full, daemon restart,
timeout, malformed response, and oversized stream. - Pin image digest
before production deployment. - Confirm localhost binding and container
exposure are not reachable externally.

## 7. Architecture and technology decisions that require careful treatment

### P-027 --- Keep the architecture modular without premature distributed systems

**Status:** APPROVED DIRECTION

-   Initial design is a modular monolith.
-   In-process rate limiting and job runner initially; Redis/Arq later
    only if justified.
-   Local filesystem storage behind `StorageInterface`.
-   PostgreSQL is the initial database.

**Fix** - Keep module boundaries explicit. - Avoid adding Redis,
microservices, or network MCP servers without demonstrated need. -
Define interfaces that allow future replacement while keeping V1
operationally simple.

### P-028 --- AI inference must be provider-independent

**Status:** APPROVED DIRECTION

-   Qwen3 8B via Ollama locally at first.
-   Future cloud GPU inference through an `InferenceProvider`
    abstraction.
-   No Hermes.
-   Fine-tuning Qwen3 later.

**Fix** - Keep inference calls behind a stable provider contract. -
Define timeouts, output validation, model/version metadata, failure
behavior, and resource limits. - Treat LLM output as untrusted; validate
structured outputs and tool requests. - Do not let the model directly
execute arbitrary commands or make unreviewed destructive changes.

### P-029 --- MCP tool boundaries must remain safe

**Status:** APPROVED DIRECTION / SECURITY REVIEW REQUIRED

-   MCP Python SDK, in-process/stdio servers.
-   Planned domains: File, Network, Process, Threat Intelligence,
    Investigation.
-   No network MCP ports in the initial design.

**Fix** - Define narrow tool permissions, input schemas, output limits,
audit logs, and timeouts. - Separate observation from response/action
permissions. - Require policy checks and user/admin authorization for
disruptive actions. - Prevent prompt injection or untrusted file/network
content from changing tool policy.

### P-030 --- ML detector choices need evaluation rather than assumption

**Status:** INITIAL STACK DIRECTION

-   XGBoost baseline with joblib and model version tracking.
-   LightGBM deferred unless justified.
-   YARA and ClamAV for signature-based scanning.

**Fix** - Define dataset provenance, feature schema, training/evaluation
split, false-positive/false-negative metrics, drift monitoring, and
model rollback. - Avoid claiming ML detection quality without measured
results. - Keep model artifacts versioned and integrity-checked.

## 8. Current known stack (verify against the new design)

The prior architecture direction included: - Python 3.12+ - FastAPI,
Pydantic v2, Uvicorn - PostgreSQL 16, JSONB, RLS - SQLAlchemy, Alembic -
Local filesystem storage abstraction - PySide6 desktop GUI - Windows
asyncio agent and pywin32 service - Python SDK using `httpx` and
Pydantic contracts - Qwen3 8B through Ollama - YARA via pyYARA - ClamAV
clamd - XGBoost + joblib + model versioning - Docker Compose for
PostgreSQL and ClamAV - PyInstaller packaging

**Fix** - Treat this as recorded prior direction, not a mandatory
immutable stack. - Antigravity/new architecture must evaluate it against
requirements and explicitly mark each choice APPROVED, PROPOSED,
DEFERRED, or REJECTED. - Do not add React/Node or a web frontend to the
current scope unless the user reintroduces them.

## 9. Documentation, workflow, and quality-control problems

### P-031 --- Decision status has been easy to blur

**Status:** PROCESS RISK

-   Some earlier architecture content mixed approved decisions,
    proposals, examples, and deferred topics.
-   This risks turning example numbers or speculative designs into
    requirements.

**Fix** - Label every significant decision: `APPROVED`, `PROPOSED`,
`DEFERRED`, `UNVERIFIED`, or `REJECTED`. - Maintain a decision log with
rationale and date. - Maintain requirement-to-design traceability.

### P-032 --- Documentation changes need safer review

**Status:** PROCESS FIX REQUIRED

**Fix** - Read the current file before editing. - Make small, targeted
edits. - Review diffs and line counts after each edit. - Never claim an
edit happened without checking the file. - Keep architecture, PRD,
contracts, and migration plans synchronized. - Commit a known-good
baseline before any major rewrite.

### P-033 --- No implementation evidence should be inferred from design text

**Status:** CONTINUOUS CONTROL

**Fix** - For every feature, track separately: designed, documented,
coded, tested, integrated, and verified. - Do not call an approved SQL
design "implemented" until migrations/functions exist and database tests
pass. - Do not claim security controls are active until verified against
the running system.

## 10. Suggested verification and implementation sequence

This is a suggested sequence, not an approved schedule.

1.  User explains and approves the intended architecture-restart plan.
2.  Establish the canonical PRD, current scope, and source-of-truth
    documents.
3.  Create a decision register and requirements traceability matrix.
4.  Produce the first official architecture draft with explicit status
    labels.
5.  Review product boundaries and trust boundaries.
6.  Review tenant isolation, database roles, contracts, and transaction
    semantics.
7.  Review file ingestion, batch/resource control, job lifecycle,
    leases, and scanner verdict policy.
8.  Review Windows service, named pipe, device keys, and privilege
    separation.
9.  Review Qwen3 inference, MCP tools, and safe action controls.
10. Freeze architecture decisions before coding.
11. Implement in small milestones with tests and evidence.
12. Add CI, security tests, integration tests, load tests, and
    operational documentation.

## 11. Do-not-assume list

-   Do not assume the uploaded `@v62` file is a fully verified
    restoration.
-   Do not assume any Issue #6A SQL has been executed.
-   Do not assume runtime RLS, role grants, constraints, or functions
    exist.
-   Do not assume 10,000 files is a V1 acceptance target.
-   Do not assume the provisional ClamAV values are production-safe.
-   Do not assume a Web app is in current scope.
-   Do not assume SDK-only integration gives full host-level protection.
-   Do not assume Redis, cloud deployment, KMS/HSM, cloud GPU, or
    fine-tuning are implemented.
-   Do not run `audit_arch.py` unless the user explicitly changes that
    instruction.
-   Do not write another Antigravity prompt until the user has finished
    explaining their plan and asks for a prompt.

## 12. Completion checklist

-   [ ] User approves the architecture restart plan.
-   [ ] Canonical source documents and recovery strategy are decided.
-   [ ] Current product scope is consistent everywhere.
-   [ ] Every requirement has a status and traceable design location.
-   [ ] Every Issue #6A approved contract and persistence rule is
    represented consistently.
-   [ ] Tenant isolation and role model are reviewed and testable.
-   [ ] File-size, batch, and resource policies are consistent.
-   [ ] Job lifecycle, retry, cancellation, and scanner verdict
    semantics are resolved.
-   [ ] Windows privilege and key boundaries are defined.
-   [ ] AI/MCP action boundaries are defined.
-   [ ] Architecture is reviewed before implementation begins.
-   [ ] Runtime implementation and test evidence are tracked separately
    from documentation.

## 13. Remaining architecture review backlog --- Issues 1--25

This section preserves the user's supplied backlog, including issue
numbers, exact status labels, and recommended correction order. These
statuses are historical project-review statuses as supplied by the user;
they have not been independently re-verified in the repository.

### 13.1 Job lifecycle and scan-result handling

**Current focus**

  ---------------------------------------------------------------------------
                            \# Issue                    Status
  ---------------------------- ------------------------ ---------------------
                             1 `RETRY_PENDING`          Corrected
                               incorrectly              
                               transitioning to         
                               `QUEUED` in              
                               documentation            

                             2 Relationship between     Next
                               `COMPLETED`, `FAILED`,   
                               and completeness is      
                               unclear/inconsistent     

                             3 `completed_at` may be    Needs inspection
                               populated incorrectly    
                               because its column has   
                               `DEFAULT NOW()` but      
                               terminal transitions may 
                               not update it            

                             4 A confirmed malicious    Potential logic
                               finding might be lost or defect
                               represented as `UNKNOWN` 
                               when another scanner     
                               stage fails              

                             5 Retry behavior for       Needs inspection
                               scanner-stage failures   
                               needs review, including  
                               which failures are       
                               retryable and which are  
                               terminal                 

                             6 Verify that              Needs full review
                               `commit_job_results()`   
                               correctly validates job  
                               identity, tenant, lease  
                               ownership, worker,       
                               expiry, and              
                               fencing/version          
                               information              

                             7 Verify atomic result     Needs full review
                               writes and ensure a      
                               lease update affects     
                               exactly one expected row 

                             8 Verify all required scan Needs full review
                               stages completed and     
                               file integrity was       
                               verified before          
                               assigning a clean result 
  ---------------------------------------------------------------------------

**Special attention --- Issue 4**

A failed scanner stage must not erase reliable malicious evidence
produced by another scanner. A partial scan can still produce a
`MALICIOUS` verdict. This is consistent with the approved Issue #2
principle that confirmed malicious evidence must not be downgraded
merely because another scanner failed.

### 13.2 PostgreSQL security and Row-Level Security (RLS)

The following statuses are as supplied in the user's backlog. "Corrected
in documentation" does not mean the behavior has been validated against
a running PostgreSQL database.

  ----------------------------------------------------------------------------
                            \# Issue                     Status
  ---------------------------- ------------------------- ---------------------
                             9 Correct PostgreSQL RLS    Corrected in
                               policy syntax and `USING` documentation
                               / `WITH CHECK` behavior   

                            10 Explain FORCE ROW LEVEL   Corrected in
                               SECURITY limitations for  documentation
                               superusers and            
                               `BYPASSRLS` roles         

                            11 Remove invalid            Corrected in
                               `SET SESSION RLS = OFF`   documentation
                               usage                     

                            12 Correct permissive-policy Corrected in
                               OR-combination            documentation
                               explanations              

                            13 Verify tenant context     Needs validation
                               handling through          
                               transactions and          
                               `set_config()`            

                            14 Verify all                Needs validation
                               tenant-isolation policies 
                               across SELECT, INSERT,    
                               UPDATE, and DELETE        

                            15 Check application roles,  Needs validation
                               table ownership,          
                               privileges, and           
                               `BYPASSRLS` configuration 
  ----------------------------------------------------------------------------

**Related approved context to preserve** - Tenant context uses the exact
setting `app.current_tenant`; do not substitute `app.tenant_id`. - The
recorded transaction-local approach uses
`SET LOCAL app.current_tenant`. - FORCE RLS is intended for all eight
tenant tables listed in Section 4. - Runtime application role must not
be superuser, table owner, or `BYPASSRLS`. - A separate maintenance role
may have `BYPASSRLS`, activated explicitly with
`SET ROLE wryaith_maint`.

### 13.3 Database schema and migrations

  ------------------------------------------------------------------------
                            \# Issue                 Status
  ---------------------------- --------------------- ---------------------
                            16 Clearly distinguish   Documentation
                               fresh database schema corrected
                               creation from         
                               migrations on an      
                               existing database     

                            17 Verify tenant ID      Needs inspection
                               backfills before      
                               applying composite    
                               foreign keys and NOT  
                               NULL constraints      

                            18 Check for orphaned    Needs inspection
                               records and tenant    
                               mismatches before     
                               migrations            

                            19 Verify migration      Needs inspection
                               idempotency and avoid 
                               duplicate             
                               constraints, indexes, 
                               and RLS policies      

                            20 Verify composite      Needs inspection
                               foreign keys and      
                               uniqueness            
                               assumptions,          
                               especially            
                               tenant-scoped job IDs 
  ------------------------------------------------------------------------

**Related approved context to preserve** - Tenant-aware composite
reference: `(tenant_id, job_id) → scan_jobs(tenant_id, job_id)`. - Keep
`job_id` as the primary key and retain `UNIQUE(tenant_id, job_id)` for
the composite reference. - Verify data backfills and existing rows
before enforcing new constraints. - Migration safety and idempotency
must be tested; documentation alone is not proof.

### 13.4 Database security tests

  -------------------------------------------------------------------------
                            \# Issue                  Status
  ---------------------------- ---------------------- ---------------------
                            21 Fix nested transaction Documentation
                               problems in the A.8    corrected
                               RLS test examples      

                            22 Verify fixture seeding Needs validation
                               order and foreign-key  
                               dependencies           

                            23 Verify tests use a     Needs validation
                               non-superuser,         
                               non-`BYPASSRLS`        
                               application role       

                            24 Complete               Pending
                               tenant-isolation tests 
                               for `worker_leases`    
                               and                    
                               `scan_results_cache`   

                            25 Verify all documented  Not executed
                               RLS tests against      
                               PostgreSQL 16          
  -------------------------------------------------------------------------

**Verification boundary** - "Documentation corrected" means the examples
were corrected in documentation, not necessarily executed. - "Needs
validation", "Pending", and "Not executed" remain open. - No claim
should be made that PostgreSQL 16 security tests have passed until they
are run against an actual PostgreSQL 16 environment with the intended
roles.

### 13.5 Recommended correction order

Preserve this order as the user's recommended review sequence. Do not
send all issues to an implementation agent at once.

1.  **COMPLETED vs completeness**
    -   Correct lifecycle definitions and transitions.
    -   This is the current next task.
2.  **Malicious verdict with partial scans**
    -   Ensure confirmed malicious evidence is preserved when other
        stages fail.
3.  **`completed_at`**
    -   Inspect timestamp defaults and every terminal-state update path.
4.  **Retry and scanner-stage failure behavior**
    -   Review recovery, retry eligibility, and terminal failures.
5.  **Full `commit_job_results()` audit**
    -   Verify leases, fencing, tenant validation, integrity, required
        stages, and atomic writes.
6.  **Schema and migration review**
    -   Inspect tenant backfills, foreign keys, indexes, policies, and
        migration safety.
7.  **RLS and PostgreSQL 16 validation**
    -   Validate documented security behavior and tests against the
        actual database.

### 13.6 Relationship to Issue #2 approved principles and deferred decisions

The new backlog must be read together with the Issue #2 checkpoint
supplied by the user.

**Approved Issue #2 direction** - Scan outcome has three independent
dimensions: - **Lifecycle:** what happened to the job. -
**Completeness:** whether required checks finished. - **Verdict:** what
the security evidence indicates. - Confirmed malicious evidence must not
be downgraded because another scanner failed. - A job can be `FAILED`
and still have a `MALICIOUS` verdict. - An incomplete scan must never
receive `BENIGN`. - Findings and scanner-stage history must be preserved
across retries. - The HIGH/CRITICAL shortcut is temporary, not the final
authoritative malicious-detection policy.

**Four detailed decisions remain deferred --- not approved or
implemented.** Their recommended defaults are guidance, not approved
requirements:

1.  **Retry-attempt isolation**
    -   Problem: scanner-stage results from previous attempts could be
        counted with the current retry if records are associated only
        with `job_id`.
    -   Recommended default: introduce a unique `attempt_id` for every
        execution attempt; associate scanner-stage results and findings
        with the attempt; calculate completeness using only the current
        attempt; preserve earlier attempt history for audit.
    -   Rationale: a retry must not inherit successful scanner results
        from an earlier incomplete attempt.
2.  **Required versus optional scanner stages**
    -   Problem: the architecture must distinguish scanners that must
        finish for a valid clean result from optional scanners.
    -   Recommended default: configure each stage as `REQUIRED` or
        `OPTIONAL`; all required stages must succeed before `BENIGN`;
        record optional-stage failures without automatically
        invalidating an otherwise complete scan; preserve stage-level
        results.
    -   Rationale: an optional scanner failure should not necessarily
        fail the entire scan.
3.  **Cancellation completeness**
    -   Problem: cancellation must be classified according to when it
        occurs.

    -   Recommended default guidance:

          ------------------------------------------------------------------------
          Cancellation      Lifecycle         Completeness       Verdict
          point                                                  
          ----------------- ----------------- ------------------ -----------------
          Before scanning   `CANCELLED`       `NOT_APPLICABLE`   `UNKNOWN`
          begins                                                 

          After scanning    `CANCELLED`       `PARTIAL`          `UNKNOWN`
          begins, before                                         
          completion                                             

          Malicious         `CANCELLED` or    Based on actual    `MALICIOUS`
          evidence already  applicable        checks             
          confirmed         terminal state                       
          ------------------------------------------------------------------------

    -   Exact final behavior remains deferred.

    -   Rationale: cancellation must not make an incomplete scan appear
        clean or erase confirmed malicious evidence.
4.  **File-integrity verification before `BENIGN`**
    -   Problem: the architecture must ensure the file assessed by
        scanners is the same file ultimately treated as clean.
    -   Recommended default: calculate and retain a cryptographic hash
        such as SHA-256; verify integrity across the scanning workflow;
        detect unexpected changes; assign `BENIGN` only after required
        checks and integrity verification succeed.
    -   Rationale: a file may change after scanning, invalidating the
        earlier clean result.

**Important:** The approved high-level Issue #2 principles do not
convert these four detailed decisions into approved designs. Keep the
four deferred decisions deferred until explicitly reviewed and approved.

### 13.7 Historical Issue #6A decision relevant to this backlog

-   Explicit `SECURITY INVOKER` is unnecessary in `commit_job_results()`
    because PostgreSQL defaults functions to `SECURITY INVOKER` when no
    security mode is specified.
-   Keep the existing function declaration unchanged; do not add an
    unnecessary SQL change.
-   Document the default behavior if useful.
-   Still verify that the runtime application role is not a superuser,
    table owner, or `BYPASSRLS` role.
-   This was an approved design decision. The user's old checkpoint
    states no file edit was made specifically for this decision.
-   The old checkpoint reported that Issue #6A lease/lifecycle
    corrections and FORCE RLS on eight tenant tables had been manually
    edited and read-only verified in documentation; exactly-one-row
    lease release was also verified in documentation. Runtime
    implementation and testing were not verified.
-   Treat these as historical documentation-status reports, not evidence
    of current database behavior.

## 14. Master-register maintenance rules

When new old conversations or review notes are supplied:

1.  Preserve the user's original issue wording and numbering where
    possible.
2.  Preserve exact status labels; do not silently upgrade a status.
3.  Add newly discovered issues without deleting earlier entries.
4.  Keep approved principles separate from deferred design choices.
5.  Keep recommended defaults separate from approved requirements.
6.  Record whether a change was only discussed, documented, coded,
    tested, or independently verified.
7.  Do not mark a database or security issue fixed merely because its
    documentation was edited.
8.  Keep the recommended correction order visible and update it only
    when the user approves a change.
9.  Treat this register as a living record until the user explicitly
    declares it complete.
