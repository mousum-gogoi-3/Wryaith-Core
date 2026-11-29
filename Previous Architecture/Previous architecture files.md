# Wryaith Architecture Document
**Version:** 1.0  
**Date:** 25 November 2026  
**Derived from:** Product Requirements Document & Technical Review History

**Status:** PROPOSAL — DOCUMENTATION-ONLY — NOT IMPLEMENTED — NOT VALIDATED

**Critical:** SQL has been reviewed but NOT executed against PostgreSQL 16. Isolated database testing is REQUIRED before any production deployment.

---

## 1. System Overview and Product Scope

Wryaith is an AI-powered cybersecurity platform combining traditional security tools, machine learning, threat intelligence, and Qwen3 8B LLM into one unified security platform.

### 1.1 Current Products

| Product | Description | Scope |
|---------|-------------|-------|
| **Wryaith Desktop** | Windows cybersecurity application with background monitoring agent | APPROVED |
| **Wryaith SDK/API** | Developer integration platform for file scanning | APPROVED |

### 1.2 Deferred Products

| Product | Status |
|---------|--------|
| **Wryaith Web** | **DEFERRED** - Postponed to future phase. Not part of current development scope. |
| **Cloud relay** | **DEFERRED** - Browser-to-local-engine relay not required in current scope. |

### 1.3 Core Principles

- Local-first development strategy
- Modular architecture for future cloud migration
- Detection engines operate independently of the LLM
- No unrestricted shell, PowerShell, or filesystem access for AI
- Destructive actions require explicit authorization

---

## 2. Architectural Phases

| Phase | Security Engine | Desktop | AI | Detection |
|-------|-----------------|---------|-----|-----------|
| Phase 1 | Developer laptop | Windows | Local | Local |
| Phase 2 | Developer laptop | Windows | Local | Local |
| Phase 3 | Cloud | Windows | Cloud GPU | Cloud |

---

## 3. Core Technology Stack

| Layer | Technology | Status |
|-------|------------|--------|
| Backend | Python + FastAPI | APPROVED |
| Database | PostgreSQL 16 | APPROVED |
| Cache | Redis (optional) | PROPOSAL |
| AI Model | Qwen3 8B through Ollama (dev) → Cloud GPU (prod) | APPROVED |
| File Detection | YARA | APPROVED |
| Antivirus | ClamAV | APPROVED |
| ML Detection | XGBoost | APPROVED |
| ML Detection | LightGBM (where justified) | APPROVED |
| ML Detection | Isolation Forest (where justified) | PROPOSAL |
| Orchestration | Docker + Docker Compose | APPROVED |
| Desktop | Python-based Windows application | APPROVED |
| SDK | Python | APPROVED |

**Note:** Redis is optional and should only be introduced when measurable operational needs justify it.

---

## 4. ClamAV Integration

### 4.1 INSTREAM Protocol

ClamAV scanning of streamed content uses the INSTREAM protocol via zINSTREAM command.

**Protocol Format:**
```
zINSTREAM\0
<4-byte big-endian length><chunk data>
... repeated for each chunk ...
<00 00 00 00>  (zero-length chunk terminates stream)
```

**Implementation Requirements:**
- Each chunk contains a 4-byte unsigned big-endian length field followed by data
- Chunk size is configurable; 256 KB is a common illustrative example
- Zero-length chunk (`00 00 00 00`) terminates the stream
- Total stream size controlled by `StreamMaxLength` configuration (default varies by ClamAV version)
- Do not confuse command terminator (`\0`) with stream terminator (zero-length chunk)

**Response Handling:**
- Responses must be parsed according to ClamAV protocol format; TCP recv boundaries do NOT represent protocol message boundaries.
- Define an overall response deadline using a monotonic clock (e.g., `deadline = time.monotonic() + RESPONSE_TIMEOUT`).
- Enforce a strict maximum response size to prevent memory exhaustion.
- If a response is oversized, malformed, or the deadline is exceeded: immediately close the connection and discard the data.
- Do NOT perform an unbounded response drain on a suspect connection.
- Use `select`/`poll` with timeout before each `recv` to enforce the deadline.
- Never concatenate unbounded buffer data without length checks.

**Status:** APPROVED

**Reference:** https://docs.clamav.net/manual/Usage/ClamdProtocol.html

### 4.2 Health Check Implementation

Health checks must enforce strict deadlines:

```python
# Correct: use >= for strict deadline enforcement
deadline = time.monotonic() + HEALTH_CHECK_TIMEOUT

if time.monotonic() >= deadline:
    return False, "timeout"

response = fetch_from_dependency()
if time.monotonic() >= deadline:
    return False, "deadline exceeded"

if not validate_response(response):
    return False, "invalid response"
```

**Status:** APPROVED

### 4.3 Volume Backup Pattern (Docker Behavior)

**Copy-Up Trigger:**
When a new empty volume is mounted over a non-empty image directory, Docker copies files from the image layer to the volume on the first write operation to that location.

**Backup Pattern:**
- Stage: Copy data to temporary location
- Verify: Validate checksums
- Restore: Write to destination
- Validate: Confirm integrity

This is a proposed backup pattern; implementation requires testing.

```
Backup = Volume → Stage → Verify → Restore → Validate
```

---

## 5. PostgreSQL Database Architecture

### 5.1 Tenant Isolation with Row-Level Security

PostgreSQL 16 implements multi-tenant isolation through Row-Level Security.

**Table Structure:**
```sql
CREATE TABLE file_analyses (
    tenant_id UUID NOT NULL,
    analysis_id UUID PRIMARY KEY,
    -- ... other columns
);
```

**RLS Policy Implementation (EXAMPLE - NOT COMPLETE PRODUCTION POLICY):**
```sql
ALTER TABLE file_analyses ENABLE ROW LEVEL SECURITY;

-- SELECT filtering with missing tenant context handling
-- NOTE: This IS an illustrative EXAMPLE, NOT an authoritative production policy.
-- Example separate policies pattern (NOT RECOMMENDED for production without audit):
CREATE POLICY tenant_isolation_select ON file_analyses
    FOR SELECT
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- INSERT validation
CREATE POLICY tenant_isolation_insert ON file_analyses
    FOR INSERT WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- UPDATE validation
CREATE POLICY tenant_isolation_update ON file_analyses
    FOR UPDATE USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
              WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- DELETE validation
CREATE POLICY tenant_isolation_delete ON file_analyses
    FOR DELETE USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
```

**Note:** `current_setting('app.current_tenant', true)` returns NULL instead of erroring if the GUC is not set. The comparison to a typed tenant_id will fail safely, denying access. **This is an illustrative example only.** Production policies should use the NULLIF pattern for safe empty-string handling and be audited as described in Section B.5.

**Transaction Context:** The tenant GUC must be set per-transaction:
```sql
SET LOCAL app.current_tenant = 'uuid-value';
```

**Important:** The tenant GUC is not authentication by itself; application authentication must set the context before any database operations.

### 5.2 Connection Pooling and Tenant Context

**CRITICAL:** Tenant context must be established per-transaction, not per-connection. Connection pools (PgBouncer, `psycopg2.pool`, `asyncpg`) reuse connections across application instances. Setting tenant context at connection-level (`SET app.current_tenant = '...'` without transaction scope) will leak tenant data between different customers' requests.

**Required Transaction Pattern:**
```python
# 1. Authenticate tenant identity in trusted application code
tenant_uuid = authenticate_request(request)

# 2. Begin a database transaction
conn.autocommit = False
with conn.cursor() as cur:
    # 3. Set tenant context at transaction scope (NOT connection scope)
    # Option A: SET LOCAL is transaction-scoped
    cur.execute("SET LOCAL app.current_tenant = %s", (tenant_uuid,))
    # Option B: set_config with local=True (equivalent)
    cur.execute("SELECT set_config('app.current_tenant', %s, true)", (tenant_uuid,))
    
    # 4. Execute tenant-scoped queries inside that transaction
    cur.execute("SELECT * FROM scan_jobs WHERE job_id = %s", (job_id,))
    
    # 5. Commit or roll back
    conn.commit()
# 6. Context automatically cleared after transaction completes
```

**Why Transaction-Scoped Context?**
- `SET LOCAL` or `set_config(..., true)` binds the GUC to the current transaction only
- After `COMMIT` or `ROLLBACK`, the GUC reverts to default (NULL)
- A new transaction will require explicit tenant context setting
- This prevents cross-tenant data leakage in pooled environments

**Important:** The tenant GUC (`app.current_tenant`) is NOT independently trustworthy authentication. Application authentication must set the context before any database operations within each transaction boundary.

### 5.3 Row-Level Security Enforcement

**FORCE ROW LEVEL SECURITY Requirement:**
By default, table owners bypass RLS policies. For tenant data isolation, enable forced RLS:

```sql
-- Apply to all tenant-owned tables
ALTER TABLE scan_jobs FORCE ROW LEVEL SECURITY;
ALTER TABLE findings FORCE ROW LEVEL SECURITY;
ALTER TABLE scanner_stage_results FORCE ROW LEVEL SECURITY;
ALTER TABLE upload_sessions FORCE ROW LEVEL SECURITY;
ALTER TABLE upload_chunks FORCE ROW LEVEL SECURITY;
ALTER TABLE staging_files FORCE ROW LEVEL SECURITY;
ALTER TABLE worker_leases FORCE ROW LEVEL SECURITY;
ALTER TABLE scan_results_cache FORCE ROW LEVEL SECURITY;
```

**Important:** `FORCE ROW LEVEL SECURITY` does NOT prevent:
- Superusers (they bypass RLS regardless)
- Roles with `BYPASSRLS` attribute

Application roles must not be superusers, table owners, or have `BYPASSRLS`. Only runtime application roles with minimal privileges should access tenant data.

### 5.4 Role Architecture

**Approved roles:**
- Bootstrap role (database creation only)
- Schema owner role (no login privileges)
- Runtime application role (SELECT/INSERT/UPDATE/DELETE on specific tables)
- Migration role (DDL operations)

**Status:** APPROVED

---

## 6. Windows File-Scanning Security

### 6.1 Streaming-First Processing

**Recommended Pattern:**
```python
# Open file with compatible sharing modes
# FILE_SHARE_READ allows concurrent reads; sharing mode matters for guarantees
hFile = CreateFile(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                   None, OPEN_EXISTING,
                   FILE_FLAG_BACKUP_SEMANTICS, None)

# Same HANDLE used for ReadFile() and upload
# Handle retention prevents replacement only when compatible sharing modes are used
hash_obj = hashlib.sha256()
while bytes_read := ReadFile(hFile, buffer, chunk_size):
    hash_obj.update(buffer[:bytes_read])
```

**Note:** `FILE_FLAG_BACKUP_SEMANTICS` allows opening directories and enables backup/restore privileges; it does not provide reparse-point security.

**Actual Guarantees:**
- Retaining an open handle does **not** guarantee immutable content if `FILE_SHARE_WRITE` is granted.
- The combination `FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE` allows almost any concurrent modification or deletion.
- A stable content snapshot requires VSS (Volume Shadow Copy) or a restrictive share mode that excludes `FILE_SHARE_WRITE` and `FILE_SHARE_DELETE` (which may fail if other processes already have the file open).
- Object identity (FILE_ID) is stable for the duration of a handle, but the content it points to can change if sharing allows it.

**Share Mode Considerations:**
- For security-sensitive scanning, prefer `FILE_SHARE_READ` only when exclusive access is certain, or use VSS.
- Existing handles and their sharing modes determine whether a new open with specific share flags will succeed.
- Handle retention prevents certain file-replacement operations, but not in-place modification when write sharing is permitted.

### 6.2 TOCTOU Protection Analysis

**Handle Retention and Share Mode:**
Handle retention prevents file replacement **only when** `dwShareMode` is compatible with deletion/replacement operations:
- `FILE_SHARE_READ` - allows concurrent reads
- `FILE_SHARE_WRITE` - allows concurrent writes (could allow modification by another process)
- `FILE_SHARE_DELETE` - allows file deletion while handle is open

**Actual Guarantees:**
- With `FILE_SHARE_READ` only: Another process with `FILE_SHARE_DELETE` can delete the file (handle becomes invalid on deletion)
- Handle validity depends on what sharing modes other holders have requested
- Handle retention does NOT create an immutable snapshot of the file content
- Cannot prevent in-place content modification if `FILE_SHARE_WRITE` is granted

**Limitation:** Handle retention prevents file replacement **only when share modes are compatible**; it does not prevent in-place content modification. For stronger guarantees:
- Use Volume Shadow Copy Service (VSS)
- Monitor USN Journal for change notifications
- Use oplocks for change notification

**Status:** APPROVED

### 6.3 Reparse Point Handling

**VERIFIED:** `FILE_FLAG_OPEN_REPARSE_POINT` applies to the final path component only.

When this flag is set:
- Only the final path component is opened as the reparse point itself
- Intermediate reparse points (symlinks, junctions) are still followed during path resolution
- This creates a security consideration: intermediate reparse points could redirect access before validation

**Recommended Implementation:**
```python
# Open the final path component and verify it resolves within allowed boundaries
target_handle = CreateFile(target_path, GENERIC_READ, 
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           None, OPEN_EXISTING,
                           FILE_FLAG_BACKUP_SEMANTICS, None)

# Verify the actual opened object using GetFinalPathNameByHandle
resolved_path = GetFinalPathNameByHandle(target_handle, buffer, buffer_size, 0)

# Validate resolved path is within expected directory
if not is_within_allowed_directory(resolved_path):
    CloseHandle(target_handle)
    return ERROR_ACCESS_DENIED
```

**Security Considerations:**
- Validating a resolved path and then reopening creates a race window
- Prefer to open directly and verify containment of the actual handle
- String-prefix validation on input paths is insufficient due to Unicode normalization and NT path tricks
- Use a trusted root directory handle with `NtCreateFile` and `RootDirectory` parameter when Windows SDK details are verified

**Status:** VERIFIED with security caveats

### 6.4 FILE_ID_INFO Structure

```python
class FILE_ID_INFO(Structure):
    VolumeSerialNumber = c_uint64  # ULONGLONG
    FileId = FILE_ID_128          # 16-byte structure

class FILE_ID_128(Structure):
    # 16 bytes representing the file identifier
    ...
```

**Note:** File identity (FILE_ID_128) provides stable identification for files within a volume but:
- Does not prevent in-place content modification
- File can be replaced with a different file having the same identity
- Must be combined with integrity checks (hashes) for security guarantees

**Reference:** https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_id_info

---

## 7. File Size Policy

### 7.1 V1 Operational Policy

| Policy | Value | Status |
|--------|-------|--------|
| Maximum individual file size | 100 MB | APPROVED (V1 operational limit) |

### 7.2 Policy Nature

- **100 MB is a V1 operational policy (PROVISIONAL)**, not a permanent architectural limit
- Files are chunked and streamed; memory usage is O(chunk_size), not O(file_size)
- Processing time scales with file size
- Larger files supported through configuration and verified operational capability

### 7.3 Implementation Pattern

```python
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB

if file_size > MAX_FILE_SIZE:
    return ERROR_FILE_TOO_LARGE

# Incremental hashing
hash_obj = hashlib.sha256()
while bytes_read := read_with_limit(file_handle, buffer, chunk_size, MAX_FILE_SIZE):
    hash_obj.update(buffer[:bytes_read])
    total_read += bytes_read
    if total_read > MAX_FILE_SIZE:
        return ERROR_FILE_TOO_LARGE
```

### 7.4 Scanner-Specific Limits

ClamAV and YARA have their own internal limits, separate from Wryaith's 100 MB V1 policy:
- ClamAV's `StreamMaxLength` configuration
- YARA's memory and recursion limits
- Files exceeding scanner limits produce `SCAN_ERROR`, not `CLEAN`

**Status:** APPROVED

---

## 8. Large-Scale Batch Processing

### 8.1 Design Goals

Wryaith V1 is designed to accept large collections of files.

10,000 files is a PROVISIONAL stress-test scenario, not a target workload or capacity requirement.

### 8.2 No Hardcoded Architectural Limits

- **No hardcoded maximum** on the number of files per batch
- **No hardcoded maximum** on total batch size
- Users may submit any number of eligible files
- Limits enforced through configurable operational safeguards and available resources
- When resources are exhausted: pause, queue, or reject new submissions (never silently discard)

### 8.3 Core Requirements

Every accepted file must:
- Receive a unique identifier
- Have its metadata and integrity tracked
- Be registered in a persistent queue
- Have its own scan lifecycle
- Have individual findings and a final recorded outcome
- Remain traceable until terminal outcome or explicit retry-pending state

---

## 9. File Lifecycle and State Transitions

### 9.1 File States (Lifecycle States)

| Lifecycle State | Description | Terminal | Retry Allowed? |
|-----------------|-------------|----------|----------------|
| **SUBMITTED** | Upload initiated, not yet validated | No | N/A |
| **UPLOADING** | File being transmitted | No | No |
| **ACCEPTED** | File validated, metadata registered | No | No |
| **QUEUED** | Waiting for available scan slot | No | No |
| **IN_PROGRESS** | Currently being scanned | No | Yes (if error) |
| **COMPLETED** | Scan finished (verdict determined) | Yes | No |
| **FAILED** | Scan infrastructure failure | Yes | No |
| **CANCELLED** | User or system cancelled the scan | Yes | No |
| **DELETED** | File permanently removed | Yes | No |

### 9.1.1 Completeness States

| Completeness | Description |
|--------------|-------------|
| **COMPLETE** | All scanner stages completed successfully |
| **PARTIAL** | Some stages failed or timed out |
| **UNKNOWN** | Completeness not yet determined |
| **NOT_APPLICABLE** | File rejected before scanning (size/format limit, cancelled) |

### 9.1.2 Security Verdict Values

| Verdict | Definition |
|---------|------------|
| **BENIGN** | Successful completion + integrity verification passed |
| **MALICIOUS** | Threat detected by scanner (can be set even when incomplete) |
| **SUSPICIOUS** | Findings require manual review, no clear threat |
| **UNKNOWN** | Verdict not yet determined |

**ORTHOGONAL DIMENSIONS:** Lifecycle state, completeness, and verdict are independent dimensions. A job can be:
- `lifecycle_state = 'COMPLETED'` with `completeness = 'PARTIAL'` and `verdict = 'MALICIOUS'`
- `lifecycle_state = 'FAILED'` with `verdict = 'UNKNOWN'` (scan never produced a verdict)
- `completeness = 'COMPLETE'` but `verdict = 'SUSPICIOUS'` (complete scan requires review)

**CRITICAL:** Severity (LOW/MEDIUM/HIGH/CRITICAL) is a **finding-level attribute**, not a job-level verdict. HIGH/CRITICAL severity findings do NOT automatically imply MALICIOUS verdict - that is a configurable policy decision.

### 9.1.3 Terminal Outcomes

| Terminal Outcome | Conditions |
|------------------|--------------|
| **BENIGN** | `completeness = 'COMPLETE'` AND `verdict = 'BENIGN'` AND integrity verified |
| **MALICIOUS** | `verdict = 'MALICIOUS'` (can be set even if `completeness = 'PARTIAL'`) |
| **SUSPICIOUS** | `verdict = 'SUSPICIOUS'` - requires manual review |
| **FAILED** | All retries exhausted or unrecoverable infrastructure error |
| **CANCELLED** | Explicitly cancelled by user or system |
| **DELETED** | File removed from system |

### 9.2 State Transitions

```
                     ┌─────────────┐
                    │  SUBMITTED  │
                    └──────┬──────┘
                           │ upload starts
                    ┌──────▼──────┐
                    │  UPLOADING  │
                    └──────┬──────┘
                           │ complete & verify integrity
                    ┌──────▼──────┐
                    │   ACCEPTED  │
                    └──────┬──────┘
                           │ queue for processing
                    ┌──────▼──────┐
                    │   QUEUED    │
                    └──────┬──────┘
                           │ worker claims job
                    ┌──────▼──────┐
                    │ IN_PROGRESS │
                    └───┬─────┬───┘
                        │     │
             processing │     │ worker lease expires
               succeeds │     │
                        │     ▼
                        │  ┌────────────────────────┐
                        │  │ recover_expired_leases()│
                        │  └───────────┬────────────┘
                        │              │
                        │       ┌──────┴──────┐
                        │       │             │
                        │ retries remain    retries exhausted
                        │       │             │
                        │       ▼             ▼
                        │  ┌────────────┐  ┌────────┐
                        │  │RETRY_PENDING│  │ FAILED │
                        │  └──────┬─────┘  └────────┘
                        │         │
                        │         │ worker claims again
                        │         ▼
                        │    IN_PROGRESS
                        │
                        ▼
               ┌──────────────────────┐
               │ DETERMINE JOB VERDICT│
               │ BENIGN / MALICIOUS / │
               │ UNKNOWN              │
               └──────────┬───────────┘
                          │
                 ┌────────┴────────┐
                 │                 │
             Successful       Failed/incomplete
             required work    scanner stages
                 │                 │
                 ▼                 ▼
            ┌───────────┐     ┌──────────┐
            │ COMPLETED │     │  FAILED  │
            └─────┬─────┘     └────┬─────┘
                  │                │
                  └───────┬────────┘
                          ▼
                    ┌───────────┐
                    │ TERMINAL  │
                    │  OUTCOME  │
                    └───────────┘

Job-level retry is initiated by expired worker lease recovery through
recover_expired_leases(). A transient scanner-stage error recorded
successfully through commit_job_results() does not independently
schedule a retry; it follows the documented job-result outcome rules.

**State Transition Logic (orthogonal dimensions):**

**LIFECYCLE_STATE Values with Semantics:**
- `SUBMITTED` → `UPLOADING` (upload in progress) → `ACCEPTED` (upload verified) → `QUEUED` (ready for scanning) → `IN_PROGRESS` (scan running) → `COMPLETED`/`FAILED`/`CANCELLED`
- `RETRY_PENDING` (intermediate state): Recovery result from expired lease during IN_PROGRESS. Non-terminal. Transitions to `IN_PROGRESS` for re-processing (when worker claims), or to `FAILED` if retries exhausted.
- `FAILED` (terminal): All retries exhausted or unrecoverable error. Sets `verdict = 'UNKNOWN'`, `completeness = 'PARTIAL'`.
- `COMPLETED` (terminal): Scan finished successfully. Triggers verdict determination based on findings and completeness.
- `CANCELLED` (terminal): User or system cancellation. Sets `verdict = 'UNKNOWN'`, `completeness = 'NOT_APPLICABLE'`.
- `DELETED` (terminal): File moved to deleted storage. No further processing.

**State Transitions:**
- `IN_PROGRESS` → `COMPLETED` with `completeness = 'COMPLETE'` or `'PARTIAL'`
- `IN_PROGRESS` → `FAILED` when retries exhausted or unrecoverable error
- `RETRY_PENDING` → `IN_PROGRESS` for re-processing by worker (worker claims RETRY_PENDING and transitions to IN_PROGRESS)
- `lifecycle_state = 'COMPLETED'` triggers verdict determination based on findings and completeness
- Verdict can be `BENIGN`, `MALICIOUS`, `SUSPICIOUS`, or `UNKNOWN` - independent of lifecycle state
- **CRITICAL:** `MALICIOUS` verdict can be recorded even when `completeness = 'PARTIAL'`

**Additional Terminal Paths:**
- **CANCELLED:** Can be triggered from `QUEUED`, `IN_PROGRESS`, or `RETRY_PENDING`. Sets `lifecycle_state = 'CANCELLED'`, `verdict = 'UNKNOWN'`, `completeness = 'NOT_APPLICABLE'`.

**Cancellation Persistence Status (UNSPECIFIED):**

- The architecture defines `CANCELLED` as a terminal lifecycle state but does not currently define an executable database persistence operation for this transition.
- No cancellation SQL UPDATE, database function/procedure, API endpoint, or transaction boundary is currently documented.
- When cancellation persistence is designed, the operation MUST set `lifecycle_state = 'CANCELLED'` and `completed_at` to the transaction timestamp within the same database transaction.
- This requirement defines the intended timestamp behavior only. It does not authorize or define a cancellation function, API, or implementation.
- Cancellation completeness semantics remain unresolved and are not changed by this correction.

- **FAILED:** Occurs when all retries exhausted or infrastructure error. Sets `lifecycle_state = 'FAILED'`, `verdict = 'UNKNOWN'`, `completeness = 'PARTIAL'`.
- **DELETED:** File moved to deleted storage. Terminal state after QUARANTINED restoration or expiration.

**Design Rules:**
- `BENIGN`: Requires `completeness = 'COMPLETE'` AND `verdict = 'BENIGN'` AND integrity verified
- `INFECTED` is deprecated as a single verdict state - use `verdict = 'MALICIOUS'` instead
- Severity (LOW/MEDIUM/HIGH/CRITICAL) is a **finding-level attribute**, not a job-level verdict
- HIGH/CRITICAL severity findings do NOT automatically imply `MALICIOUS` verdict
- `verdict = 'SUSPICIOUS'` indicates findings requiring manual review

---

## 10. Persistent Job Registration and Database Relationships

### 10.1 Database Schema (Architectural Proposal)

**This SQL is an architectural proposal, not production-ready.** Production schema requires security review, tenant constraints, and path sanitization.

**Core Tables:**

**PostgreSQL Extension Prerequisites (must be created before table creation):**
```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
```
- `btree_gist` is a contrib extension that provides GiST operator classes for data types that only support btree indexes (UUID, INTEGER). It enables the `WITH =` equality operator used in the `no_overlapping_ranges` EXCLUDE constraint.
- GiST (Generalized Search Tree) is a built-in PostgreSQL index access method for range and exclusion constraints. `btree_gist` is a separate contrib extension required for certain GiST operator classes.

**Table Creation Order:**
```sql
-- 1. Tenants table (root for all tenant isolation)
-- 2. Batches table (requires tenants FK)
-- 3. Scan jobs table (requires tenants and batches FKs)
-- 4. Results cache table (requires tenants FK)
-- 5. Scanner stage results (requires scan_jobs FK)
-- 6. Findings (requires scan_jobs FK)
-- 7. Upload sessions (requires tenants and scan_jobs FKs)
-- 8. Upload chunks (requires upload_sessions FK + btree_gist extension)
-- 9. Worker leases (requires scan_jobs FK + sequence for fencing)
-- 10. Staging files (requires tenants, upload_sessions, worker_leases FKs)

CREATE TABLE tenants (
    tenant_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE batches (
    batch_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id),
    name TEXT,
    total_files INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    status TEXT NOT NULL CHECK (status IN ('ACTIVE', 'COMPLETED', 'CANCELLED', 'FAILED')),
    
    -- Tenant isolation: batch_id alone is unique within tenant
    CONSTRAINT unique_tenant_batch UNIQUE (tenant_id, batch_id)
);

CREATE TABLE scan_jobs (
    job_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id),
    batch_id UUID,  -- Nullable to allow composite FK with tenant_id for tenant isolation
    idempotency_key TEXT NOT NULL,  -- Unique key provided by client for submission-level deduplication
    request_fingerprint TEXT NOT NULL,  -- Hash of request payload for submission idempotency
    file_path TEXT NOT NULL,  -- server-generated staging path
    file_hash TEXT NOT NULL,  -- SHA-256 hash for file deduplication and cache key
    file_size BIGINT NOT NULL,
    -- DEPRECATED: 'status' column is maintained only for legacy query compatibility.
    -- The orthogonal dimensions (lifecycle_state, completeness, verdict) are now AUTHORITATIVE.
    -- Migration strategy: New code queries lifecycle_state; existing 'status' values are
    -- mapped as follows during migration. After full client migration, 'status' column
    -- and its CHECK constraint will be removed.
    --
    -- STATUS (deprecated) → LIFECYCLE_STATE MAPPING:
    --   'SUBMITTED', 'UPLOADING', 'ACCEPTED', 'QUEUED', 'IN_PROGRESS'
    --     → Direct match to lifecycle_state values
    --   (scanner_stage_results.status uses 'RUNNING' ≡ scan_jobs.lifecycle_state 'IN_PROGRESS')
    --   'COMPLETED', 'FAILED', 'CANCELLED', 'DELETED'
    --     → Direct match to lifecycle_state values
    --   'RETRY_PENDING'
    --     → Maps to lifecycle_state = 'RETRY_PENDING'
    --
    -- STATUS OUTCOMES (deprecated, NOT valid lifecycle_state):
    --   'SCAN_ERROR' → lifecycle_state = 'FAILED' with error_message
    --   'CLEAN' → lifecycle_state = 'COMPLETED' with verdict = 'BENIGN'
    --   'INFECTED' → lifecycle_state = 'COMPLETED' with verdict = 'MALICIOUS'
    --   'INCOMPLETE' → lifecycle_state = 'COMPLETED' with completeness = 'PARTIAL'
    --   'REJECTED_SIZE_LIMIT' → lifecycle_state = 'CANCELLED' with error_message
    --   'REJECTED_FORMAT' → lifecycle_state = 'CANCELLED' with error_message
    --
    -- IMPORTANT: The orthogonal dimensions are the authoritative source for job state:
    --   lifecycle_state: Current processing stage
    --   completeness: Whether scan completed fully (COMPLETE/PARTIAL/UNKNOWN/NOT_APPLICABLE)
    --   verdict: Security determination (BENIGN/MALICIOUS/SUSPICIOUS/UNKNOWN)
    --
    status TEXT NOT NULL CHECK (status IN ('SUBMITTED','UPLOADING','ACCEPTED','QUEUED',
        'IN_PROGRESS','COMPLETED','FAILED','CANCELLED','DELETED',
        'RETRY_PENDING','SCAN_ERROR','CLEAN','INFECTED','INCOMPLETE',
        'REJECTED_SIZE_LIMIT','REJECTED_FORMAT')),
    -- Three orthogonal dimensions (AUTHORITATIVE):
    -- lifecycle_state: Job's current processing stage (separate from verdict)
    -- completeness: Scan completion status (COMPLETE/PARTIAL/UNKNOWN/NOT_APPLICABLE)
    -- verdict: Security determination independent of severity (BENIGN/MALICIOUS/SUSPICIOUS/UNKNOWN)
    lifecycle_state TEXT NOT NULL DEFAULT 'SUBMITTED' CHECK (lifecycle_state IN ('SUBMITTED', 'UPLOADING', 'ACCEPTED', 'QUEUED', 'IN_PROGRESS', 'RETRY_PENDING', 'COMPLETED', 'FAILED', 'CANCELLED', 'DELETED')),
    completeness TEXT NOT NULL DEFAULT 'UNKNOWN' CHECK (completeness IN ('COMPLETE', 'PARTIAL', 'UNKNOWN', 'NOT_APPLICABLE')),
    verdict TEXT NOT NULL DEFAULT 'UNKNOWN' CHECK (verdict IN ('BENIGN', 'MALICIOUS', 'SUSPICIOUS', 'UNKNOWN')),
    retry_count INTEGER DEFAULT 0,  -- Number of retries already consumed
    max_retries INTEGER DEFAULT 3,  -- Maximum retries allowed (excluding initial attempt)
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    submitted_at TIMESTAMP WITH TIME ZONE,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    -- Intended semantics: set on COMPLETED, FAILED, or successfully persisted CANCELLED;
    -- clear on RETRY_PENDING or IN_PROGRESS. These semantics do not implement the transitions.
    
    CONSTRAINT unique_idempotency_key_per_tenant UNIQUE (tenant_id, idempotency_key),
    CONSTRAINT unique_tenant_job UNIQUE (tenant_id, job_id),  -- Required for composite FKs from worker_leases and staging_files
    CONSTRAINT valid_request_fingerprint CHECK (request_fingerprint IS NOT NULL),
    CONSTRAINT positive_retries CHECK (retry_count >= 0),
    CONSTRAINT positive_max_retries CHECK (max_retries >= 0),  -- FIX: ensures max_retries >= 0
    CONSTRAINT valid_file_hash CHECK (file_hash IS NOT NULL AND LENGTH(file_hash) = 64)  -- SHA-256 hex
);

-- Tenant-isolated batch reference via composite foreign key
-- Requires batches to have UNIQUE (tenant_id, batch_id) - see constraint above
ALTER TABLE scan_jobs ADD CONSTRAINT fk_scan_jobs_batch_tenant
    FOREIGN KEY (tenant_id, batch_id) REFERENCES batches(tenant_id, batch_id)
    ON DELETE SET NULL (batch_id)  -- Preserve tenant isolation on batch deletion
    DEFERRABLE INITIALLY IMMEDIATE;

-- Separate results cache for atomic reuse
-- Cache key: file_hash + tenant_id + scan_profile_fingerprint + scanner_engine + versions + config
-- scan_profile_fingerprint = canonical hash of scan request parameters (engine, versions, policy, timeout)
CREATE TABLE scan_results_cache (
    file_hash TEXT NOT NULL,
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id),
    scan_profile_fingerprint TEXT NOT NULL,  -- Hash of canonical scan parameters for cache compatibility
    scanner_engine TEXT NOT NULL,
    scanner_version TEXT NOT NULL,
    signature_version TEXT NOT NULL,
    yara_rule_version TEXT NOT NULL,
    ml_model_version TEXT NOT NULL,
    config_hash TEXT NOT NULL,
    verdict TEXT NOT NULL CHECK (verdict IN ('BENIGN', 'MALICIOUS', 'SUSPICIOUS', 'UNKNOWN')),
    findings_summary JSONB,
    metadata_jsonb JSONB,
    cached_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,
    
    PRIMARY KEY (file_hash, tenant_id, scan_profile_fingerprint, scanner_engine, scanner_version, 
                 signature_version, yara_rule_version, ml_model_version, config_hash)
);

CREATE TABLE scanner_stage_results (
    stage_result_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL,
    tenant_id UUID NOT NULL,  -- Required for tenant isolation via RLS
    staging_id UUID REFERENCES staging_files(staging_id),  -- Links to the primary file being scanned
    scanner_engine TEXT NOT NULL,
    stage_order INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED')),
    error_message TEXT,
    result_data JSONB,
    start_time TIMESTAMP WITH TIME ZONE,
    end_time TIMESTAMP WITH TIME ZONE,
    execution_time_ms INTEGER,
    scan_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    CONSTRAINT fk_stage_results_tenant_job
        FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_stage_results_staging
        FOREIGN KEY (tenant_id, staging_id) REFERENCES staging_files(tenant_id, staging_id)
        ON DELETE SET NULL  -- Allow results to persist after file deletion for audit
);

CREATE TABLE findings (
    finding_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL,
    tenant_id UUID NOT NULL,  -- Required for tenant isolation via RLS
    staging_id UUID,  -- Optional link to source file (NULLABLE for aggregated findings)
    scanner_engine TEXT NOT NULL,
    finding_type TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    description TEXT NOT NULL,
    file_offset BIGINT,
    bytes_affected BIGINT,
    detection_data JSONB NOT NULL,
    disposition JSONB,  -- JSONB field for audit disposition (replaces deprecated is_false_positive)
    confidence_score NUMERIC,
    discovered_at TIMESTAMP WITH TIME ZONE NOT NULL,

    CONSTRAINT chk_findings_confidence_range
        CHECK (confidence_score IS NULL OR confidence_score BETWEEN 0 AND 1),

    CONSTRAINT chk_findings_detection_data_object
        CHECK (jsonb_typeof(detection_data) = 'object'),

    CONSTRAINT chk_findings_file_offset_nonnegative
        CHECK (file_offset IS NULL OR file_offset >= 0),

    CONSTRAINT chk_findings_bytes_affected_nonnegative
        CHECK (bytes_affected IS NULL OR bytes_affected >= 0),
    
    CONSTRAINT fk_findings_tenant_job
        FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_findings_staging
        FOREIGN KEY (tenant_id, staging_id) REFERENCES staging_files(tenant_id, staging_id)
        ON DELETE SET NULL  -- Allow findings to persist after file deletion for audit
);

CREATE TABLE upload_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    job_id UUID,
    session_token TEXT NOT NULL UNIQUE,
    file_path TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    expected_file_size BIGINT NOT NULL,
    expected_file_hash TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('ACTIVE', 'COMPLETED', 'EXPIRED', 'CANCELLED')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    last_chunk_received_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    
    CONSTRAINT valid_session_lifetime CHECK (expires_at > created_at),
    CONSTRAINT fk_upload_sessions_tenant FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    CONSTRAINT fk_upload_sessions_tenant_job 
        FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id)
        ON DELETE SET NULL (job_id)  -- Preserve tenant isolation by nulling only job_id
);
-- FIX: Add UNIQUE constraint for composite FK from upload_chunks
-- This allows upload_chunks to use (tenant_id, session_id) as a composite FK
ALTER TABLE upload_sessions ADD CONSTRAINT unique_tenant_session UNIQUE (tenant_id, session_id);

-- FIX: tenant_id is REQUIRED for upload_chunks RLS protection (not inherited via FK)
-- tenant_id is derived from upload_sessions for tenant isolation
CREATE TABLE upload_chunks (
    chunk_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES upload_sessions(session_id),
    tenant_id UUID NOT NULL,  -- Denormalized from upload_sessions for RLS and composite FK
    chunk_index INTEGER NOT NULL,
    chunk_offset BIGINT NOT NULL,
    chunk_size INTEGER NOT NULL,
    chunk_checksum TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    received_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_verified BOOLEAN DEFAULT FALSE,
    verification_error TEXT,
    
    CONSTRAINT unique_chunk_per_session UNIQUE (session_id, chunk_index),
    -- Prevent overlapping byte ranges within a session using GiST EXCLUDE constraint
    -- Requires: CREATE EXTENSION btree_gist;
    -- btree_gist provides GiST operator class for UUID equality (WITH =) via gist__uuid_ops
    -- For int8range, GiST uses built-in gist__int8_ops operator class (range overlap &&)
    -- Note: GiST is a built-in PostgreSQL extension; btree_gist is an optional contrib extension
    CONSTRAINT no_overlapping_ranges EXCLUDE USING gist (
        session_id WITH =,
        int8range(chunk_offset, chunk_offset + chunk_size, '[)') WITH &&
    ),
    -- Chunk file size validation enforcement:
    -- PostgreSQL CHECK constraints do not support subqueries referencing other tables.
    -- Application code MUST validate chunk_offset + chunk_size <= session.expected_file_size
    -- before inserting chunks. This prevents a chunk from extending past the declared file size.
    CONSTRAINT positive_chunk_size CHECK (chunk_size > 0),
    CONSTRAINT valid_chunk_offset CHECK (chunk_offset >= 0),
    CONSTRAINT fk_upload_chunks_tenant_session
        FOREIGN KEY (tenant_id, session_id) REFERENCES upload_sessions(tenant_id, session_id)
        ON DELETE CASCADE
);

CREATE SEQUENCE lease_version_seq START 1;

CREATE TABLE worker_leases (
    lease_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    -- job_id is NOT NULL but has no single-column FK for tenant isolation
    -- The composite FK (tenant_id, job_id) ensures tenant/job consistency
    -- RLS policies enforce tenant isolation at query time
    job_id UUID NOT NULL,
    tenant_id UUID NOT NULL,  -- Denormalized for tenant-isolated lease queries
    worker_id TEXT NOT NULL,
    worker_node TEXT NOT NULL,
    lease_start TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT clock_timestamp(),
    lease_expiry TIMESTAMP WITH TIME ZONE NOT NULL,
    heartbeat_timestamp TIMESTAMP WITH TIME ZONE DEFAULT clock_timestamp(),
    attempt_number INTEGER NOT NULL DEFAULT 1,
    claim_timestamp TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT clock_timestamp(),
    lease_version BIGINT NOT NULL DEFAULT nextval('lease_version_seq'),  -- Fencing token from sequence for monotonicity
    lease_status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (lease_status IN ('ACTIVE', 'EXPIRED', 'RELEASED', 'RECLAIMED')),
    
    -- One active lease per job enforced by partial UNIQUE index below
    CONSTRAINT valid_lease_duration CHECK (lease_expiry > lease_start),
    CONSTRAINT reasonable_attempt_number CHECK (attempt_number > 0),
    -- Composite FK enforces tenant isolation and referential integrity
    CONSTRAINT fk_worker_leases_tenant_job
        FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id)
        ON DELETE CASCADE
);

-- Partial unique index for one active lease per job (must be created after table exists)
CREATE UNIQUE INDEX unique_active_lease_idx ON worker_leases(job_id) WHERE lease_status = 'ACTIVE';

CREATE TABLE staging_files (
    staging_id UUID DEFAULT gen_random_uuid(),  -- Not PK, allows composite unique
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id),
    session_id UUID REFERENCES upload_sessions(session_id),
    job_id UUID,  -- Nullable, FK via composite (tenant_id, job_id) for tenant isolation
    staging_token TEXT NOT NULL UNIQUE,
    storage_path TEXT NOT NULL,
    original_filename TEXT,
    mime_type TEXT,
    file_size BIGINT NOT NULL,
    file_hash TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'UPLOADING', 'SCANNED', 'CLEANED', 'QUARANTINED', 'EXPIRED', 'DELETED')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,
    cleanup_reason TEXT,
    lease_id UUID,  -- Reference to active lease while file is being processed
    
    PRIMARY KEY (tenant_id, staging_id),  -- Composite PK for tenant isolation
    CONSTRAINT valid_staging_lifetime CHECK (expires_at > created_at),
    CONSTRAINT unique_storage_path UNIQUE (storage_path),
    -- Tenant-isolated staging file to job reference (replaces redundant single-column job_id FK)
    -- Allows NULL job_id while ensuring tenant isolation via composite FK
    -- ON DELETE SET NULL (job_id) - tenant_id is NOT NULL and must remain intact
    CONSTRAINT fk_staging_files_tenant_job
        FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id)
        ON DELETE SET NULL (job_id),
    -- Lease reference for tracking file processing ownership
    CONSTRAINT fk_staging_files_lease
        FOREIGN KEY (lease_id) REFERENCES worker_leases(lease_id)
        ON DELETE SET NULL
);

-- Required indexes for performance
-- Note: UNIQUE constraints automatically create indexes for their columns.
-- Composite PKs create indexes on (col1, col2, ...) - individual column indexes not auto-created.
-- For scan_results_cache: PK starts with file_hash, so tenant_id index is needed for tenant-only lookups.
CREATE INDEX idx_upload_sessions_tenant_status ON upload_sessions(tenant_id, status);
CREATE INDEX idx_upload_sessions_token ON upload_sessions(session_token);
CREATE INDEX idx_upload_chunks_session_index ON upload_chunks(session_id, chunk_index);
CREATE INDEX idx_scan_jobs_tenant_status ON scan_jobs(tenant_id, status);
-- Partial index for idempotency key only on active job states (supports quick lookup)
CREATE INDEX idx_scan_jobs_idempotency ON scan_jobs(idempotency_key) WHERE status IN ('SUBMITTED', 'UPLOADING', 'ACCEPTED', 'QUEUED');
CREATE INDEX idx_worker_leases_expiry ON worker_leases(lease_expiry);
CREATE INDEX idx_findings_job_scanner ON findings(job_id, scanner_engine);
CREATE INDEX idx_scanner_stage_results_job_stage ON scanner_stage_results(job_id, stage_order);
-- Index on tenant_id for tenant-based cache lookups (PK starts with file_hash, not tenant_id)
CREATE INDEX idx_scan_results_cache_tenant ON scan_results_cache(tenant_id);
CREATE INDEX idx_staging_files_tenant_status ON staging_files(tenant_id, status);
```

**Worker Lease Lifecycle:**
The `worker_leases` table supports the following lifecycle:

| State | Condition | Transition |
|-------|-----------|------------|
| **ACTIVE** | Lease just claimed, heartbeat monitoring ongoing | → EXPIRED (timeout) or → RELEASED (completion) |
| **EXPIRED** | lease_expiry passed without heartbeat | → RETRY_PENDING (if retries remain) or → FAILED (if exhausted) |
| **RELEASED** | Job completed successfully or cancelled | Terminal (historical record) |
| **RECLAIMED** | Expired lease detected by recovery process | Job transitions to RETRY_PENDING or FAILED |

**Monotonic Lease Fencing Token:**
- `lease_version` is a globally monotonic fencing token generated by a PostgreSQL sequence (`nextval('lease_version_seq')`). Each new lease receives a token greater than all previous leases.
- Sequence gaps are acceptable and ensure safe concurrency without race conditions.
- Result commits must validate: `lease_version` matches, `worker_id` matches, `lease_status = 'ACTIVE'`, and `lease_expiry > clock_timestamp()` - all in a single transaction.

**Retry Semantics:**
- `retry_count` = number of retries already consumed (starts at 0).
- `max_retries` = maximum number of retries allowed, excluding the initial attempt (defaults to 3).
- `attempt_number` = current attempt number, starting at 1 for the first attempt.
- Therefore: `next_attempt_number = retry_count + 1`.
- When an attempt expires and `retry_count < max_retries`: increment `retry_count` and transition job to `RETRY_PENDING`.
- When `retry_count >= max_retries`: job transitions to `FAILED` (lifecycle_state) with `completeness = 'PARTIAL'` and `verdict = 'UNKNOWN'`.

**Expired Lease Handling Before Job Claiming:**
Jobs in `RETRY_PENDING` state are eligible for claiming, but only if they don't already have an active lease. The `unique_active_lease_idx` partial index ensures only one worker can hold an ACTIVE lease per job. If a worker's lease expires, the recovery process transitions the job to `RETRY_PENDING` (if retries remain) or `FAILED` (if exhausted). Workers claiming from `QUEUED` or `RETRY_PENDING` states need not check `expires_at` - the schema has no such column.

**Atomic Worker Claim and Lease Creation:**
```sql
-- Executable PL/pgSQL function: claim_worker_leases(num_jobs integer, worker_id text, worker_node text, lease_duration interval)
-- Requires: CREATE EXTENSION IF NOT EXISTS pgcrypto;
-- Returns: SETOF worker_leases (the created leases)
CREATE OR REPLACE FUNCTION claim_worker_leases(
    num_jobs integer DEFAULT 1,
    p_worker_id text DEFAULT NULL,
    p_worker_node text DEFAULT NULL,
    lease_duration interval DEFAULT INTERVAL '5 minutes'
) RETURNS SETOF worker_leases
LANGUAGE plpgsql
AS $function$
DECLARE
    v_lease_id uuid;
    v_claimed_job record;
    v_lease worker_leases%ROWTYPE;
    v_current_time timestamp := clock_timestamp();
BEGIN
    -- Step 0: Validate required parameters
    IF p_worker_id IS NULL OR p_worker_node IS NULL THEN
        RAISE EXCEPTION 'claim_worker_leases: p_worker_id and p_worker_node are required parameters';
    END IF;
    IF num_jobs < 1 THEN
        RAISE EXCEPTION 'claim_worker_leases: num_jobs must be >= 1';
    END IF;
    
    -- Step 1: Select eligible jobs and lock them atomically
    -- Uses FOR UPDATE SKIP LOCKED to prevent race conditions
    -- Joins with worker_leases to exclude jobs with ACTIVE leases
    FOR v_claimed_job IN
        SELECT j.job_id, j.tenant_id, j.retry_count, j.max_retries
        FROM scan_jobs j
        LEFT JOIN worker_leases wl ON wl.job_id = j.job_id AND wl.lease_status = 'ACTIVE'
        WHERE j.lifecycle_state IN ('QUEUED', 'RETRY_PENDING')
          AND wl.job_id IS NULL  -- No active lease exists
        ORDER BY j.created_at
        FOR UPDATE SKIP LOCKED
        LIMIT num_jobs
    LOOP
        -- Step 2: Update job to IN_PROGRESS with orthogonal dimensions
        UPDATE scan_jobs 
        SET lifecycle_state = 'IN_PROGRESS',
            started_at = clock_timestamp(),
            completed_at = NULL
        WHERE job_id = v_claimed_job.job_id 
          AND lifecycle_state IN ('QUEUED', 'RETRY_PENDING');
        
        -- Skip if UPDATE affected 0 rows (status changed by another worker)
        IF NOT FOUND THEN
            CONTINUE;
        END IF;
        
        -- Step 3: Calculate next attempt number
        -- attempt_number = retry_count + 1 (retry_count is zero-indexed)
        v_current_time := clock_timestamp();
        v_lease.attempt_number := COALESCE(v_claimed_job.retry_count, 0) + 1;
        
        -- Step 4: Insert lease record with all required fields
        v_lease.job_id := v_claimed_job.job_id;
        v_lease.tenant_id := v_claimed_job.tenant_id;
        v_lease.worker_id := p_worker_id;
        v_lease.worker_node := p_worker_node;
        v_lease.lease_start := v_current_time;
        v_lease.lease_expiry := v_current_time + lease_duration;
        v_lease.heartbeat_timestamp := v_current_time;
        v_lease.claim_timestamp := v_current_time;
        v_lease.lease_status := 'ACTIVE';
        v_lease.lease_version := nextval('lease_version_seq');  -- Generated from sequence
        v_lease.error_message := NULL;
        
        -- Step 4: Insert lease record with all required fields
        -- lease_id uses DEFAULT gen_random_uuid() - no need to specify
        INSERT INTO worker_leases 
            (job_id, tenant_id, worker_id, worker_node, 
             lease_start, lease_expiry, heartbeat_timestamp, claim_timestamp,
             attempt_number, lease_version, lease_status, error_message)
        VALUES (
            v_lease.job_id, v_lease.tenant_id, v_lease.worker_id, v_lease.worker_node,
            v_lease.lease_start, v_lease.lease_expiry, v_lease.heartbeat_timestamp, v_lease.claim_timestamp,
            v_lease.attempt_number, v_lease.lease_version, v_lease.lease_status, v_lease.error_message
        )
        RETURNING * INTO v_lease;
        
        -- Return the created lease
        RETURN NEXT v_lease;
    END LOOP;
END;
$function$;
```

**Explanation:**
- This function atomically selects eligible jobs, locks them with `FOR UPDATE SKIP LOCKED`, and transitions their `lifecycle_state` to `IN_PROGRESS`, then creates lease records.
- Jobs with an existing `ACTIVE` lease are excluded via the LEFT JOIN and `wl.job_id IS NULL` condition.
- Eligibility includes both `QUEUED` jobs (never attempted) and `RETRY_PENDING` jobs (previous attempts failed but retries remain).
- The authoritative state transition is from `lifecycle_state IN ('QUEUED', 'RETRY_PENDING')` to `lifecycle_state = 'IN_PROGRESS'`.
- If the function fails or rolls back, the transaction is aborted and no jobs are claimed.
- The `unique_active_lease_idx` partial unique index prevents multiple ACTIVE leases per job, enforcing the one-lease-per-job constraint.
- `lease_version` is auto-generated from the sequence, providing a monotonic fencing token.
- `attempt_number` is calculated as `retry_count + 1` per the defined retry semantics.
- **FIX:** INSERT uses explicit column list (omitting lease_id which uses DEFAULT gen_random_uuid()). RETURNING clause captures the full inserted row including the generated lease_id.

**Where `FOR UPDATE SKIP LOCKED` is Appropriate:**
- For batch job selection from a queue: `SELECT job_id FROM scan_jobs WHERE lifecycle_state = 'QUEUED' FOR UPDATE SKIP LOCKED LIMIT 10;`
- Each worker atomically locks and transitions its assigned jobs to `IN_PROGRESS` lifecycle_state.
- The lease is created in the same transaction to ensure atomicity.

**Worker Fencing and Stale Lease Protection for Result Commits:**

The following PL/pgSQL function handles result commit with proper fencing validation:

```sql
-- Executable PL/pgSQL function: commit_job_results
-- Parameters are passed explicitly; the function validates all fence conditions
-- Returns: void (or could return status message)
-- Errors cause transaction rollback (see transaction semantics below)
-- MALICIOUS verdict (derived from HIGH/CRITICAL severity shortcut) is assigned before any stage-completion check so that
-- HIGH/CRITICAL findings are never suppressed by incomplete or failed stages.
-- Severity levels are: LOW, MEDIUM, HIGH, CRITICAL (NO MALICIOUS severity at finding level).
-- Job-level verdicts: BENIGN, MALICIOUS, SUSPICIOUS, UNKNOWN.
CREATE OR REPLACE FUNCTION commit_job_results(
    p_job_id uuid,
    p_tenant_id uuid,
    p_lease_id uuid,
    p_worker_id text,
    p_lease_version bigint,
    p_scanner_engine text,
    p_stage_order integer,
    p_results_data jsonb,
    p_findings jsonb,  -- Required JSONB array of normalized Structure B findings; use [] when empty
    p_staging_id uuid DEFAULT NULL  -- Optional: primary staging file being scanned
) RETURNS void
LANGUAGE plpgsql
AS $function$
DECLARE
    v_current_time timestamp;
    v_emitted_at timestamptz;
    v_has_high_or_critical boolean;
    v_required_stages integer := 1;  -- Configurable: number of required scanner stages
    v_completed_stages integer;
    v_failed_stages integer;
    v_job_status text;
    v_lease_status text;
    v_actual_tenant_id uuid;
    v_staging_id uuid;  -- Resolved staging_id for stage result linkage

    v_lease_id uuid;
    v_lease_tenant_id uuid;
    v_worker_id text;
    v_lease_version bigint;
    v_lease_expiry timestamp with time zone;
    v_affected_rows integer;
BEGIN
    
    v_current_time := clock_timestamp();

    -- Validate the complete Structure A execution envelope.
    IF p_results_data IS NULL
       OR jsonb_typeof(p_results_data) IS DISTINCT FROM 'object' THEN
        RAISE EXCEPTION 'p_results_data must be a valid Structure A JSON object'
            USING ERRCODE = '22023';
    END IF;

    IF jsonb_typeof(p_results_data->'provenance') IS DISTINCT FROM 'object' THEN
        RAISE EXCEPTION 'Structure A provenance must be a JSON object'
            USING ERRCODE = '22023';
    END IF;

    IF jsonb_typeof(p_results_data->'provenance'->'emitted_at') IS DISTINCT FROM 'string' THEN
        RAISE EXCEPTION 'Structure A provenance.emitted_at is required and must be a string'
            USING ERRCODE = '22023';
    END IF;

    -- Require an explicit timezone: Z or a numeric UTC offset.
    IF (p_results_data->'provenance'->>'emitted_at')
       !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}([.][0-9]+)?(Z|[+-][0-9]{2}:[0-9]{2})$' THEN
        RAISE EXCEPTION 'Structure A provenance.emitted_at must include an explicit timezone (Z or UTC offset)'
            USING ERRCODE = '22007';
    END IF;
    v_emitted_at := (p_results_data->'provenance'->>'emitted_at')::timestamptz;

    -- Validate normalized Structure B findings input.
    IF p_findings IS NULL
       OR jsonb_typeof(p_findings) IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'p_findings must be a JSON array (use [] when there are no findings)'
            USING ERRCODE = '22023';
    END IF;

    -- Ensure every Structure B array element is a JSON object.
    IF EXISTS (
        SELECT 1
        FROM jsonb_array_elements(p_findings) AS finding(item)
        WHERE jsonb_typeof(finding.item) IS DISTINCT FROM 'object'
    ) THEN
        RAISE EXCEPTION 'Every p_findings element must be a JSON object'
            USING ERRCODE = '22023';
    END IF;

    -- Validate required Structure B fields.
    IF EXISTS (
        SELECT 1
        FROM jsonb_array_elements(p_findings) AS finding(item)
        WHERE
            jsonb_typeof(finding.item->'evidence_id') IS DISTINCT FROM 'string'
            OR NULLIF(BTRIM(finding.item->>'evidence_id'), '') IS NULL
            OR jsonb_typeof(finding.item->'finding_type') IS DISTINCT FROM 'string'
            OR NULLIF(BTRIM(finding.item->>'finding_type'), '') IS NULL
            OR jsonb_typeof(finding.item->'severity') IS DISTINCT FROM 'string'
            OR finding.item->>'severity' NOT IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')
            OR jsonb_typeof(finding.item->'description') IS DISTINCT FROM 'string'
            OR NULLIF(BTRIM(finding.item->>'description'), '') IS NULL
            OR jsonb_typeof(finding.item->'detection_data') IS DISTINCT FROM 'object'
    ) THEN
        RAISE EXCEPTION 'Each finding must contain valid evidence_id, finding_type, severity, description, and detection_data fields'
            USING ERRCODE = '22023';
    END IF;

    -- Validate evidence_id as a UUID.
    IF EXISTS (
        SELECT 1
        FROM jsonb_array_elements(p_findings) AS finding(item)
        WHERE
            (finding.item->>'evidence_id') !~
            '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
    ) THEN
        RAISE EXCEPTION 'Every finding evidence_id must be a valid UUID'
            USING ERRCODE = '22023';
    END IF;

    -- Validate optional Structure B confidence.
    IF EXISTS (
        SELECT 1
        FROM jsonb_array_elements(p_findings) AS finding(item)
        WHERE
            finding.item ? 'confidence'
            AND jsonb_typeof(finding.item->'confidence')
                IS DISTINCT FROM 'number'
            AND jsonb_typeof(finding.item->'confidence')
                IS DISTINCT FROM 'null'
    ) THEN
        RAISE EXCEPTION 'Finding confidence must be a JSON number or null'
            USING ERRCODE = '22023';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM jsonb_array_elements(p_findings) AS finding(item)
        WHERE
            jsonb_typeof(finding.item->'confidence') = 'number'
            AND (
                (finding.item->>'confidence')::numeric < 0
                OR (finding.item->>'confidence')::numeric > 1
            )
    ) THEN
        RAISE EXCEPTION 'Finding confidence must be between 0 and 1'
            USING ERRCODE = '22023';
    END IF;

    -- Validate optional Structure B integer fields.
    IF EXISTS (
        SELECT 1
        FROM jsonb_array_elements(p_findings) AS finding(item)
        WHERE
            (
                finding.item ? 'file_offset'
                AND jsonb_typeof(finding.item->'file_offset')
                    IS DISTINCT FROM 'number'
                AND jsonb_typeof(finding.item->'file_offset')
                    IS DISTINCT FROM 'null'
            )
            OR
            (
                finding.item ? 'bytes_affected'
                AND jsonb_typeof(finding.item->'bytes_affected')
                    IS DISTINCT FROM 'number'
                AND jsonb_typeof(finding.item->'bytes_affected')
                    IS DISTINCT FROM 'null'
            )
    ) THEN
        RAISE EXCEPTION 'file_offset and bytes_affected must be JSON integers or null'
            USING ERRCODE = '22023';
    END IF;

    -- Reject fractional values and BIGINT overflow.
    IF EXISTS (
        SELECT 1
        FROM jsonb_array_elements(p_findings) AS finding(item)
        WHERE
            (
                jsonb_typeof(finding.item->'file_offset') = 'number'
                AND (
                    (finding.item->>'file_offset')::numeric
                        <> TRUNC((finding.item->>'file_offset')::numeric)
                    OR (finding.item->>'file_offset')::numeric < 0
                    OR (finding.item->>'file_offset')::numeric
                        > 9223372036854775807
                )
            )
            OR
            (
                jsonb_typeof(finding.item->'bytes_affected') = 'number'
                AND (
                    (finding.item->>'bytes_affected')::numeric
                        <> TRUNC((finding.item->>'bytes_affected')::numeric)
                    OR (finding.item->>'bytes_affected')::numeric < 0
                    OR (finding.item->>'bytes_affected')::numeric
                        > 9223372036854775807
                )
            )
    ) THEN
        RAISE EXCEPTION 'file_offset and bytes_affected must be non-negative whole numbers within BIGINT range'
            USING ERRCODE = '22023';
    END IF;

    
    
    -- Step 1: LOCK SCANNING ORDER: scan_jobs BEFORE worker_leases (prevents deadlocks with recover_expired_leases)
    -- Use explicit column list in SELECT for clarity
    -- Note: attempt_number is in worker_leases, not scan_jobs - retrieve it from lease after locking
    SELECT j.lifecycle_state, j.tenant_id
    INTO v_job_status, v_actual_tenant_id
    FROM scan_jobs j
    WHERE j.job_id = p_job_id 
      AND j.lifecycle_state = 'IN_PROGRESS'
    FOR UPDATE;
    
    -- Validate job exists and is in IN_PROGRESS state (first SELECT must succeed)
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Job % not in IN_PROGRESS state', p_job_id USING ERRCODE = 'invalid_state';
    END IF;
    
    -- Validate tenant isolation
    IF v_actual_tenant_id != p_tenant_id THEN
        RAISE EXCEPTION 'Tenant isolation violation: job % belongs to tenant %, not %', 
            p_job_id, v_actual_tenant_id, p_tenant_id USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    
    -- Resolve staging_id: use passed parameter, or look up from job's associated staging file
    -- staging_id resolution order: 1) explicit parameter, 2) from job's batch, 3) from upload session
    IF p_staging_id IS NOT NULL THEN
        v_staging_id := p_staging_id;
    ELSE
        -- Try to resolve from staging_files where job_id matches
        -- NOT FOUND is acceptable - staging_id is optional
        SELECT staging_id INTO v_staging_id
        FROM staging_files 
        WHERE job_id = p_job_id
        LIMIT 1;
    END IF;
    
    
    -- Step 2: LOCK THE EXACT LEASE (same order as Step 1)
    SELECT lease_status, lease_id, tenant_id, worker_id, lease_version, lease_expiry
    INTO v_lease_status, v_lease_id, v_lease_tenant_id, v_worker_id, v_lease_version, v_lease_expiry
    FROM worker_leases
    WHERE lease_id = p_lease_id 
      AND job_id = p_job_id 
      AND tenant_id = p_tenant_id
      AND lease_status = 'ACTIVE'
    FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'No active lease found for job % and lease %',
            p_job_id, p_lease_id
            USING ERRCODE = 'lock_not_available';
    END IF;
    
    -- Update timestamp after locks to minimize race window
    v_current_time := clock_timestamp();
    
    -- Step 3: Re-check all fence conditions after acquiring locks
    IF v_lease_status != 'ACTIVE' THEN
        RAISE EXCEPTION 'Lease % not in ACTIVE state', p_lease_id USING ERRCODE = 'lock_not_available';
    END IF;
    IF v_lease_version != p_lease_version THEN
        RAISE EXCEPTION 'Stale lease version: expected %, got % for lease %', 
            p_lease_version, v_lease_version, p_lease_id USING ERRCODE = 'invalid_transaction_state';
    END IF;
    IF v_worker_id != p_worker_id THEN
        RAISE EXCEPTION 'Lease % not owned by worker %', p_lease_id, p_worker_id USING ERRCODE = 'invalid_authorization';
    END IF;
    IF v_lease_expiry <= v_current_time THEN
        RAISE EXCEPTION 'Lease % expired at %', p_lease_id, v_lease_expiry USING ERRCODE = 'serialization_failure';
    END IF;
    
    -- Step 4: Insert scanner stage result (with optional staging_id linkage)
    INSERT INTO scanner_stage_results (tenant_id, job_id, staging_id, scanner_engine, stage_order, status, result_data, start_time, end_time, execution_time_ms)
        VALUES (p_tenant_id, p_job_id, v_staging_id, p_scanner_engine, p_stage_order, 'COMPLETED', p_results_data,
         v_current_time - INTERVAL '1 minute', v_current_time, 60000);
    
    -- Step 5: Insert findings if any (with optional staging_id linkage)
    -- NOTE: severity CHECK constraint allows only ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') - NO MALICIOUS
    -- Findings include file_offset for precise location; staging_id links to source file
    
    INSERT INTO findings (
        finding_id,
        tenant_id,
        job_id,
        staging_id,
        scanner_engine,
        finding_type,
        severity,
        description,
        confidence_score,
        file_offset,
        bytes_affected,
        detection_data,
        discovered_at
    )
    SELECT
        (item->>'evidence_id')::uuid,
        p_tenant_id,
        p_job_id,
        v_staging_id,
        p_scanner_engine,
        (item->>'finding_type')::text,
        (item->>'severity')::text,
        (item->>'description')::text,
        (item->>'confidence')::numeric,
        (item->>'file_offset')::bigint,
        (item->>'bytes_affected')::bigint,
        item->'detection_data',
        v_emitted_at
    FROM jsonb_array_elements(p_findings) AS item;
    
    
    -- Step 6: Check for HIGH or CRITICAL severity findings (MALICIOUS is NOT a valid severity per findings table)
    SELECT EXISTS (
        SELECT 1 FROM findings 
        WHERE job_id = p_job_id AND severity IN ('HIGH', 'CRITICAL')
    ) INTO v_has_high_or_critical;
    
    -- Count completed and failed stages
    -- NOTE: Counting filters ONLY by job_id with no attempt-specific identifier.
    -- Retry-attempt isolation is DEFERRED (see Section 8.4.1). Historical stage results
    -- from previous retry attempts may incorrectly count toward current attempt completeness.
    SELECT 
        COUNT(*) FILTER (WHERE status = 'COMPLETED'),
        COUNT(*) FILTER (WHERE status = 'FAILED')
    INTO v_completed_stages, v_failed_stages
    FROM scanner_stage_results 
    WHERE job_id = p_job_id;
    
    -- Step 7: Update job status with orthogonal dimensions
    -- CRITICAL: BENIGN requires ALL required stages completed + completeness = 'COMPLETE'
    -- verdict = 'BENIGN' requires successful completion + integrity verification
    -- SECURITY INVARIANT: HIGH/CRITICAL severity shortcut triggers MALICIOUS verdict and is preserved
    -- even when scanner stages fail or required-stage counts are incomplete.
    -- The malicious-verdict check MUST run before any incomplete-stage failure path,
    -- otherwise operational failure paths could suppress the security verdict.
    IF v_has_high_or_critical THEN
        -- SECURITY: MALICIOUS verdict takes precedence over stage failures
        -- An operational FAILURE or incomplete stage count does not downgrade findings with HIGH/CRITICAL severity
        -- lifecycle_state reflects operational issue, but verdict = MALICIOUS preserves security evidence
        UPDATE scan_jobs 
        SET lifecycle_state = CASE WHEN v_failed_stages > 0 OR v_completed_stages < v_required_stages THEN 'FAILED' ELSE 'COMPLETED' END,
            completeness = CASE WHEN v_failed_stages > 0 OR v_completed_stages < v_required_stages THEN 'PARTIAL' ELSE 'COMPLETE' END,
            verdict = 'MALICIOUS',
            completed_at = v_current_time,
            error_message = CASE WHEN v_failed_stages > 0 OR v_completed_stages < v_required_stages THEN 'Scanner stages incomplete or failed with HIGH/CRITICAL findings detected' ELSE NULL END
        WHERE job_id = p_job_id;
    ELSIF v_completed_stages < v_required_stages THEN
        -- Incomplete required stages, no HIGH/CRITICAL findings: record operational failure with durable outcome
        UPDATE scan_jobs 
        SET lifecycle_state = 'FAILED',
            completeness = 'PARTIAL',
            verdict = 'UNKNOWN',
            completed_at = v_current_time,
            error_message = 'Required scanner stages incomplete - no HIGH/CRITICAL findings detected'
        WHERE job_id = p_job_id;
    ELSIF v_failed_stages > 0 THEN
        -- Failed stage with no HIGH/CRITICAL findings: operational failure.
        UPDATE scan_jobs 
        SET lifecycle_state = 'FAILED',
            completeness = 'PARTIAL',
            verdict = 'UNKNOWN',
            completed_at = v_current_time,
            error_message = 'One or more scanner stages failed'
        WHERE job_id = p_job_id;
    ELSE
        -- All required stages completed, no failures, no malicious findings
        -- BENIGN requires integrity verification (file_hash match) - done elsewhere
        UPDATE scan_jobs 
        SET lifecycle_state = 'COMPLETED',
            completeness = 'COMPLETE',
            verdict = 'BENIGN',
            completed_at = v_current_time
        WHERE job_id = p_job_id;
    END IF;
    
    -- Step 8: Release the validated lease
    UPDATE worker_leases 
    SET lease_status = 'RELEASED',
        lease_expiry = v_current_time,
        heartbeat_timestamp = v_current_time
    WHERE lease_id = p_lease_id
      AND lease_version = p_lease_version
      AND lease_status = 'ACTIVE'
      AND job_id = p_job_id;
    GET DIAGNOSTICS v_affected_rows = ROW_COUNT;

    IF v_affected_rows != 1 THEN
        RAISE EXCEPTION 'Expected to release exactly one lease, but affected % rows',
            v_affected_rows
            USING ERRCODE = 'serialization_failure';
    END IF;
      
    -- Exactly one validated lease must be released.
    -- Any other affected-row count raises an exception and aborts the transaction.
    -- This prevents successful completion when lease release fails.
END;
$function$;
```

**Execution Role and Tenant Context for `commit_job_results()`**

The `commit_job_results()` function uses the default `SECURITY INVOKER` execution model — no `SECURITY DEFINER` clause is present or required. It runs with the privileges of the calling role, which for application workloads is `app_role`. The `app_role` role is subject to all RLS policies on tenant-owned tables and must NOT have the `BYPASSRLS` attribute, must not be a superuser, and must not be a table owner; if any of those conditions held, RLS would be silently bypassed and tenant isolation would be broken.

Tenant context is established exclusively through the `app.current_tenant` GUC (set per-session via `SET app.current_tenant = '<uuid>'`), which every RLS policy reads via `current_setting('app.current_tenant', true)`. The function receives `p_tenant_id` as an explicit parameter and validates it against `scan_jobs.tenant_id` at lock time (Step 1, line 1298-1303) and against `worker_leases.tenant_id` (Step 2, line 1331-1338), but it does not itself set or read the `app.current_tenant` GUC — that is the caller's responsibility before invoking the function. Do not use `app.tenant_id` or any other GUC name; `app.current_tenant` is the canonical and only documented tenant-context variable.

The `wryaith_maint` role holds the `BYPASSRLS` attribute and is reserved for maintenance operations only. It is a `NOLOGIN` role activated explicitly via `SET ROLE wryaith_maint;` from a maintenance login role; role membership alone does not activate `BYPASSRLS`. `commit_job_results()` is an application function and is not intended to run under `wryaith_maint`.

**Transaction and Finding-Persistence Semantics**

| Stage | Action | Status |
|-------|--------|--------|
| Engine detected evidence | Evidence produced by detection engine | NOT persisted to database |
| SQL inserted a finding | `INSERT INTO findings` executed within function | Persisted to transaction, not yet committed |
| Transaction committed | `COMMIT` issued by surrounding caller | Findings durably persisted |
| Job-level verdict assigned | `verdict` column set on `scan_jobs` | Part of same transaction as findings |
| Job result successfully committed | Full `scan_jobs` update committed | Verdict and findings consistent after commit |

**Persistence Guarantees:**
- Findings inserted by SQL (Step 5, line 1142) exist only within the function's transaction until the caller commits.
- A normal operational outcome — including `FAILED` / `PARTIAL` / `UNKNOWN` recorded when required stages are incomplete (Step 7) or a stage failed — is a **successful persistence operation**, not an exception. The job outcome is durably recorded by the `UPDATE scan_jobs` in the same transaction as the findings.
- Actual database or persistence errors (e.g., constraint violations, lock failures) still raise exceptions and abort the function; such errors roll back ALL writes, including inserted findings. The architecture does **not** guarantee finding persistence across such a rollback.
- HIGH/CRITICAL severity findings and their job-level MALICIOUS verdict must be committed together within the same transaction to avoid inconsistency.
- No intermediate commits, autonomous transactions, or separate persistence services are documented.
- No explicit exception handler is documented in the function.
- The surrounding caller is responsible for the outer transaction boundary and commit; no caller boundary is documented in this section.
- Job-level timestamps (`completed_at`) are set atomically within the same transaction as the corresponding `lifecycle_state` update.

**Finding Persistence After a Genuine Error:**
- If `commit_job_results()` raises an exception due to an actual database or persistence error, all inserts and updates within the function are rolled back.
- A finding detected by an engine but not durably committed does not guarantee detection evidence survives.
- HIGH/CRITICAL findings with their MALICIOUS verdict must be committed together to avoid inconsistency between findings table and scan_jobs verdict.
- Whether HIGH/CRITICAL findings survive a failed `commit_job_results()` call is `UNRESOLVED` in this documentation — it depends on caller transaction handling that is not documented here.

**Parameter Documentation:**
- `p_job_id`: The job being committed.
- `p_tenant_id`: Tenant owning the job (must match).
- `p_lease_id`: The lease ID being released.
- `p_worker_id`: The worker claiming this lease.
- `p_lease_version`: The current fencing token (must match exactly).
- `p_scanner_engine`: Engine name for the stage result.
- `p_stage_order`: Stage order/identifier.
- `p_results_data`: JSONB blob with scanner output.
- `p_findings`: Required JSONB array of normalized Structure B findings. Every element must be an object containing `evidence_id`, `finding_type`, `severity`, `description`, and `detection_data`. Optional fields are `confidence`, `file_offset`, and `bytes_affected`. Use an empty array (`[]`) when there are no findings.
  - `severity` CHECK constraint only allows `('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')` - NO `MALICIOUS` severity exists at finding level.
  - Job-level verdict is derived from findings: `HIGH`/`CRITICAL` severity findings may indicate `MALICIOUS` verdict, but confirmation status is not determined by severity alone.
  - Severity describes finding impact, not evidence confirmation status.
  - Job-level `MALICIOUS` verdict is currently assigned via a temporary HIGH/CRITICAL severity shortcut; future Detection Policy Layer will apply policy-based classification.
- `p_staging_id`: Optional staging_id for the primary file being scanned. If NULL, resolved from `staging_files` where `job_id = p_job_id`.

**Scenario-to-Outcome Matrix (Orthogonal Dimensions):**

The following table documents how `commit_job_results()` maps evidence and stage outcome to the three orthogonal job dimensions (`lifecycle_state`, `completeness`, `verdict`). The "HIGH/CRITICAL shortcut evidence" column documents the current temporary severity-based mapping (HIGH/CRITICAL severity → MALICIOUS); this is **not** a policy-based classification mechanism. The Detection Policy Layer (future) will provide actual finding-level classification and determinate verdict assignment. The malicious-evidence branch (`v_has_high_or_critical`) has **precedence** over all other branches.

| Evidence | Stage outcome | `lifecycle_state` | `completeness` | `verdict` |
|----------|---------------|-------------------|----------------|-----------|
| No HIGH/CRITICAL findings | All required stages complete | `COMPLETED` | `COMPLETE` | `BENIGN` |
| No HIGH/CRITICAL findings | A stage failed | `FAILED` | `PARTIAL` | `UNKNOWN` |
| No HIGH/CRITICAL findings | Required stages incomplete, no recorded failure | `FAILED` | `PARTIAL` | `UNKNOWN` |
| HIGH/CRITICAL shortcut evidence | All required stages complete | `COMPLETED` | `COMPLETE` | `MALICIOUS` |
| HIGH/CRITICAL shortcut evidence | A stage failed | `FAILED` | `PARTIAL` | `MALICIOUS` |
| HIGH/CRITICAL shortcut evidence | Required stages incomplete, no recorded failure | `FAILED` | `PARTIAL` | `MALICIOUS` |

**Key invariants enforced by this matrix:**
- Incomplete or partial scans without HIGH/CRITICAL findings are **never** reported as `BENIGN`.
- `MALICIOUS` verdict (derived from HIGH/CRITICAL severity shortcut) is preserved even when stages fail or required counts are incomplete (security-evidence precedence).
- `SUSPICIOUS` verdict has no assignment path in current `commit_job_results()`.
- The matrix does **not** introduce new schema fields, enums, or tables.

**Findings JSONB Structure:**
```json
[
  {
    "finding_type": "Malware.XYZ",
    "severity": "HIGH",
    "description": "Suspicious code pattern detected",
    "file_offset": 1024,
    "detection_data": {...},
    "confidence_score": 0.95,
    "disposition": {"reviewed_by": "analyst", "status": "confirmed"}
  }
]
```
**Note:** The disposition JSONB field exists in the findings table schema for audit/review metadata, and the current commit_job_results() INSERT (line 1142) does NOT include or persist disposition values. Whether other workflows populate this field has not been verified by this investigation. The meaning of the confirmed status is not sufficiently defined to use it as a malicious-classification signal..

### 8.5 Detection Policy Layer (FUTURE COMPONENT)

**IMPORTANT:** The Detection Policy Layer is an **APPROVED FUTURE ARCHITECTURAL COMPONENT** that has been designed but is **NOT YET IMPLEMENTED** in the codebase. This documentation describes the intended architecture and responsibilities.

#### 8.5.1 Overview

The Detection Policy Layer evaluates normalized evidence to determine finding-level classification. It receives pre-normalized evidence from the Evidence Normalization stage (a separate processing responsibility that occurs BEFORE the Detection Policy Layer) and applies deterministic, auditable, configurable policy evaluation.

**Architectural Position:**
```
Detection Engines → Evidence Normalization → Detection Policy Layer → commit_job_results() → PostgreSQL
```

#### 8.5.2 Responsibilities

| Component | Responsibilities | Capabilities | Constraints |
|-----------|-----------------|--------------|-------------|
| Detection Policy Layer | - Evaluate normalized evidence<br>- Apply deterministic, configurable policy for verdict assignment | - Process evidence from multiple engines<br>- Apply configured verdict policies<br>- Determine finding-level classification outcomes | - Job-level verdict is ultimately assigned by `commit_job_results()`<br>- Current implementation uses hardcoded mapping (HIGH/CRITICAL → MALICIOUS); SUSPICIOUS assignment is an implementation gap<br>- Policy evaluation is not yet implemented; current mapping is documented as implementation shortcut |
| Qwen3 AI Investigator | - Investigate findings and evidence<br>- Explain evidence and reasoning<br>- Correlate findings across detections<br>- Recommend actions to analysts | - Provide evidence-based explanations<br>- Generate structured investigation reports<br>- Request additional evidence through approved tools | - CANNOT independently assign finding-level classifications<br>- CANNOT independently assign or override job-level verdicts<br>- CANNOT make policy decisions |

#### 8.5.3 Finding-Level Classification (FUTURE)

Finding-level classification is a **future concept** that will introduce a dedicated `classification` field at the finding level. This field is orthogonal to `severity` and `verdict`:

- **Severity**: Finding-level attribute (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) - describes impact
- **Classification**: Finding-level attribute (future) - will describe certainty/type (`MALICIOUS`, `BENIGN`, `SUSPICIOUS`, `UNKNOWN`)
- **Verdict**: Job-level attribute (`BENIGN`, `MALICIOUS`, `SUSPICIOUS`, `UNKNOWN`) - describes job outcome

**CRITICAL:** The current `findings` table schema (lines 730-752) has NO `classification` or `verdict` field at finding level. Only `severity` exists.

#### 8.5.4 Implementation Status

| Feature | Status | Notes |
|---------|--------|-------|
| Evidence Normalization | Unknown (not verified) | External processing stage, status not verified |
| Finding-Level Classification | Future concept only | No schema field exists; only `severity` in findings table |
| Detection Policy Layer | Not implemented | Approved future component, no code implementation |
| SUSPICIOUS verdict assignment | Implementation gap | No SQL assignment path exists in `commit_job_results()` |
| Verdict-policy mapping | Not implemented | Hardcoded severity-to-verdict is current behavior; configurable policy is approved future design |
| Retry-attempt isolation | DEFERRED | No attempt-specific identifier; stage counting has no attempt isolation mechanism |
| Required vs optional stages | DEFERRED | Stage configuration requirements not specified |
| Cancellation completeness | UNSPECIFIED | No documented behavior for cancellation completeness |
| File-integrity verification | UNSPECIFIED | No detailed behavior before BENIGN verdict assignment documented |

#### 8.5.5 Qwen3 AI Investigator Scope

The Qwen3 AI Investigator is responsible for **investigation, explanation, correlation, and recommendation** - NOT classification or verdict assignment.

**Qwen3's Role:**
- Receives structured evidence from detection engines
- Investigates findings and provides evidence-based explanations
- Correlates findings across multiple detections
- Generates structured investigation reports
- Recommends actions to human analysts
- May request additional information through approved tools (MCP)

**Qwen3's Constraints (CRITICAL):**
- ✗ CANNOT independently assign finding-level classifications
- ✗ CANNOT independently assign or override job-level verdicts
- ✗ CANNOT make policy decisions
- ✗ CANNOT fabricate detection results or scan outcomes
- ✗ Works without unrestricted system access (security boundary)

**Why Qwen3 Cannot Classify:**
Classification and verdict assignment are policy decisions that require separation of investigative findings from policy execution. These responsibilities belong to the Detection Policy Layer (future) or the policy engine, not the AI investigator.

#### 8.5.6 Detection Engine Output Flow

```
┌─────────────────┐     ┌──────────────────────┐     ┌──────────────────┐
│ Detection Engine│────▶│ Evidence Normalization│────▶│ Detection Policy │
│ (raw evidence)  │     │ (common contract)     │     │ Layer (FUTURE)   │
└─────────────────┘     └──────────────────────┘     └────────┬─────────┘
                                                              │
                                                              ▼
                                                    ┌──────────────────┐
                                                    │ commit_job_results()│
                                                    │ (verdict assignment)│
                                                    └────────┬─────────┘
                                                              │
                                                              ▼
                                                    ┌──────────────────┐
                                                    │ PostgreSQL Storage │
                                                    │ (scan_jobs, findings)│
                                                    └──────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ Qwen3 AI Investigator (separate capability)                         │
│ - Investigates available evidence and results                       │
│ - Provides evidence-based explanations                              │
│ - Cannot override finding-level classifications or verdicts         │
│ - No mandatory execution order - can run independently              │
└─────────────────────────────────────────────────────────────────────┘
```

### 8.6 Detection Evidence Contract (PROPOSAL)

**IMPORTANT:** This contract is a **PROPOSAL** defining an engine-neutral schema for raw evidence emitted by approved detection engines. Qwen3 8B via Ollama is **NOT a detection engine** — it operates as an AI Investigator only with a separate Investigation Result artifact (§8.6.8). Qwen3 must be excluded from the Detection Evidence Contract envelope. The Evidence Normalization stage that would consume this contract is marked **"Unknown (not verified)"** in §8.5.4 — no implementation has been verified. This section documents the *intended* contract shape to align future engine integrations.

#### 8.6.1 Purpose

The Detection Evidence Contract defines the **engine-neutral envelope** that approved detection engines (ClamAV, YARA, XGBoost, LightGBM, Isolation Forest) MUST emit as raw evidence. Qwen3 is excluded from this contract; its pathway is the separate Investigation Result artifact (§8.6.8).

This contract exists **upstream** of Evidence Normalization and the Detection Policy Layer, defining **two distinct PROPOSAL structures**:

```
Detection Engines → [Emit Structure A] → Evidence Normalization → [Extract Structure B] → Detection Policy Layer → commit_job_results() → PostgreSQL
```

**Two-Structure Contract:**

- **Structure A: Engine Execution Result** — execution-level metadata carried once per engine invocation
- **Structure B: Normalized Finding/Evidence** — finding-level data extracted per finding and persisted to the findings table

**Design Goals:**
- **Engine-neutral**: No engine-specific fields in the envelope; engine-specific data goes in `detection_data`
- **Traceable**: Every evidence record links to job, staging file, tenant, and engine instance
- **Two-structure contract**: Execution metadata (Structure A) + finding data (Structure B), never conflated
- **Orderable**: `stage_order` at execution level enables deterministic multi-engine evaluation
- **Auditable**: `provenance` captures how/when evidence was produced
- **Extensible**: `detection_data` JSONB holds arbitrary engine-specific payloads

#### 8.6.2 Structure A: Engine Execution Result

```json
{
  "execution_id": "uuid",
  "tenant_id": "uuid",
  "job_id": "uuid",
  "staging_id": "uuid|null",
  "engine": {
    "name": "clamav|yara|xgboost|lightgbm|isolation_forest",
    "version": "string",
    "instance_id": "string"
  },
  "stage_order": 1,
  "outcome": "SUCCESS|ERROR|TIMEOUT",
  "provenance": {
    "emitted_at": "2026-11-28T10:30:00Z",
    "scan_duration_ms": 1250,
    "input_hash": "sha256-or-null",
    "config_fingerprint": "sha256-or-null"
  },
  "raw_engine_output": "string|null",
  "findings": []
}
```

**Structure A field semantics (documentation, not part of the JSON body):**

| Field | Type | Required | Semantics |
|-------|------|----------|-----------|
| `execution_id` | UUID | Yes | Canonical execution identifier; unique per engine invocation |
| `tenant_id` | UUID | Yes | Owning tenant; trusted from the job record, never from engine output |
| `job_id` | UUID | Yes | Scan job this execution belongs to; trusted from the job record |
| `staging_id` | UUID or null | No | Staged file this execution inspected; null for aggregate/cross-file executions |
| `engine.name` | enum | Yes | One of the approved detection engines; `qwen3` is rejected |
| `engine.version` | string | Yes | Engine/model build identity |
| `engine.instance_id` | string | Yes | Process/instance identifier for this invocation |
| `stage_order` | integer | Yes | Execution order; **uniqueness scope is PROPOSAL/UNRESOLVED** pending batch scanning design. Per engine invocation (job_id + staging_id + execution attempt) within a job. Multiple executions of the same engine against different files or retry attempts will have distinct effective `stage_order` values. The exact rule (unique per job; per staging_id; or per attempt) must be designed based on existing schema constraints and batch processing model. |
| `outcome` | enum | Yes | `SUCCESS`, `ERROR`, or `TIMEOUT`. **PROPOSAL** — must be verified against actual job completion semantics. `SUCCESS` means the engine completed its required execution successfully (zero or many findings). `ERROR`/`TIMEOUT` indicates execution failure. An incomplete scan is **not** evidence of malware and **must never** be reported as CLEAN by `commit_job_results()`. |
| `provenance.emitted_at` | ISO8601 UTC | Yes | When the engine finished this execution |
| `provenance.scan_duration_ms` | integer | Yes | Time spent producing this execution |
| `provenance.input_hash` | string or null | Conditional | Required when `staging_id` is provided; null otherwise |
| `provenance.config_fingerprint` | string or null | Conditional | Required when `staging_id` is provided; null otherwise |
| `raw_engine_output` | string or null | No | **PROPOSAL** — Diagnostic output for debugging; should be treated as sensitive data. Truncated to 10KB max to bound memory and prevent information leakage. Retention policy (log retention, sanitization) must align with data governance requirements. Not stored in `findings` table. |
| `findings` | array | Yes | Zero or more Structure B records (see §8.6.3) |

#### 8.6.3 Structure B: Normalized Finding/Evidence

```json
{
  "evidence_id": "uuid",
  "finding_type": "string",
  "severity": "LOW|MEDIUM|HIGH|CRITICAL",
  "description": "Human-readable summary of the finding",
  "confidence": null,
  "file_offset": null,
  "bytes_affected": null,
  "detection_data": {}
}
```

**Structure B field semantics (finding-level only):**

| Field | Type | Required | Semantics |
|-------|------|----------|-----------|
| `evidence_id` | UUID | Yes | Maps to `findings.finding_id`; unique per finding |
| `finding_type` | string | Yes | Engine-specific type identifier; non-empty |
| `description` | string | Yes | Human-readable summary of the finding; distinct from structured engine-specific `detection_data` |
| `severity` | enum | Yes | `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL` only. **NO `MALICIOUS` severity level.** |
| `confidence` | decimal or null | Optional | NULL if engine doesn't report a probability. When non-NULL, must be a meaningful probability between 0 and 1 inclusive. XGBoost `raw_score` and Isolation Forest `anomaly_score` are NOT confidence and must not be stored as confidence without probability calibration. |
| `file_offset` | bigint or null | Optional | Byte offset where finding starts. **NULL means unknown/not applicable. `file_offset = 0` is a valid location at the beginning of a file, not a substitute for NULL.** |
| `bytes_affected` | bigint or null | Optional | Number of bytes affected. **NULL means unknown/not applicable. Do not use `0` as a substitute for missing `bytes_affected`.** |
| `detection_data` | JSONB | Yes | Engine-specific payload; empty object `{}` if no extra data |

**Structure B execution context inheritance:**

Because Structure B is nested within Structure A's `findings` array, execution context is inherited from Structure A and copied at persistence to the `findings` table:
- `tenant_id`, `job_id`, `staging_id`, `engine.*` → copied at persistence from Structure A to respective columns
- `stage_order` → copied at persistence from Structure A for traceability
- `provenance.emitted_at` → mapped to `findings.discovered_at` from Structure A provenance

**Key Invariants:**
- `stage_order` lives at **execution level** (Structure A); it is repeated per finding in the array for convenience but is fundamentally an execution property. The execution-level value is authoritative; finding-level copies must match.
- `provenance` at execution level (Structure A) is authoritative; `discovered_at` records the engine-provided `provenance.emitted_at` timestamp for each finding. No per-finding `scan_duration_ms` is persisted — only `discovered_at` timestamp exists in the `findings` table.
- `confidence` is **optional/NULL-capable**: NULL means the engine does not report a probability value (ClamAV, YARA, Isolation Forest). XGBoost/LightGBM `raw_score` is NOT interpreted as confidence.
- `input_hash` and `config_fingerprint` are **conditionally required** at execution level: required when `staging_id` is provided; NULL otherwise. They are not persisted to the `findings` table.
- `engine.name` enum does **not** include `qwen3`; qwen3 is rejected at the normalization layer and redirected to the Investigation Result pathway
- `raw_engine_output` is bounded to 10KB max; unbounded raw output is prohibited in the evidence contract
- `evidence_id` UUID per finding maps to `findings.finding_id`; **no separate evidence table is invented**
- `execution_id` is the canonical execution identifier at the top level of Structure A. References to `engine.execution_id` are stale and must not be used.

**Structure B vs Findings Table Mapping:**
| Structure B Field | Findings Table Column | Notes |
|------------------|----------------------|-------|
| `evidence_id` | `finding_id` | Primary key |
| `finding_type` | `finding_type` | Direct mapping |
| `severity` | `severity` | CHECK: LOW/MEDIUM/HIGH/CRITICAL |
| `description` | `description` | Human-readable summary of the finding |
| `confidence` | `confidence_score` | NUMERIC; NULL if not reported |
| `file_offset` | `file_offset` | BIGINT; NULL if not applicable |
| `bytes_affected` | `bytes_affected` | BIGINT; NULL if not applicable |
| `detection_data` | `detection_data` | JSONB; engine-defined schema |
| `tenant_id`, `job_id`, `staging_id`, `engine.*` | copied at persistence | From Structure A |
| `stage_order` | (no column) | Execution context; repeated per finding for convenience |
| `provenance.emitted_at` | `discovered_at` | Timestamp from Structure A |
| `outcome` | (not in table) | Structure A only; `scan_jobs.verdict` is job-level |

#### 8.6.4 Engine-Specific `detection_data` Examples

**ClamAV (signature match):**
```json
{
  "signature": "Win.Trojan.Generic-12345",
  "stream_position": 2048,
  "clamav_version": "0.105.1"
}
```

**YARA (rule match):**
```json
{
  "rule_name": "Suspicious_Packer",
  "namespace": "packers",
  "tags": ["packer", "obfuscation", "upx"],
  "matches": [
    {"offset": 1024, "length": 256, "identifier": "$packer_signature"}
  ],
  "meta": {"author": "analyst", "date": "2026-01-15"}
}
```

**XGBoost / LightGBM (ML score — native output preserved):**
```json
{
  "model_name": "xgboost_malware_v3",
  "model_version": "3.2.1",
  "feature_vector_hash": "a1b2c3d4e5f67890a1b2c3d4e5f67890a1b2c3d4e5f67890a1b2c3d4e5f67890",
  "raw_score": 0.987,
  "threshold": 0.85,
  "feature_importance_top5": [
    {"feature": "entropy_section_0", "importance": 0.34},
    {"feature": "import_count", "importance": 0.21}
  ]
}
```

**Isolation Forest (anomaly score — preserved separately from other engines):**
```json
{
  "model_name": "isolation_forest_anomaly_v1",
  "model_version": "1.0.0",
  "anomaly_score": 0.92,
  "threshold": 0.75,
  "feature_vector_hash": "f1e2d3c4b5a67890f1e2d3c4b5a67890f1e2d3c4b5a67890f1e2d3c4b5a67890",
  "tree_depth_avg": 8.3
}
```

**Qwen3 in detection evidence: REJECTED** — Qwen3 output does not belong in the Detection Evidence Contract. Qwen3 results flow through the separate Investigation Result artifact (§8.6.8). The normalization layer rejects `qwen3` in `engine.name` for this contract.

#### 8.6.5 Contract Enforcement Points

| Enforcement Point | Mechanism |
|-------------------|-----------|
| Engine emits valid envelope (Structure A) | Engine wrapper/adapter validates JSON schema before forwarding |
| Normalization layer input | JSON Schema validation (Draft 2020-12) on every evidence record; rejects `qwen3` in `engine.name` |
| `severity` values | CHECK constraint in `findings` table + validation in normalization |
| `stage_order` uniqueness | Application-level check: uniqueness scope is PROPOSAL/UNRESOLVED pending batch scanning design; must account for multiple files per job and retry attempts |
| `provenance.input_hash` | Must match `staging_files.file_hash` if `staging_id` provided; NULL otherwise |
| `tenant_id` consistency | Must match `scan_jobs.tenant_id` for the `job_id` (enforced by RLS) |
| `engine.name` approval | Rejected if not in approved registry; `qwen3` redirected to Investigation Result pathway |

#### 8.6.6 Relationship to Existing Tables

| Contract Field | Maps To | Notes |
|----------------|---------|-------|
| `execution_id` | **NOT DURABLY PERSISTED** | Unique per invocation but no existing column; traceability requires separate design or append to `detection_data` |
| `evidence_id` | `findings.finding_id` | Maps to existing findings primary key; **no separate evidence table invented** |
| `tenant_id`, `job_id`, `staging_id` | `findings.tenant_id`, `findings.job_id`, `findings.staging_id` | Copied from Structure A at persistence; composite FK `(tenant_id, job_id)` → `scan_jobs` |
| `engine.name` | `findings.scanner_engine` | Direct mapping; must be from approved registry |
| `finding_type` | `findings.finding_type` | Direct mapping |
| `severity` | `findings.severity` | CHECK constraint enforced (LOW/MEDIUM/HIGH/CRITICAL only) |
| `confidence` | `findings.confidence_score` | NUMERIC; NULL if engine didn't report probability |
| `file_offset` | `findings.file_offset` | BIGINT; NULL if unknown or not applicable; 0 is valid at the beginning of the file |
| `bytes_affected` | `findings.bytes_affected` | BIGINT; **column exists at line 741** of findings table — no "new column needed" |
| `detection_data` | `findings.detection_data` | JSONB; engine-defined schema. May include `execution_id` as a custom key if execution traceability is required |
| `provenance.emitted_at` | `findings.discovered_at` | Timestamp when finding was discovered/recorded from Structure A provenance |
| `raw_engine_output` | (not stored in findings) | Debug log / separate audit table; bounded to 10KB in contract |
| `stage_order` | (no column in `findings`) | Execution-level only (Structure A); present in `scanner_stage_results.stage_order` at persistence boundary. **Association:** Normalization must join Structure A execution context to `scanner_stage_results` using `(job_id, stage_order, staging_id)` or equivalent; exact mechanism is UNRESOLVED pending design due to missing execution traceability. **Uniqueness scope:** Currently NO database constraint enforces uniqueness; the scope (per-job, per-staging_id, or per-attempt) is PROPOSAL/UNRESOLVED pending batch scanning design.
| `outcome` | **NOT IN FINDINGS TABLE** | Structure A `outcome` indicates execution status; `findings` table has no outcome column; job-level verdict is in `scan_jobs.verdict` |

**Key Persistence Notes:**
- `findings` table does **not** have an `execution_id` column; execution traceability must be achieved via `detection_data` or a future schema change.
- `findings` table does **not** have an `outcome` column; execution-level outcome is separate from finding-level data.
- Job-level verdict aggregation is performed by `commit_job_results()` using findings severity, completeness, and lifecycle state — not from engine output.
- No new tables or columns are invented; all mappings align with existing schema.

**Tenant Ownership and RLS Relationship:**
At persistence, `findings.tenant_id` is copied from Structure A execution context. The composite foreign key `(tenant_id, job_id)` → `scan_jobs` ensures referential integrity, while **PostgreSQL Row-Level Security** (§5.1-5.3) provides an independent tenant access enforcement layer. RLS requires `SET LOCAL app.current_tenant = '...'` per transaction; the `findings` table has `FORCE ROW LEVEL SECURITY` enabled (§5.3, line 236) to prevent table owner bypass. Both mechanisms work together: the foreign key prevents orphaned records, RLS prevents unauthorized tenant data access.

#### 8.6.7 Implementation Status

| Item | Status | Notes |
|------|--------|-------|
| Evidence Contract Schema (this section) | PROPOSAL | Documented here for alignment |
| Engine Adapters (emit Structure A + extract Structure B) | Not started | Each engine needs wrapper; Qwen3 wrapper redirects to Investigation Result |
| Evidence Normalization Stage | Unknown (not verified) | Per §8.5.4 — no implementation verified; validates Structure A, extracts Structure B |
| JSON Schema Validator | Not started | Required before normalization; rejects `qwen3` in `engine.name` |
| `bytes_affected` column in `findings` | Verified EXISTS | At line 741; no "schema gap" — correction required in earlier rewrite |
| `execution_id` persistence | UNRESOLVED | No existing column in `findings` table; needs separate design or extension to `detection_data` |
| `evidence` audit table | Not invented | `evidence_id` maps to `findings.finding_id`; no new table |
| `raw_engine_output` bounded storage | PROPOSAL | Truncated to 10KB max; unbounded raw output prohibited in findings |
| Investigation Result artifact | PROPOSAL | Qwen3 output pathway separate from detection evidence contract (§8.6.8) |
| Stage order uniqueness scope | PROPOSAL | Must account for batch scanning with multiple files per job and retry attempts |

**Note:** The `execution_id` field in Structure A is NOT durably persisted in the existing `findings` table. Traceability requires either a future schema change or storing `execution_id` as a custom key within `detection_data`. This is an **UNRESOLVED** implementation detail.

#### 8.6.8 Investigation Result Artifact (Qwen3 Separate Pathway)

Qwen3 8B via Ollama operates as an AI Investigator only. Its output follows a distinct artifact contract **parallel to** the Detection Evidence Contract, serving explanation, correlation, and recommendation — **never** authoritative classification or verdict assignment.

```json
{
  "investigation_id": "uuid",
  "tenant_id": "uuid",
  "job_id": "uuid",
  "engine": {
    "name": "qwen3",
    "version": "string",
    "instance_id": "string"
  },
  "prompt_version": "string",
  "reasoning_summary": "string",
  "tool_calls": [
    {"tool": "yara_scan", "args": {"rule": "powershell_obfuscation"}, "result": "match"}
  ],
  "findings_recommended": [
    {"evidence_id": "uuid", "severity": "HIGH", "rationale": "string"}
  ],
  "verdict_recommendation": "SUSPICIOUS",
  "investigation_timestamp": "2026-11-28T10:30:00Z",
  "confidence_factors": ["pattern_match"],
  "disposition": {
    "reviewed_by": null,
    "reviewed_at": null,
    "verdict_affirmed": null,
    "reviewer_notes": null
  }
}
```

**Investigation Result Field Notes:**

| Field | Notes |
|-------|-------|
| `verdict_recommendation` | Advisory only; never authoritative; separate from detection verdict dimensions. Values: `SUSPICIOUS`, `BENIGN`, `UNKNOWN`. Never `MALICIOUS`. Qwen3 cannot assign an authoritative verdict. |
| `findings_recommended` | **Strictly advisory only; never creates authoritative findings.** Qwen3's recommended findings are for human review only and **cannot** enter the `findings` table or influence `commit_job_results()` verdict aggregation. The Detection Policy Layer assigns deterministic classification; `commit_job_results()` persists already-classified findings only. |
| `disposition.reviewed_by` | RLS-enforced; must match `scan_jobs.tenant_id` for the `job_id` |
| `engine.name` | Fixed to `qwen3`; this artifact is **never** emitted into the Detection Evidence Contract envelope |

**Investigation Result Enforcement Points:**

| Enforcement Point | Mechanism |
|-------------------|-----------|
| Emits valid envelope | Qwen3 wrapper/adapter validates JSON schema before forwarding |
| Rejected as detection evidence | Normalization layer rejects `qwen3` in `engine.name` for the Detection Evidence Contract |
| No verdict authority | `verdict_recommendation` is advisory; job verdict remains owned by `commit_job_results()` |

#### 8.6.9 Eight Illustrative Examples

The following examples demonstrate the Detection Evidence Contract in practice, using **only approved detection engines**. Qwen3 appears only in §8.6.4 (AI Investigation Result payload) and §8.6.8 (separate artifact), **never** in the detection evidence envelope.

**Example 1: ClamAV — One signature match in one file**

```json
{
  "execution_id": "e1a2b3c4-d5e6-4f70-8192-a3b4c5d6e7f8",
  "tenant_id": "a1b2c3d4-5678-90ab-cdef-111213141516",
  "job_id": "d4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70",
  "staging_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "engine": {
    "name": "clamav",
    "version": "0.105.1",
    "instance_id": "clamd-20261128-001"
  },
  "stage_order": 1,
  "outcome": "SUCCESS",
  "provenance": {
    "emitted_at": "2026-11-28T10:30:00Z",
    "scan_duration_ms": 1250,
    "input_hash": "9f2c1b7a3e5d4c6b8a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c7d6e5f4a3b2",
    "config_fingerprint": "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b"
  },
  "raw_engine_output": null,
  "findings": [
    {
      "evidence_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
      "finding_type": "Malware.Trojan.Generic",
      "severity": "HIGH",
      "description": "ClamAV detected a Trojan signature in the scanned file.",
      "confidence": null,
      "file_offset": 2048,
      "bytes_affected": 512,
      "detection_data": {
        "signature": "Win.Trojan.Generic-12345",
        "stream_position": 2048
      }
    }
  ]
}
```

Notes: ClamAV reports no probability, so `confidence` is `null`. Structure A (execution) owns execution context: `execution_id`, `tenant_id`, `job_id`, `staging_id`, `engine.*`, `stage_order`, `provenance`, `outcome`. Structure B (per-finding) contains only finding-specific data: `evidence_id`, `finding_type`, `severity`, `confidence`, `file_offset`, `bytes_affected`, `detection_data`. At normalization, execution context is inherited from Structure A and copied to the findings table alongside the finding data. The `raw_engine_output` (if present) is bounded to 10KB max and stored separately, not in findings.

**Example 2: YARA — One rule match with multiple string matches**

```json
{
  "execution_id": "e2b3c4d5-e6f7-4a81-92b3-c4d5e6f7a8b9",
  "tenant_id": "a1b2c3d4-5678-90ab-cdef-111213141516",
  "job_id": "d4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70",
  "staging_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "engine": {
    "name": "yara",
    "version": "4.3.2",
    "instance_id": "yara-20261128-003"
  },
  "stage_order": 1,
  "outcome": "SUCCESS",
  "provenance": {
    "emitted_at": "2026-11-28T10:30:00Z",
    "scan_duration_ms": 890,
    "input_hash": "9f2c1b7a3e5d4c6b8a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c7d6e5f4a3b2",
    "config_fingerprint": "2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c"
  },
  "raw_engine_output": null,
  "findings": [
    {
      "evidence_id": "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d",
      "finding_type": "YARA_Rule_Match",
      "severity": "MEDIUM",
      "description": "YARA matched a suspicious packer signature in the scanned file.",
      "confidence": null,
      "file_offset": 1024,
      "bytes_affected": 256,
      "detection_data": {
        "rule_name": "Suspicious_Packer",
        "namespace": "packers",
        "tags": ["packer", "obfuscation", "upx"],
        "matches": [
          {"offset": 1024, "length": 256, "identifier": "$packer_signature"},
          {"offset": 4096, "length": 64, "identifier": "$upx_stub"}
        ]
      }
    }
  ]
}
```

Notes: `file_offset`/`bytes_affected` record the primary match; all match offsets remain in `detection_data.matches`. `confidence` is `null` because YARA emits no probability.

**Example 3: XGBoost — Native model score preserved**

```json
{
  "execution_id": "e3c4d5e6-f7a8-4b92-a3c4-d5e6f7a8b9c0",
  "tenant_id": "a1b2c3d4-5678-90ab-cdef-111213141516",
  "job_id": "d4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70",
  "staging_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "engine": {
    "name": "xgboost",
    "version": "3.2.1",
    "instance_id": "ml-20261128-007"
  },
  "stage_order": 2,
  "outcome": "SUCCESS",
  "provenance": {
    "emitted_at": "2026-11-28T10:30:01Z",
    "scan_duration_ms": 210,
    "input_hash": "9f2c1b7a3e5d4c6b8a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c7d6e5f4a3b2",
    "config_fingerprint": "3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d"
  },
  "raw_engine_output": null,
  "findings": [
    {
      "evidence_id": "1b2c3d4e-5f6a-4b7c-8d9e-0f1a2b3c4d5e",
      "finding_type": "ML_Model_Score",
      "severity": "MEDIUM",
      "description": "XGBoost assigned a suspicious malware score to the scanned file.",
      "confidence": null,
      "file_offset": null,
      "bytes_affected": null,
      "detection_data": {
        "model_name": "xgboost_malware_v3",
        "model_version": "3.2.1",
        "feature_vector_hash": "a1b2c3d4e5f67890a1b2c3d4e5f67890a1b2c3d4e5f67890a1b2c3d4e5f67890",
        "raw_score": 0.987,
        "threshold": 0.85
      }
    }
  ]
}
```

Notes: The model's native `raw_score` is preserved in `detection_data` and is **not** interpreted as `confidence` — a model score is not a human or signature confidence. Per-file ML scoring has no byte offset, so `file_offset`/`bytes_affected` are `null`. Execution context (`tenant_id`, `job_id`, `staging_id`, `engine.*`, `stage_order`) is inherited from Structure A.

**Example 4: Isolation Forest — Anomaly score preserved**

```json
{
  "execution_id": "e4d5e6f7-a8b9-4c03-b4d5-e6f7a8b9c0d1",
  "tenant_id": "a1b2c3d4-5678-90ab-cdef-111213141516",
  "job_id": "d4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70",
  "staging_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "engine": {
    "name": "isolation_forest",
    "version": "1.0.0",
    "instance_id": "if-20261128-011"
  },
  "stage_order": 3,
  "outcome": "SUCCESS",
  "provenance": {
    "emitted_at": "2026-11-28T10:30:02Z",
    "scan_duration_ms": 340,
    "input_hash": "9f2c1b7a3e5d4c6b8a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c7d6e5f4a3b2",
    "config_fingerprint": "4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e"
  },
  "raw_engine_output": null,
  "findings": [
    {
      "evidence_id": "2c3d4e5f-6a7b-4c8d-9e0f-1a2b3c4d5e6f",
      "finding_type": "ML_Anomaly_Score",
      "severity": "MEDIUM",
      "description": "Isolation Forest identified an anomalous feature pattern in the scanned file.",
      "confidence": null,
      "file_offset": null,
      "bytes_affected": null,
      "detection_data": {
        "model_name": "isolation_forest_anomaly_v1",
        "model_version": "1.0.0",
        "anomaly_score": 0.92,
        "threshold": 0.75,
        "feature_vector_hash": "f1e2d3c4b5a67890f1e2d3c4b5a67890f1e2d3c4b5a67890f1e2d3c4b5a67890"
      }
    }
  ]
}
```

Notes: Isolation Forest is PROPOSAL status (§8.6.10). Its `anomaly_score` is **not** comparable to the XGBoost `raw_score` in Example 3 — the scores use different scales and mean different things. Comparison or combination belongs to the Detection Policy Layer, not the evidence contract.

**Example 5: One engine producing multiple findings from one file**

```json
{
  "execution_id": "e1a2b3c4-d5e6-4f70-8192-a3b4c5d6e7f8",
  "tenant_id": "a1b2c3d4-5678-90ab-cdef-111213141516",
  "job_id": "d4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70",
  "staging_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "engine": {
    "name": "clamav",
    "version": "0.105.1",
    "instance_id": "clamd-20261128-015"
  },
  "stage_order": 1,
  "outcome": "SUCCESS",
  "provenance": {
    "emitted_at": "2026-11-28T10:30:00Z",
    "scan_duration_ms": 1250,
    "input_hash": "9f2c1b7a3e5d4c6b8a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c7d6e5f4a3b2",
    "config_fingerprint": "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b"
  },
  "raw_engine_output": null,
  "findings": [
    {
      "evidence_id": "3d4e5f6a-7b8c-4d9e-0f1a-2b3c4d5e6f70",
      "finding_type": "Malware.Trojan.Generic",
      "severity": "HIGH",
      "description": "ClamAV detected a Trojan signature in the scanned file.",
      "confidence": null,
      "file_offset": 2048,
      "bytes_affected": 512,
      "detection_data": {"signature": "Win.Trojan.Generic-12345", "stream_position": 2048}
    },
    {
      "evidence_id": "4e5f6a7b-8c9d-4e0f-1a2b-3c4d5e6f7081",
      "finding_type": "Potentially.UnwantedProgram",
      "severity": "LOW",
      "description": "ClamAV detected a potentially unwanted program signature in the scanned file.",
      "confidence": null,
      "file_offset": 4096,
      "bytes_affected": 1024,
      "detection_data": {"signature": "PUA.Win.Adware.Generic-67890", "stream_position": 4096}
    }
  ]
}
```

Notes: Both findings share the same `execution_id` and `stage_order`, proving they came from one invocation. Each finding has its own `evidence_id`, `finding_type`, `severity`, and offset. Severity `LOW` here must **not** be read as a BENIGN classification. Both findings inherit execution context from Structure A, which is copied to the findings table at persistence.

**Example 6: Multiple engines scanning the same file**

Each engine emits a separate Structure A execution envelope. Below are the two independent examples:

**Engine 1 — ClamAV**

```json
{
  "execution_id": "e1a2b3c4-d5e6-4f70-8192-a3b4c5d6e7f8",
  "tenant_id": "a1b2c3d4-5678-90ab-cdef-111213141516",
  "job_id": "d4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70",
  "staging_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "engine": {
    "name": "clamav",
    "version": "0.105.1",
    "instance_id": "clamd-20261128-015"
  },
  "stage_order": 1,
  "outcome": "SUCCESS",
  "provenance": {
    "emitted_at": "2026-11-28T10:30:00Z",
    "scan_duration_ms": 1250,
    "input_hash": "9f2c1b7a3e5d4c6b8a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c7d6e5f4a3b2",
    "config_fingerprint": "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b"
  },
  "raw_engine_output": "FOUND: Win.Trojan.Generic-12345",
  "findings": [
    {
      "evidence_id": "5f6a7b8c-9d0e-4f1a-2b3c-4d5e6f708192",
      "finding_type": "Malware.Trojan.Generic",
      "severity": "HIGH",
      "description": "ClamAV detected a Trojan signature in the scanned file.",
      "confidence": null,
      "file_offset": 2048,
      "bytes_affected": 512,
      "detection_data": {"signature": "Win.Trojan.Generic-12345", "stream_position": 2048}
    }
  ]
}
```

**Engine 2 — YARA**

```json
{
  "execution_id": "e2b3c4d5-e6f7-4a81-92b3-c4d5e6f7a8b9",
  "tenant_id": "a1b2c3d4-5678-90ab-cdef-111213141516",
  "job_id": "d4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70",
  "staging_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "engine": {
    "name": "yara",
    "version": "4.3.2",
    "instance_id": "yara-20261128-003"
  },
  "stage_order": 2,
  "outcome": "SUCCESS",
  "provenance": {
    "emitted_at": "2026-11-28T10:30:01Z",
    "scan_duration_ms": 890,
    "input_hash": "9f2c1b7a3e5d4c6b8a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c7d6e5f4a3b2",
    "config_fingerprint": "2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c"
  },
  "raw_engine_output": null,
  "findings": [
    {
      "evidence_id": "6a7b8c9d-0e1f-4a2b-3c4d-5e6f708192a3",
      "finding_type": "YARA_Rule_Match",
      "severity": "MEDIUM",
      "description": "YARA matched a suspicious packer signature in the scanned file.",
      "confidence": null,
      "file_offset": 1024,
      "bytes_affected": 256,
      "detection_data": {"rule_name": "Suspicious_Packer", "namespace": "packers", "tags": ["packer", "obfuscation", "upx"]}
    }
  ]
}
```

Notes: Two engines, one file, distinct `execution_id` values and distinct `stage_order` values (`1` vs `2`). `provenance.input_hash` is identical, confirming both engines observed the same bytes. Each engine's execution produces its own Structure A envelope with its own `outcome` field; execution context is inherited by each finding and copied to the findings table at persistence.

**Example 7: Zero findings — every engine executed successfully with no matches**

```json
{
  "execution_id": "e6f7a8b9-c0d1-4e24-b5c6-d7e8f9a0b1c2",
  "tenant_id": "a1b2c3d4-5678-90ab-cdef-111213141516",
  "job_id": "d4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70",
  "staging_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "engine": {
    "name": "clamav",
    "version": "0.105.1",
    "instance_id": "clamd-20261128-020"
  },
  "stage_order": 1,
  "outcome": "SUCCESS",
  "provenance": {
    "emitted_at": "2026-11-28T10:30:00Z",
    "scan_duration_ms": 1180,
    "input_hash": "9f2c1b7a3e5d4c6b8a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c7d6e5f4a3b2",
    "config_fingerprint": "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b"
  },
  "raw_engine_output": null,
  "findings": []
}
```

Notes: A zero-finding execution is represented as an **execution record (Structure A) with an empty `findings` array** (Structure B has zero entries). No row is written to the `findings` table. A successful no-match execution contributes no evidence of malware. The job's `completeness` dimension reflects the no-match result (see §9.1/§9.2).

**Example 8: Failed execution — engine error, no findings, not evidence of malware**

```json
{
  "execution_id": "e7a8b9c0-d1e2-4f35-c6d7-e8f9a0b1c2d3",
  "tenant_id": "a1b2c3d4-5678-90ab-cdef-111213141516",
  "job_id": "d4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70",
  "staging_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "engine": {
    "name": "clamav",
    "version": "0.105.1",
    "instance_id": "clamd-20261128-021"
  },
  "stage_order": 1,
  "provenance": {
    "emitted_at": "2026-11-28T10:30:00Z",
    "scan_duration_ms": 0,
    "input_hash": "9f2c1b7a3e5d4c6b8a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c7d6e5f4a3b2",
    "config_fingerprint": "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b"
  },
  "raw_engine_output": "CLAMAV ERROR: memory allocation failed; scan terminated",
  "outcome": "ERROR",
  "findings": []
}
```

Notes: A failed execution is **not** malware evidence and **not** a clean result. `findings` is empty, and `outcome` distinguishes execution status from findings. The job's `completeness` dimension reflects the failure (see §9.1/§9.2); an incomplete or failed scan must never be reported as `CLEAN`.

#### 8.6.10 Technology Approval Statuses

| Technology | Status | Notes |
|-----------|--------|-------|
| ClamAV | APPROVED | Signature-based malware detection; engine-normalized envelope emission |
| YARA | APPROVED | Rule-based pattern matching; engine-normalized envelope emission |
| XGBoost | APPROVED | Baseline ML model; native output preserved; `raw_score` NOT interpreted as confidence |
| LightGBM | APPROVED where justified / deferred | ML model comparable to XGBoost; deferred when not integrated |
| Isolation Forest | PROPOSAL | Anomaly detection; `anomaly_score` preserved and interpreted separately from other engines; NOT comparable to XGBoost `raw_score` |
| Qwen3 8B via Ollama | **NOT a detection engine**; excluded from this contract | **APPROVED** — AI Investigator only; constrained from classification, verdict assignment, and policy decisions; output directed to separate Investigation Result artifact (§8.6.8) |

#### 8.6.11 Normalization, Validation, and Reliability

This subsection covers parsing, field requirements, timestamps, failure modes, and schema evolution for the Detection Evidence Contract.

**Required vs. Optional Fields (Structure A + Structure B):**
- **Structure A (Execution-level, required)**: `execution_id`, `tenant_id`, `job_id`, `engine.name`, `engine.version`, `engine.instance_id`, `stage_order`, `provenance.emitted_at`, `provenance.scan_duration_ms`
- **Structure A (Execution-level, conditional)**: `provenance.input_hash`, `provenance.config_fingerprint` (required when `staging_id` is provided; NULL otherwise)
- **Structure A (Execution-level, optional)**: `staging_id`, `raw_engine_output` (truncated to 10KB max)
- **Structure B (Finding-level, required)**: `evidence_id`, `finding_type`, `severity`, `description`, `detection_data`
- **Structure B (Finding-level, optional/NULL-capable)**: `confidence`, `file_offset`, `bytes_affected`; NULL means "not applicable or unknown," not "absent"
- **Persistence-boundary association** (not a Structure B field): At the persistence boundary, Structure A execution context is associated with findings through documented mappings (refer to §8.6.6 Persistence Mapping table, lines 1535-1550):
  - `tenant_id` and `job_id` are copied directly from the execution record to the `findings` table, enabling tenant isolation via composite FK `(tenant_id, job_id)` → `scan_jobs`
  - `engine.name` persists as `findings.scanner_engine` (must be from the approved engine registry)
  - `provenance.emitted_at` maps to `findings.discovered_at` during persistence in `commit_job_results()`
  - `stage_order` is not persisted to the `findings` table; the `scanner_stage_results` table has a `stage_order` column (line 714) but persistence mechanism is UNRESOLVED
  - `engine.version`, `engine.instance_id`, `provenance.input_hash`, `provenance.config_fingerprint` are Structure A execution context not stored in the `findings` table
  - `outcome` is Structure A only; `scan_jobs.verdict` is job-level (separate from finding-level severity)

**Parsing and Schema Validation:**
- A JSON Schema (Draft 2020-12) validates every evidence record (Structure A) on entry to normalization
- `detection_data` must be valid JSON; JSON code blocks in documentation contain no comments
- Trusted context: `tenant_id` and `job_id` are supplied from the trusted job record, not copied blindly from engine output
- `engine.name` must match the approved registry (§8.6.10): ClamAV, YARA, XGBoost, LightGBM, Isolation Forest only; `qwen3` is rejected as a detection engine and redirected to the Investigation Result pathway

**Timestamps:**
- `provenance.emitted_at` (Structure A) is ISO8601 UTC, recorded when the engine finished producing the execution
- At normalization, `provenance.emitted_at` from Structure A maps to `findings.discovered_at` for each extracted finding
- `provenance.scan_duration_ms` is tracked for debugging but NOT persisted to findings table
- Timestamps are stored in UTC; tenant-local rendering is a presentation concern only

**Failure Modes:**
- Engine crash or timeout: Structure A has `outcome = ERROR`, `findings: []`, diagnostics in `raw_engine_output`; no `findings` rows are written to PostgreSQL
- Invalid JSON in `detection_data`: the record is rejected at normalization and the adapter logs the error (no silent truncation)
- Missing conditional hash with `staging_id` present: flagged as a normalization warning and recorded in the audit trail
- Execution failure is neither malware evidence nor a clean result; `completeness` records the failure (Structure A only)
- An incomplete scan must not be reported as `CLEAN`

**Duplicates:**
- Duplicate evidence: detected on `(job_id, execution_id, staging_id, provenance.input_hash)` at Structure A level
- The same file scored by different engines yields distinct `execution_id` values and separate evidence records (separate Structure A per engine)

**Multiple Engines / Multiple Findings:**
- Each engine emits one Structure A (execution envelope) per invocation; multiple findings per envelope are allowed (Example 5)
- Multiple engines on one file produce separate Structure A envelopes with independent `stage_order` values (Example 6)
- Ordering across engines follows `stage_order`; the contract does not rank engines by trust
- Each finding within a Structure A's `findings` array becomes a separate row in the findings table

**Partial Completion:**
- Failed stages persist with failure status; successful stages persist with success status
- Global verdict is computed by `commit_job_results()` from lifecycle state, completeness, and findings — never inferred inside an engine adapter
- An incomplete scan must not be reported as `CLEAN`

**Schema Versioning and Backward Compatibility:**
- Clock/version identity is carried in `engine.version` and `execution_id`
- Additive fields (e.g., new optional fields on older records) are optional on older records and default to NULL
- Unknown keys inside `detection_data` pass through unchanged; unknown engine names are rejected (redirected to Investigation Result)
- No existing record is rewritten to backfill new optional fields

---

**Security Verdict Policy (PROPOSAL):**
Verdict determination is modeled as three orthogonal dimensions, not a single outcome field.

**Three Orthogonal Dimensions:**
1. **Lifecycle State**: Job's current processing stage: `SUBMITTED`, `UPLOADING`, `ACCEPTED`, `QUEUED`, `IN_PROGRESS`, `RETRY_PENDING`, `COMPLETED`, `FAILED`, `CANCELLED`, `DELETED`
2. **Completeness**: Whether the scan completed fully (`COMPLETE`, `PARTIAL`, `UNKNOWN`, `NOT_APPLICABLE`)
3. **Verdict**: Security determination (`BENIGN`, `MALICIOUS`, `SUSPICIOUS`, `UNKNOWN`)

**CRITICAL: Severity and Verdict are ORTHOGONAL:**
- **Severity**: Finding-level attribute with values `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`. **NO `MALICIOUS` severity level exists** (schema CHECK constraint).
- **Verdict**: Job-level security determination. **HIGH/CRITICAL severity findings do NOT automatically imply MALICIOUS verdict** - this is a configurable policy decision.
- **Policy Mapping**: Verdict is determined by rules combining severity, completeness, and scan results. The mapping is configurable per-scan-profile, NOT hardcoded.

**Verdict Values:**
- **BENIGN**: `lifecycle_state = 'COMPLETED'` AND `completeness = 'COMPLETE'` AND `verdict = 'BENIGN'` AND integrity verified
- **MALICIOUS**: `verdict = 'MALICIOUS'` - can be set even when `completeness = 'PARTIAL'` (incomplete scans can still produce malicious verdicts). Currently assigned via hardcoded policy in `commit_job_results()` when HIGH or CRITICAL severity findings exist.
- **SUSPICIOUS**: `verdict = 'SUSPICIOUS'` - findings require manual review before determining final verdict. **IMPLEMENTATION GAP**: No SQL assignment path exists in current `commit_job_results()` implementation - SUSPICIOUS verdict is documented but not yet implemented.
- **UNKNOWN**: `verdict = 'UNKNOWN'` - verdict not yet determined

**COMPLETENESS Independence:**
- `completeness` is tracked independently and visible separately from verdict
- A job with `completeness = 'PARTIAL'` can still have `verdict = 'MALICIOUS'` if findings warrant it
- `BENIGN` requires `completeness = 'COMPLETE'` - successful completion is mandatory

**Audit Disposition:**
For false positive handling, findings use JSONB `disposition` field instead of deprecated `is_false_positive` boolean. Original verdicts are preserved during review cycles.

**Finding Review Design:**
When findings are reviewed:
- Original verdict is preserved in `findings.disposition.original_verdict`
- Reviewer can update disposition with `reviewed_verdict`, `reviewer`, `review_timestamp`
- Scan-profile policy can be re-evaluated without losing original finding data

**Status Requirement:**
- `lifecycle_state = 'COMPLETED'` requires ALL required stages to finish
- Cannot transition to `COMPLETED` if `verdict = 'BENIGN'` with incomplete stages
- `FAILED` state occurs when infrastructure error prevents completion
- `CANCELLED` sets `verdict = 'UNKNOWN'` and `completeness = 'NOT_APPLICABLE'`
- **IMPLEMENTATION NOTE**: `verdict = 'SUSPICIOUS'` is documented but has no SQL assignment path in current `commit_job_results()` implementation - when implemented, it will require additional policy rules and handling

**Important:** If any validation fails or exception is raised, the transaction rolls back and the job remains in IN_PROGRESS state (requiring a recovery process). The job will be transitioned to RETRY_PENDING by the stale lease recovery process when `lease_expiry` passes.

**Stale Lease Recovery Process:**

The following PL/pgSQL function handles stale lease recovery safely:

```sql
-- Executable PL/pgSQL function: recover_expired_leases
-- Scans for expired ACTIVE leases and transitions jobs appropriately
-- Returns: SETOF text (status messages for each recovered job)
-- Important: LOCK ORDERING is critical: scan_jobs BEFORE worker_leases (consistent with commit_job_results)
-- Retry semantics: retry_count = retries consumed, max_retries = max allowed (excluding initial attempt)
-- attempt_number = retry_count + 1, so: if retry_count < max_retries → RETRY_PENDING; else → FAILED
CREATE OR REPLACE FUNCTION recover_expired_leases(
    p_max_retries integer DEFAULT 3
) RETURNS SETOF text
LANGUAGE plpgsql
AS $function$
DECLARE
    v_job_id uuid;
    v_retry_count integer;
    v_max_retries integer;
    v_lease_id uuid;
    v_tenant_id uuid;
    v_worker_id text;
    v_current_time timestamp := clock_timestamp();
    v_lifecycle_state text;
    v_completeness text;
    v_verdict text;
BEGIN
    -- Validate parameter
    IF p_max_retries < 0 THEN
        RAISE EXCEPTION 'recover_expired_leases: p_max_retries must be >= 0' USING ERRCODE = 'invalid_parameter_value';
    END IF;
    
    -- Step 1: Select candidate expired leases with PROPER LOCK ORDERING
    -- Lock order: scan_jobs -> worker_leases (prevents deadlocks with commit_worker_leases)
    -- Use explicit column list instead of record for type safety
    -- Check using lifecycle_state: jobs in IN_PROGRESS are being processed
    FOR v_job_id, v_retry_count, v_max_retries, v_lease_id, v_tenant_id, v_worker_id IN
        SELECT 
            j.job_id, 
            j.retry_count, 
            j.max_retries, 
            w.lease_id, 
            w.tenant_id, 
            w.worker_id
        FROM scan_jobs j
        JOIN worker_leases w ON w.job_id = j.job_id AND w.tenant_id = j.tenant_id
        WHERE j.lifecycle_state = 'IN_PROGRESS' 
          AND w.lease_status = 'ACTIVE'
          AND w.lease_expiry < v_current_time
        ORDER BY w.lease_expiry  -- oldest expiries first for fairness
        FOR UPDATE OF j SKIP LOCKED  -- Lock scan_jobs first, skip already-locked rows
    LOOP
        -- Get fresh timestamp after acquiring locks to minimize race window
        v_current_time := clock_timestamp();
        
        -- Step 2: Re-check conditions after acquiring locks
        -- Re-check job lifecycle_state
        IF (SELECT lifecycle_state FROM scan_jobs WHERE job_id = v_job_id) != 'IN_PROGRESS' THEN
            CONTINUE;  -- Job status changed, skip
        END IF;
        
        -- Re-check lease status (lock already held via FOR UPDATE SKIP LOCKED)
        IF (SELECT lease_status FROM worker_leases WHERE lease_id = v_lease_id) != 'ACTIVE' THEN
            CONTINUE;  -- Lease already released/reclaimed, skip
        END IF;
        
        -- Re-check lease expiry with fresh timestamp
        IF (SELECT lease_expiry FROM worker_leases WHERE lease_id = v_lease_id) >= v_current_time THEN
            CONTINUE;  -- Lease not actually expired, skip
        END IF;
        
        -- Step 3: Determine new job status based on retry semantics
        -- retry_count = number of retries already consumed (starts at 0)
        -- max_retries = max_retries parameter (max retries allowed, excluding initial attempt)
        -- job's max_retries column defines per-job retry limit, p_max_retries is function param default
        -- attempt_number = retry_count + 1
        -- If retry_count >= LEAST(max_retries, j.max_retries): transition to FAILED
        -- If retry_count < LEAST(max_retries, j.max_retries): transition to RETRY_PENDING
        -- Use LEAST to respect both the function param and the job's max_retries value
        IF v_retry_count >= LEAST(p_max_retries, v_max_retries) THEN
            -- Retries exhausted - transition to FAILED
            v_lifecycle_state := 'FAILED';
            v_completeness := 'PARTIAL';
            v_verdict := 'UNKNOWN';
        ELSE
            -- Retries remain - transition to RETRY_PENDING
            v_lifecycle_state := 'RETRY_PENDING';
            v_completeness := 'PARTIAL';
            v_verdict := 'UNKNOWN';
        END IF;
        
        -- Step 4: Update job using orthogonal dimensions (AUTHORITATIVE SOURCE)
        
        UPDATE scan_jobs 
        SET lifecycle_state = v_lifecycle_state,
            completed_at = CASE
                WHEN v_lifecycle_state = 'FAILED' THEN v_current_time
                ELSE NULL
            END,
            completeness = v_completeness,
            verdict = v_verdict,
            retry_count = CASE 
                WHEN v_lifecycle_state = 'RETRY_PENDING' THEN v_retry_count + 1
                ELSE v_retry_count  -- Keep same value for FAILED
            END,
            error_message = 'Worker lease expired (worker=' || COALESCE(v_worker_id, 'unknown') || ')'
        WHERE job_id = v_job_id;

        
        -- Step 5: Mark lease as RECLAIMED
        -- RECLAIMED state indicates the lease was taken over by recovery
        -- This is distinct from EXPIRED which would be set by the lease holder
        UPDATE worker_leases 
        SET lease_status = 'RECLAIMED',
            lease_expiry = v_current_time
        WHERE lease_id = v_lease_id
          AND lease_status = 'ACTIVE';  -- Double-check still active
        
        -- Return status message
        RETURN 'Recovered job ' || v_job_id || ' to ' || v_lifecycle_state;
    END LOOP;
END;
$function$;
```

**Lease State Transitions:**
| State | Set By | Condition | Next |
|-------|--------|-----------|------|
| **ACTIVE** | `claim_worker_leases()` | Lease just created | EXPIRED (timeout) or RELEASED (completion) |
| **RELEASED** | `commit_job_results()` | Job completed successfully or cancelled | Terminal (historical record) |
| **RECLAIMED** | `recover_expired_leases()` | Recovery detected expired ACTIVE lease | Terminal (historical record) |

**IMPORTANT:** The `EXPIRED` state is NOT used as a lease_status value. The CHECK constraint retains it for potential future use, but the recovery process transitions expired leases directly to `RECLAIMED`. The `unique_active_lease_idx` partial index ensures only one ACTIVE lease per job.

**Notes:**
- The recovery function uses `FOR UPDATE OF j SKIP LOCKED` to lock scan_jobs in a consistent order (scan_jobs first, then worker_leases via JOIN), preventing deadlocks with `commit_job_results()`.
- Clock timestamp is obtained after acquiring locks to minimize race windows.
- `unique_active_lease_idx` ensures no two workers can have ACTIVE leases for the same job.
- Recovery runs as a background process (e.g., cron job every 30 seconds) and processes one expired lease at a time.
- **FIX:** Corrected lock ordering documentation - `FOR UPDATE SKIP LOCKED` on scan_jobs, not `FOR UPDATE OF j, w` (which is invalid PostgreSQL syntax). The lock is acquired via the JOIN pattern.

**Whole-File SHA-256 Verification After Upload Recovery:**
After all chunks are received, the complete file is reassembled and SHA-256 verified:
```python
computed_hash = hashlib.sha256()
for chunk in ordered_chunks:
    computed_hash.update(chunk.data)
    write_to_staging(chunk.data)
if computed_hash.hexdigest() != session.expected_file_hash:
    # Mark session as EXPIRED, abort, cleanup
    session.status = 'EXPIRED'
    session_cleanup(session_id)
```

**Logical Relationships & Design Requirements:**
- **Batches & Scan Jobs:** 1:N relationship for grouping submissions per tenant.
- **Jobs & Findings:** 1:N relationship; one job may produce multiple findings.
- **Jobs & Stage Results:** 1:N relationship; each job may have multiple scanner stage results (one per scanner engine per stage).
- **Upload Sessions & Chunks:** 1:N relationship supporting resumable uploads.
- **Staging Files & Stage Results:** N:1 relationship (multiple stage results can reference the same staging_id for multi-engine scans).
- **Chunk Idempotency:** (hash + position) ensures chunk deduplication without race conditions.
- **File Integrity:** SHA-256 computed incrementally, verified before `ACCEPTED` transition.
- **Job Claiming:** Atomic UPDATE with RETURNING or `FOR UPDATE SKIP LOCKED` is required for distributed worker lease.
- **Lease Recovery:** Background process must detect expired `worker_leases` and transition jobs appropriately.
- **Staging Files:** Filesystem paths are server-generated and tracked in `staging_files` with cleanup state.

### 9.3 File Identity and Stage-Result Persistence

#### 9.3.1 File Identity Model

Files in the system are identified through a three-tier identity model:

| Identity Type | Column/Table | Purpose | Persistence |
|---------------|--------------|---------|-------------|
| **SHA-256 Hash** | `file_hash` (in `scan_jobs`, `upload_sessions`, `staging_files`) | Content-based identity; hash computed during upload | Immutable for file lifetime |
| **Staging ID** | `staging_id` (in `staging_files`) | Operational identity for staged files; UUID primary key | Persists through scan lifecycle |
| **Upload Session ID** | `session_id` (in `upload_sessions`) | Upload session identity; links chunks to files | Persists through upload only |

#### 9.3.2 Stage-Result Persistence Strategy

The `scanner_stage_results` table includes `staging_id` to establish a direct link between scan results and their source file. This reference is **nullable with ON DELETE SET NULL** to ensure:

1. **Historical Auditability:** Scan results persist even after the staging file is deleted, cleaned up, or quarantined
2. **Multi-Engine Scans:** Multiple stage results (from different scanner engines) can reference the same `staging_id`
3. **Quarantine Restoration:** When a file is restored from quarantine, its historical scan results remain linked via `staging_id`

**Query Pattern - Stage to File Correlation:**
```sql
SELECT 
    sr.stage_result_id,
    sr.scanner_engine,
    sr.stage_order,
    sr.status,
    sr.result_data,
    sf.storage_path,
    sf.file_hash,
    sf.original_filename,
    sf.status AS file_status
FROM scanner_stage_results sr
LEFT JOIN staging_files sf ON sr.staging_id = sf.staging_id
WHERE sr.job_id = :job_id
ORDER BY sr.stage_order, sr.scanner_engine;
```

#### 9.3.3 Stage Result Lifecycle

| Stage | Status Values | Description |
|-------|--------------|-------------|
| **PENDING** | `PENDING` | Stage result queued for scanning |
| **EXECUTING** | `RUNNING` | Scanner actively processing |
| **COMPLETED** | `COMPLETED` | Scan finished successfully |
| **FAILED** | `FAILED` | Scanner encountered error |
| **CANCELLED** | `CANCELLED` | Stage was cancelled (e.g., job cancellation) |

**Stage Result Persistence Rules:**
- Results in `COMPLETED` state persist indefinitely (no automatic cleanup)
- Results in `FAILED` state persist for 30 days, then move to `CLEANED` status
- Results with `storage_path` pointing to deleted files have `staging_id` set to NULL (retaining record but losing file reference)
- Results linked to `QUARANTINED` files retain `staging_id` to enable post-restoration audit

#### 9.3.4 File Identity Resolution During Quarantine Restoration

When a file in `QUARANTINED` status is restored via JWT authorization:

1. **JWT Validation:** Token must contain valid `staging_id` claim referencing a file owned by the tenant
2. **RLS Enforcement:** `SELECT staging_id FROM staging_files WHERE staging_id = :staging_id AND status = 'QUARANTINED'` returns row only for tenant-owned files
3. **Integrity Verification:** Optionally recompute `file_hash` and compare against stored value before restoration
4. **Status Transition:** Update `staging_files.status = 'RESTORED'` and notify affected jobs

**Cross-Reference Query - Find All Results for a Quarantined File:**
```sql
SELECT 
    sr.stage_result_id,
    sr.job_id,
    j.status AS job_status,
    sr.scanner_engine,
    sr.severity_level,
    sr.discovered_at
FROM scanner_stage_results sr
JOIN scan_jobs j ON sr.job_id = j.job_id
WHERE sr.staging_id = :quarantined_staging_id
  AND j.tenant_id = :tenant_id  -- RLS isolation
ORDER BY sr.discovered_at DESC;
```

#### 9.3.5 File Hash and Content Addressing

**Hash-Based Deduplication:**
- Files with identical `file_hash` values may share `scan_results_cache` entries
- Cache key: `(file_hash, tenant_id, scan_profile_fingerprint, scanner_engine, ...)`
- Tenant isolation ensures cache entries don't leak between tenants

**Streaming Hash Computation:**
```python
def compute_streaming_hash(file_path: str) -> str:
    """Compute SHA-256 hash incrementally while reading file."""
    hasher = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(64 * 1024), b''):  # 64KB chunks
            hasher.update(chunk)
    return hasher.hexdigest()
```

The hash is computed during upload, verified against `expected_file_hash` in `upload_sessions`, stored in `staging_files.file_hash`, and used for cache key generation.

**Tenant Isolation Architecture:**

**Option A: Tenant-ID in Each Table with RLS Policies**

All tenant-related tables include `tenant_id` and use RLS policies for multi-tenant isolation:

**Tenant Isolation Architecture:**

**Important Correction - Tenant Isolation Documentation Contradiction:**
The table below incorrectly states that `findings` and `scanner_stage_results` are "protected" by FK constraints alone. **THIS IS FALSE.** PostgreSQL RLS policies do NOT cascade through foreign keys. These tables contain findings/stage results sensitive to tenant data and MUST have their own `tenant_id` column and RLS policy, or use subquery-based RLS policies.

| Table | tenant_id Col | Composite FK to Parent | RLS Policy Required |
|-------|--------------|----------------------|---------------------|
| scan_jobs | YES | N/A | YES |
| findings | YES* | `(tenant_id, job_id)` → scan_jobs | YES |
| scanner_stage_results | YES* | `(tenant_id, job_id)` → scan_jobs | YES |
| upload_sessions | YES | `(tenant_id, job_id)` → scan_jobs | YES |
| upload_chunks | YES* | `(tenant_id, session_id)` → upload_sessions | YES |
| staging_files | YES | `(tenant_id, job_id)` → scan_jobs | YES |
| worker_leases | YES | `(tenant_id, job_id)` → scan_jobs | YES |

\* **CORRECTION REQUIRED:** Tables marked with `*` MUST add `tenant_id` column and composite FK for proper tenant isolation.

**RLS Policy Strategy:**

For ALL tenant-related tables, RLS policies MUST be applied:
```sql
-- Enable RLS on all tenant-related tables
ALTER TABLE scan_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE findings ENABLE ROW LEVEL SECURITY;
ALTER TABLE scanner_stage_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE upload_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE upload_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE staging_files ENABLE ROW LEVEL SECURITY;
ALTER TABLE worker_leases ENABLE ROW LEVEL SECURITY;
ALTER TABLE scan_results_cache ENABLE ROW LEVEL SECURITY;

-- Tenant isolation policies with FOR ALL and WITH CHECK clauses
-- AUTHORITATIVE SCHEMA POLICY: These policies are the production-ready tenant isolation standard
-- Using FOR ALL with WITH CHECK provides complete tenant isolation protection
-- current_setting('app.current_tenant', true) returns NULL if not set, causing comparison to fail safely

CREATE POLICY tenant_isolation ON scan_jobs
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

CREATE POLICY tenant_isolation ON findings
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

CREATE POLICY tenant_isolation ON scanner_stage_results
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

CREATE POLICY tenant_isolation ON upload_sessions
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

CREATE POLICY tenant_isolation ON upload_chunks
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

CREATE POLICY tenant_isolation ON staging_files
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

CREATE POLICY tenant_isolation ON worker_leases
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

CREATE POLICY tenant_isolation ON scan_results_cache
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
```

**COMPOSITE FOREIGN KEY TENANT ISOLATION:**

The `tenant_id` column in child tables ensures that even without RLS, a foreign key constraint can only reference a `(tenant_id, ...)` combination that exists in the parent. This prevents orphaned cross-tenant references at the constraint level.

**CRITICAL CORRECTION:** PostgreSQL does NOT automatically inherit RLS policies through foreign keys. The documentation previously stated that tables "inherit via FK" - this is INCORRECT and potentially dangerous. All tenant data must have explicit RLS protection.

**RESOLUTION:** The schema has been corrected to include `tenant_id` columns in `findings`, `scanner_stage_results`, and `upload_chunks` tables with composite FKs for tenant isolation. See Schema Corrections in Appendix A for required ALTER TABLE statements.

**NOTE:** The `scan_results_cache` table includes `tenant_id` and is included in RLS policies, ensuring cache data is tenant-isolated.

---

## Appendix A: PostgreSQL 16 Schema Migration and Validation

**WARNING:** STATUS: PROPOSAL / DOCUMENTATION-ONLY / NOT VALIDATED

The following SQL statements are documentation examples. They have NOT been executed against PostgreSQL 16. Schema verification and test execution are REQUIRED before any production deployment.

### A.0 Schema Verification Required

**WARNING:** The migration instructions in this document assume a specific legacy schema version. The actual schema must be verified before applying any migration.

**Legend:**
- **CANONICAL SCHEMA SQL**: CREATE TABLE statements in Section 4 (schema definition)
- **MIGRATION SQL**: ALTER TABLE statements in this Appendix (applied to existing databases)
- **VALIDATION SQL**: Test statements in A.8 (for test database only)
- **POLICY SQL**: Create POLICY statements (apply only if policy doesn't exist)

**For a FRESH SCHEMA (no data):** If deploying a new installation:
- The canonical schema in Section 4 already includes `tenant_id` columns in all tables
- Execute only the RLS ENABLE, FORCE ROW LEVEL SECURITY, and CREATE POLICY statements
- Run validation tests in A.8 to confirm correct behavior

**For an EXISTING SCHEMA (with data):** Schema verification is REQUIRED before execution:
1. Check if `tenant_id` column exists in all tenant tables (findings, scanner_stage_results, upload_chunks, staging_files, worker_leases, scan_results_cache)
2. Check if composite FKs (tenant_id, job_id) or (tenant_id, session_id) exist
3. Check if `unique_tenant_session` UNIQUE constraint exists in upload_sessions
4. Check if RLS policies already exist
5. Check for existing indexes

**Migration paths are NOT interchangeable** - the correct path depends on the actual database state.

### A.1 Prerequisites

```sql
-- Enable required extensions (must exist before table operations)
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE SEQUENCE IF NOT EXISTS lease_version_seq START 1;
```

### A.2 findings table - Add tenant_id for RLS

**Critical:** Verify no orphan records exist before migration:
```sql
-- Pre-migration validation: check for orphan findings (no matching scan_job)
SELECT COUNT(*) AS orphan_count
FROM findings f
LEFT JOIN scan_jobs j ON f.job_id = j.job_id
WHERE j.job_id IS NULL AND f.tenant_id = '00000000-0000-0000-0000-000000000000'::uuid;
-- If orphan_count > 0, investigate before migration
```

```sql
-- Add tenant_id column with temporary default
ALTER TABLE findings ADD COLUMN tenant_id UUID NOT NULL DEFAULT '00000000-0000-0000-0000-000000000000'::uuid;

-- Migrate existing data (derive tenant_id from scan_jobs via job_id)
UPDATE findings f SET tenant_id = (
    SELECT j.tenant_id 
    FROM scan_jobs j 
    WHERE j.job_id = f.job_id
) WHERE tenant_id = '00000000-0000-0000-0000-000000000000'::uuid;

-- Validate all records now have non-placeholder tenant_id
SELECT COUNT(*) AS remaining_placeholder
FROM findings 
WHERE tenant_id = '00000000-0000-0000-0000-000000000000'::uuid;
-- Should return 0

-- Add composite FK for tenant isolation
ALTER TABLE findings 
    ADD CONSTRAINT fk_findings_tenant_job 
        FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id)
        ON DELETE CASCADE;

-- Enable forced RLS (prevents table-owner bypass; superusers always bypass)
ALTER TABLE findings ENABLE ROW LEVEL SECURITY;
ALTER TABLE findings FORCE ROW LEVEL SECURITY;

-- Add complete RLS policy with FOR ALL and WITH CHECK for INSERT/UPDATE validation
CREATE POLICY tenant_isolation ON findings
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- Add index for tenant-based queries
CREATE INDEX idx_findings_tenant_job ON findings(tenant_id, job_id);

-- Remove temporary placeholder default after successful backfill
ALTER TABLE findings ALTER COLUMN tenant_id DROP DEFAULT;
```

### A.3 scanner_stage_results table - Add tenant_id for RLS

**Critical:** Verify no orphan records exist before migration:
```sql
-- Pre-migration validation
SELECT COUNT(*) AS orphan_count
FROM scanner_stage_results ssr
LEFT JOIN scan_jobs j ON ssr.job_id = j.job_id
WHERE j.job_id IS NULL AND ssr.tenant_id = '00000000-0000-0000-0000-000000000000'::uuid;
```

```sql
-- Add tenant_id column with temporary default
ALTER TABLE scanner_stage_results ADD COLUMN tenant_id UUID NOT NULL DEFAULT '00000000-0000-0000-0000-000000000000'::uuid;

-- Migrate existing data (derive tenant_id from scan_jobs via job_id)
UPDATE scanner_stage_results ssr SET tenant_id = (
    SELECT j.tenant_id 
    FROM scan_jobs j 
    WHERE j.job_id = ssr.job_id
) WHERE tenant_id = '00000000-0000-0000-0000-000000000000'::uuid;

-- Validate all records now have non-placeholder tenant_id
SELECT COUNT(*) AS remaining_placeholder
FROM scanner_stage_results 
WHERE tenant_id = '00000000-0000-0000-0000-000000000000'::uuid;

-- Add composite FK
ALTER TABLE scanner_stage_results
    ADD CONSTRAINT fk_scanner_stage_results_tenant_job
        FOREIGN KEY (tenant_id, job_id) REFERENCES scan_jobs(tenant_id, job_id)
        ON DELETE CASCADE;

-- Enable forced RLS (prevents table-owner bypass; superusers always bypass)
ALTER TABLE scanner_stage_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE scanner_stage_results FORCE ROW LEVEL SECURITY;

-- Add tenant isolation policy (FOR ALL with WITH CHECK)
CREATE POLICY tenant_isolation ON scanner_stage_results
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- Add index
CREATE INDEX idx_scanner_stage_results_tenant_job ON scanner_stage_results(tenant_id, job_id);

-- Remove temporary placeholder default
ALTER TABLE scanner_stage_results ALTER COLUMN tenant_id DROP DEFAULT;
```

### A.4 upload_chunks table - Add tenant_id for RLS

**Critical:** Verify no orphan records exist before migration:
```sql
-- Pre-migration validation (check for chunks with null session_id or orphan sessions)
SELECT COUNT(*) AS orphan_count
FROM upload_chunks uc
LEFT JOIN upload_sessions us ON uc.session_id = us.session_id
WHERE us.session_id IS NULL AND uc.tenant_id = '00000000-0000-0000-0000-000000000000'::uuid;
```

```sql
-- Add tenant_id column with temporary default
ALTER TABLE upload_chunks ADD COLUMN tenant_id UUID NOT NULL DEFAULT '00000000-0000-0000-0000-000000000000'::uuid;

-- Migrate existing data (derive tenant_id from upload_sessions via session_id)
UPDATE upload_chunks uc SET tenant_id = (
    SELECT us.tenant_id 
    FROM upload_sessions us 
    WHERE us.session_id = uc.session_id
) WHERE tenant_id = '00000000-0000-0000-0000-000000000000'::uuid;

-- Validate all records now have non-placeholder tenant_id
SELECT COUNT(*) AS remaining_placeholder
FROM upload_chunks 
WHERE tenant_id = '00000000-0000-0000-0000-000000000000'::uuid;

-- Add composite FK (upload_sessions must have UNIQUE(tenant_id, session_id))
ALTER TABLE upload_chunks
    ADD CONSTRAINT fk_upload_chunks_tenant_session
        FOREIGN KEY (tenant_id, session_id) REFERENCES upload_sessions(tenant_id, session_id)
        ON DELETE CASCADE;

-- Enable forced RLS (prevents table-owner bypass; superusers always bypass)
ALTER TABLE upload_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE upload_chunks FORCE ROW LEVEL SECURITY;

-- Add complete RLS policy with FOR ALL and WITH CHECK for INSERT/UPDATE validation
CREATE POLICY tenant_isolation ON upload_chunks
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- Add index
CREATE INDEX idx_upload_chunks_tenant_session ON upload_chunks(tenant_id, session_id);

-- Remove temporary placeholder default
ALTER TABLE upload_chunks ALTER COLUMN tenant_id DROP DEFAULT;
```

### A.5 upload_sessions table - Add UNIQUE constraint

**Note:** The `unique_tenant_session` UNIQUE constraint must exist in the initial schema definition to support the composite FK from `upload_chunks`. This migration adds it if missing:

```sql
-- Verify no duplicate tenant+session combinations exist first
SELECT tenant_id, session_id, COUNT(*) AS duplicate_count
FROM upload_sessions
GROUP BY tenant_id, session_id
HAVING COUNT(*) > 1;
-- If any rows returned, resolve before migration

ALTER TABLE upload_sessions ADD CONSTRAINT unique_tenant_session UNIQUE (tenant_id, session_id);
```

### A.6 scan_results_cache table - Add RLS

The `scan_results_cache` table already has `tenant_id` column with proper FK to tenants. RLS policy needs to be added:

```sql
-- Enable forced RLS on scan_results_cache
ALTER TABLE scan_results_cache ENABLE ROW LEVEL SECURITY;
ALTER TABLE scan_results_cache FORCE ROW LEVEL SECURITY;

-- Add complete RLS policy with FOR ALL and WITH CHECK for INSERT/UPDATE validation
CREATE POLICY tenant_isolation ON scan_results_cache
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- Add index for tenant-based cache lookups
CREATE INDEX idx_scan_results_cache_tenant ON scan_results_cache(tenant_id);
```

### A.7 Enable RLS on all other tenant tables

```sql
-- Enable forced RLS on remaining tenant tables
ALTER TABLE scan_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE scan_jobs FORCE ROW LEVEL SECURITY;

ALTER TABLE staging_files ENABLE ROW LEVEL SECURITY;
ALTER TABLE staging_files FORCE ROW LEVEL SECURITY;

ALTER TABLE worker_leases ENABLE ROW LEVEL SECURITY;
ALTER TABLE worker_leases FORCE ROW LEVEL SECURITY;

-- Create complete RLS policies with FOR ALL and WITH CHECK for all remaining tables
CREATE POLICY tenant_isolation ON scan_jobs
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

CREATE POLICY tenant_isolation ON staging_files
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

CREATE POLICY tenant_isolation ON worker_leases
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
```

### A.8 Validate with Test Database

**TEST REQUIRED:** Before applying to production, execute all corrections on a test database and verify.

```sql
-- Test: Verify tenant isolation with SET LOCAL in transaction
-- Prerequisites: Insert test data for two tenants
-- IMPORTANT: INSERT scan_jobs BEFORE findings (foreign key: findings.job_id -> scan_jobs.job_id)
-- Using SAVEPOINT/ROLLBACK TO SAVEPOINT for individual test isolation within single outer transaction.
BEGIN;

-- ============================================================
-- PHASE 0: Prerequisite Setup (run once before tests)
-- ============================================================
-- Seed Tenant records first (required for FK constraints)
-- Must be run under application or admin role with INSERT on tenants table
INSERT INTO tenants (tenant_id, tenant_name) VALUES
    ('11111111-1111-1111-1111-111111111111'::uuid, 'Test Tenant A'),
    ('22222222-2222-2222-2222-222222222222'::uuid, 'Test Tenant B');

-- ============================================================
-- PHASE 1: Fixture Seeding (executed under tenant contexts)
-- ============================================================
-- Seed Tenant A's data with proper tenant context
SET LOCAL app.current_tenant = '11111111-1111-1111-1111-111111111111';

-- Use valid UUID for job_id (schema: job_id UUID PRIMARY KEY DEFAULT gen_random_uuid())
-- Required columns: job_id, tenant_id, status, request_fingerprint, file_hash, file_path, file_size, idempotency_key
INSERT INTO scan_jobs (job_id, tenant_id, status, request_fingerprint, file_hash, file_path, file_size, idempotency_key)
VALUES ('aaaaaaaa-1111-1111-1111-111111111111'::uuid, '11111111-1111-1111-1111-111111111111'::uuid, 
        'ACCEPTED', 'hash-1', 'a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2', 
        '/staging/test-a.dat', 1024, 'test-key-a');

-- Required columns: job_id, tenant_id, scanner_engine, finding_type, severity, description
INSERT INTO findings (job_id, tenant_id, scanner_engine, finding_type, severity, description)
VALUES ('aaaaaaaa-1111-1111-1111-111111111111'::uuid, '11111111-1111-1111-1111-111111111111'::uuid, 
        'clamav', 'test', 'HIGH', 'tenant-a-test-finding');

-- Seed Tenant B's data with proper tenant context
SET LOCAL app.current_tenant = '22222222-2222-2222-2222-222222222222';

INSERT INTO scan_jobs (job_id, tenant_id, status, request_fingerprint, file_hash, file_path, file_size, idempotency_key)
VALUES ('bbbbbbbb-2222-2222-2222-222222222222'::uuid, '22222222-2222-2222-2222-222222222222'::uuid, 
        'ACCEPTED', 'hash-2', 'b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2', 
        '/staging/test-b.dat', 2048, 'test-key-b');

INSERT INTO findings (job_id, tenant_id, scanner_engine, finding_type, severity, description)
VALUES ('bbbbbbbb-2222-2222-2222-222222222222'::uuid, '22222222-2222-2222-2222-222222222222'::uuid, 
        'clamav', 'test', 'LOW', 'tenant-b-test-finding');

-- Reset tenant context after seeding (before RLS tests)
RESET app.current_tenant;

-- ============================================================
-- PHASE 2: Tenant Isolation Tests (Executable Assertions)
-- ============================================================
-- Test 1: Under Tenant A context, verify only Tenant A's records are visible
SAVEPOINT test_tenant_a;
SET LOCAL app.current_tenant = '11111111-1111-1111-1111-111111111111';

-- ASSERTION: Tenant A should see exactly 1 finding (only tenant-a-test-finding)
DO $$
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM findings;
    IF v_count != 1 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Expected 1 finding for Tenant A, got %. Test FAILED.', v_count
            USING HINT = 'RLS policy did not properly filter findings to tenant context.';
    END IF;
    RAISE NOTICE 'ASSERTION PASSED: Tenant A sees exactly 1 finding. Test PASSED.';
END $$;

-- ASSERTION: Tenant A should see exactly 1 scan_job
DO $$
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM scan_jobs;
    IF v_count != 1 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Expected 1 scan_job for Tenant A, got %. Test FAILED.', v_count
            USING HINT = 'RLS policy did not properly filter scan_jobs to tenant context.';
    END IF;
    RAISE NOTICE 'ASSERTION PASSED: Tenant A sees exactly 1 scan_job. Test PASSED.';
END $$;

-- ASSERTION: Tenant B data should NOT be visible from Tenant A context
DO $$
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM findings 
    WHERE tenant_id = '22222222-2222-2222-2222-222222222222'::uuid;
    IF v_count != 0 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Tenant A can see Tenant B findings (count=%). Test FAILED.', v_count
            USING HINT = 'RLS policy allowed cross-tenant data leakage.';
    END IF;
    RAISE NOTICE 'ASSERTION PASSED: Tenant A cannot see Tenant B findings. Test PASSED.';
END $$;

ROLLBACK TO SAVEPOINT test_tenant_a;

-- Test 2: Under Tenant B context, verify only Tenant B's records are visible
SAVEPOINT test_tenant_b;
SET LOCAL app.current_tenant = '22222222-2222-2222-2222-222222222222';

-- ASSERTION: Tenant B should see exactly 1 finding (only tenant-b-test-finding)
DO $$
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM findings;
    IF v_count != 1 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Expected 1 finding for Tenant B, got %. Test FAILED.', v_count
            USING HINT = 'RLS policy did not properly filter findings to tenant context.';
    END IF;
    RAISE NOTICE 'ASSERTION PASSED: Tenant B sees exactly 1 finding. Test PASSED.';
END $$;

-- ASSERTION: Tenant B should see exactly 1 scan_job
DO $$
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM scan_jobs;
    IF v_count != 1 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Expected 1 scan_job for Tenant B, got %. Test FAILED.', v_count
            USING HINT = 'RLS policy did not properly filter scan_jobs to tenant context.';
    END IF;
    RAISE NOTICE 'ASSERTION PASSED: Tenant B sees exactly 1 scan_job. Test PASSED.';
END $$;

-- ASSERTION: Tenant A data should NOT be visible from Tenant B context
DO $$
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM findings 
    WHERE tenant_id = '11111111-1111-1111-1111-111111111111'::uuid;
    IF v_count != 0 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Tenant B can see Tenant A findings (count=%). Test FAILED.', v_count
            USING HINT = 'RLS policy allowed cross-tenant data leakage.';
    END IF;
    RAISE NOTICE 'ASSERTION PASSED: Tenant B cannot see Tenant A findings. Test PASSED.';
END $$;

ROLLBACK TO SAVEPOINT test_tenant_b;

-- Test 3: Under unset tenant context, no tenant records should be visible
-- RLS policy: tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid
-- When GUC is NULL: NULLIF(NULL, '') = NULL, NULL::uuid = anything yields NULL (not true), row filtered out
SAVEPOINT test_unset_tenant;
RESET app.current_tenant;

-- ASSERTION: No findings should be visible when tenant context is unset
DO $$
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM findings;
    IF v_count != 0 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Found % findings with unset tenant context. Test FAILED.', v_count
            USING HINT = 'RLS policy did not block all rows when tenant context is unset.';
    END IF;
    RAISE NOTICE 'ASSERTION PASSED: No findings visible with unset tenant context. Test PASSED.';
END $$;

-- ASSERTION: No scan_jobs should be visible when tenant context is unset
DO $$
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM scan_jobs;
    IF v_count != 0 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Found % scan_jobs with unset tenant context. Test FAILED.', v_count
            USING HINT = 'RLS policy did not block all rows when tenant context is unset.';
    END IF;
    RAISE NOTICE 'ASSERTION PASSED: No scan_jobs visible with unset tenant context. Test PASSED.';
END $$;

ROLLBACK TO SAVEPOINT test_unset_tenant;

-- ============================================================
-- PHASE 3: INSERT Validation Tests (Executable Assertions)
-- ============================================================
-- PREREQUISITE: Verify test role has INSERT privilege and is NOT superuser/BYPASSRLS
-- SQLSTATE 42501 is raised for BOTH privilege errors AND RLS violations
-- This test must run under a non-superuser, non-BYPASSRLS role with explicit INSERT privileges

-- Pre-test verification: Ensure test role has required privileges and cannot bypass RLS
-- Must use CURRENT_USER (effective role) rather than SESSION_USER to check actual privileges
-- when running under SET ROLE or other role-switching mechanisms
DO $$
DECLARE
    v_is_superuser BOOLEAN;
    v_has_bypassrls BOOLEAN;
    v_has_insert_priv BOOLEAN;
BEGIN
    -- Check if effective user is superuser (superusers bypass RLS silently)
    SELECT rolsuper INTO v_is_superuser FROM pg_roles WHERE rolname = CURRENT_USER;
    IF v_is_superuser THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Effective user is a superuser. Superusers bypass RLS - test results unreliable. Test FAILED.'
            USING HINT = 'Run tests under a non-superuser role.';
    END IF;
    
    -- Check if effective user has BYPASSRLS attribute (bypasses RLS silently)
    SELECT rolbypassrls INTO v_has_bypassrls FROM pg_roles WHERE rolname = CURRENT_USER;
    IF v_has_bypassrls THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Effective user has BYPASSRLS attribute. RLS is bypassed - test results unreliable. Test FAILED.'
            USING HINT = 'Run tests under a role WITHOUT BYPASSRLS attribute.';
    END IF;
    
    -- Check if effective user has INSERT privilege on findings table
    -- Using has_table_privilege() to check effective privileges (accounts for granted roles)
    SELECT has_table_privilege(CURRENT_USER, 'public.findings', 'INSERT') INTO v_has_insert_priv;
    IF NOT v_has_insert_priv THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Effective user lacks INSERT privilege on findings table. Test FAILED.'
            USING HINT = 'Grant INSERT privilege on findings table to the effective user role.';
    END IF;
    
    RAISE NOTICE 'ASSERTION PASSED: Test role has INSERT privilege and cannot bypass RLS. Prerequisites verified.';
END $$;

-- Test 4: Verify INSERT with CORRECT tenant_id succeeds (positive control)
-- When current_tenant = target_tenant AND job exists: INSERT should succeed
SAVEPOINT test_valid_insert;
SET LOCAL app.current_tenant = '11111111-1111-1111-1111-111111111111';

-- ASSERTION: INSERT with correct tenant_id should succeed
DO $$
DECLARE
    v_affected_rows INTEGER := 0;
BEGIN
    -- Insert a new finding for an existing Tenant A job
    -- RLS WITH CHECK allows this because tenant_id matches current_tenant context
    INSERT INTO findings (job_id, tenant_id, scanner_engine, finding_type, severity, description)
    VALUES ('aaaaaaaa-1111-1111-1111-111111111111'::uuid, 
            '11111111-1111-1111-1111-111111111111'::uuid, 
            'clamav', 'test_valid', 'HIGH', 'valid-tenant-finding');
    
    GET DIAGNOSTICS v_affected_rows = ROW_COUNT;
    
    IF v_affected_rows != 1 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Expected 1 row inserted, got %. Test FAILED.', v_affected_rows
            USING HINT = 'INSERT with correct tenant_id should succeed.';
    END IF;
    
    RAISE NOTICE 'ASSERTION PASSED: INSERT with correct tenant_id succeeded (1 row affected). Test PASSED.';
EXCEPTION
    WHEN SQLSTATE '42501' THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: RLS blocked INSERT with correct tenant_id. Test FAILED.'
            USING HINT = 'RLS policy WITH CHECK incorrectly blocked valid INSERT.';
    WHEN OTHERS THEN
        RAISE;
END $$;

-- ASSERTION: The new finding should be visible in Tenant A context
DO $$
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM findings 
    WHERE job_id = 'aaaaaaaa-1111-1111-1111-111111111111'::uuid 
      AND tenant_id = '11111111-1111-1111-1111-111111111111'::uuid;
    
    IF v_count != 1 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: New finding not visible after INSERT (expected 1, got %). Test FAILED.', v_count
            USING HINT = 'INSERT succeeded but row not visible in tenant context.';
    END IF;
    
    RAISE NOTICE 'ASSERTION PASSED: New finding visible in Tenant A context. Test PASSED.';
END $$;

ROLLBACK TO SAVEPOINT test_valid_insert;

-- Test 5: Verify INSERT with WRONG tenant_id fails with RLS error (SQLSTATE 42501)
-- CRITICAL: SQLSTATE 42501 can be raised for BOTH privilege errors AND RLS violations
-- This test must verify INSERT privilege exists BEFORE attributing 42501 to RLS
-- Pre-test verification (lines 1798-1830): Verified test role has INSERT privilege and is NOT superuser/BYPASSRLS
-- When current_tenant ≠ tenant_id in row data: INSERT should fail with SQLSTATE 42501
SAVEPOINT test_invalid_insert;
SET LOCAL app.current_tenant = '11111111-1111-1111-1111-111111111111';

-- ASSERTION: Cross-tenant INSERT should be blocked by RLS
-- CRITICAL: This test verifies INSERT privilege exists in pre-test (lines 1798-1830), so SQLSTATE 42501 means RLS violation (not privilege error)
-- We are in Tenant A context, attempting to INSERT Tenant B data
DO $$
BEGIN
    -- Attempt to insert a finding for Tenant B while in Tenant A context
    -- RLS WITH CHECK blocks this because tenant_id doesn't match current_tenant context
    -- We verified INSERT privilege in pre-test (lines 1798-1830), so 42501 here means RLS violation
    INSERT INTO findings (job_id, tenant_id, scanner_engine, finding_type, severity, description)
    VALUES ('bbbbbbbb-2222-2222-2222-222222222222'::uuid, 
            '22222222-2222-2222-2222-222222222222'::uuid, 
            'clamav', 'test_wrong', 'LOW', 'cross-tenant-finding');
    
    -- ASSERTION FAILURE: If we get here, RLS failed - INSERT unexpectedly succeeded
    RAISE EXCEPTION 'ASSERTION FAILURE: CROSS-TENANT INSERT succeeded unexpectedly. Test FAILED.'
        USING HINT = 'RLS policy WITH CHECK clause did not prevent cross-tenant INSERT.';
EXCEPTION
    WHEN SQLSTATE '42501' THEN
        -- Expected: RLS violation (not privilege error, since we verified INSERT privilege in pre-test)
        RAISE NOTICE 'ASSERTION PASSED: CROSS-TENANT INSERT blocked by RLS (SQLSTATE 42501). Test PASSED.';
    WHEN OTHERS THEN
        RAISE;
END $$;

-- CRITICAL VERIFICATION: The INSERT rejection (SQLSTATE 42501 above) is the PRIMARY test for cross-tenant isolation.
-- A SELECT under Tenant A context CANNOT prove a Tenant B row doesn't exist because RLS hides Tenant B rows.
-- The Tenant A finding count check below is only a SANITY CHECK for fixture integrity, NOT proof of cross-tenant rejection.

-- FIXTURE SANITY CHECK: Verify Tenant A finding count unchanged
-- This confirms the test environment started from expected state; it does NOT prove cross-tenant rejection.
-- Cross-tenant INSERT rejection is proven by SQLSTATE 42501 in the primary test above (lines 1905-1914).
DO $$
DECLARE
    tenant_a_finding_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO tenant_a_finding_count FROM findings 
    WHERE tenant_id = '11111111-1111-1111-1111-111111111111'::uuid;
    
    IF tenant_a_finding_count != 1 THEN
        RAISE EXCEPTION 'ASSERTION FAILURE: Tenant A finding count changed (expected 1, got %). Test FAILED.', tenant_a_finding_count
            USING HINT = 'Unexpected fixture state change - test isolation compromised.';
    END IF;
    
    RAISE NOTICE 'ASSERTION PASSED: Tenant A fixture count unchanged (1) - test environment verified.';
END $$;

ROLLBACK TO SAVEPOINT test_invalid_insert;

-- ============================================================
-- PHASE 4: Cleanup
-- ============================================================
-- Final ROLLBACK removes all test fixtures
ROLLBACK;
```

**Test Execution Requirements:**
- Tests MUST run under a non-superuser role WITHOUT BYPASSRLS attribute
- The test role must have explicit table privileges: SELECT, INSERT, UPDATE, DELETE on tenant-isolated tables
- Running tests under a superuser or BYPASSRLS role will produce false positives - RLS violations are silently bypassed
- Use `\set ON_ERROR_STOP on` or `ON_ERROR_STOP = true` in psql to ensure script fails on unexpected errors

**Fixture Seeding Performed Separately:**
- Tenant records seeded in Phase 0 (outside RLS test scope)
- Scan jobs seeded with all required NOT NULL columns: `job_id`, `tenant_id`, `status`, `request_fingerprint`, `file_hash`, `file_path`, `file_size`, `idempotency_key`
- Findings seeded with all required NOT NULL columns: `job_id`, `tenant_id`, `scanner_engine`, `finding_type`, `severity`, `description`
- Each scan_jobs row inserted before its findings row (foreign key constraint `fk_findings_tenant_job`)

**Test Data Summary:**
- Tenant A: `11111111-1111-1111-1111-111111111111` - job `aaaaaaaa-1111-1111-1111-111111111111` with HIGH finding
- Tenant B: `22222222-2222-2222-2222-222222222222` - job `bbbbbbbb-2222-2222-2222-222222222222` with LOW finding

**Unset Tenant Context Behavior:**
- RLS policy: `tenant_id = current_setting('app.current_tenant', true)::uuid`
- When GUC is NULL (not set): `NULL::uuid = tenant_id` evaluates to NULL, NOT TRUE, so row is filtered out
- This correctly blocks all tenant data access when tenant context is missing
- **NOTE:** Policies use `current_setting('app.current_tenant', true)` without `NULLIF` - if a client sends an empty string, it will be cast to `'uuid'` type which may raise an error. Consider using `tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid` in policies to safely handle empty string cases.

**Unresolved Issues:**
- File integrity verification: `file_hash` column exists but is not verified against actual file content before CLEAN status
- `v_required_stages` is hardcoded to 1 in `commit_job_results()` function
- Recovery process for stale IN_PROGRESS jobs after lease expiry not verified

### A.9 Function Verification

**DOCUMENTATION / STATIC CODE INSPECTION — NOT RUNTIME VALIDATED**

Based on schema documentation at lines 946-1090:

```sql
CREATE OR REPLACE FUNCTION commit_job_results(
    p_job_id uuid,
    p_tenant_id uuid,
    p_lease_id uuid,
    p_worker_id text,
    p_lease_version bigint,
    p_scanner_engine text,
    p_stage_order integer,
    p_results_data jsonb,
    p_findings jsonb  -- Required JSONB array of normalized Structure B findings; use [] when empty
) RETURNS void
LANGUAGE plpgsql
```

**Audit Findings:**

1. **Tenant Isolation Validation (lines 974-988):**
   - Locks `scan_jobs` row with `FOR UPDATE` WHERE `job_id = p_job_id AND lifecycle_state = 'IN_PROGRESS'`
   - Retrieves `lifecycle_state` as `v_job_status`
   - **Critical check:** Raises exception if `v_actual_tenant_id != p_tenant_id`
   - `p_tenant_id` is validated BEFORE any INSERT operations

2. **Lease Ownership Validation (lines 990-1016):**
   - Locks `worker_leases` WHERE `lease_id = p_lease_id AND job_id = p_job_id AND tenant_id = p_tenant_id AND lease_status = 'ACTIVE'`
   - Validates `lease_version` matches (fencing/token check) - raises `invalid_transaction_state` if stale
   - Validates `worker_id` matches - raises `invalid_authorization` if wrong worker
   - Validates `lease_expiry > v_current_time` - raises `serialization_failure` if expired

3. **WRITE Operations Use Validated Tenant ID:**
   - Line 1019: `INSERT INTO scanner_stage_results (tenant_id, ...)` uses `p_tenant_id` directly
   - Lines 1026-1034: `INSERT INTO findings ...` uses `p_tenant_id` from JSON array elements
   - Both INSERTs use the validated `p_tenant_id`, not an untrusted caller value

4. **Lock Ordering (lines 971-979, 990-998):**
   - `scan_jobs` locked first with `FOR UPDATE`
   - `worker_leases` locked second with `FOR UPDATE`
   - Consistent with `recover_expired_leases()` lock ordering (line 1125: scan_jobs → worker_leases)
   - **Does NOT prove deadlock prevention** - consistent ordering reduces but does not eliminate risk

5. **BENIGN Verdict Requirements (lines 1051-1075):**
   - Condition: `v_completed_stages >= v_required_stages` AND `v_failed_stages = 0` AND `NOT v_has_high_or_critical`
   - **CRITICAL:** `v_required_stages := 1` is hardcoded - not derived from schema/configuration
   - If `v_completed_stages < v_required_stages`: records durable outcome `FAILED` / `PARTIAL` / `UNKNOWN` (no exception raised for incomplete stages without HIGH/CRITICAL findings)
   - If `v_failed_stages > 0`: `lifecycle_state = 'FAILED'`, `completeness = 'PARTIAL'`, `verdict = 'UNKNOWN'`
   - If `v_has_high_or_critical`: `lifecycle_state = 'COMPLETED'` or `FAILED`, `completeness = 'COMPLETE'` or `PARTIAL`, `verdict = 'MALICIOUS'`
   - **Unresolved:** No file integrity verification before BENIGN verdict - only stage completion and finding absence checked

6. **Severity vs Verdict Policy (lines 1024, 1037-1041):**
   - Finding severity: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` - **NO `MALICIOUS` severity level exists** (schema check constraint)
   - MALICIOUS verdict assigned via temporary severity shortcut when `severity IN ('HIGH', 'CRITICAL')`
   - Severity alone is not authoritative proof of malicious classification
   - Finding-level classification mechanism and policy-based mapping remain future design work
   - Detection Policy Layer will eventually determine finding-level classification; `commit_job_results()` uses current hardcoded mapping

7. **Atomic Writes & Exception Handling (lines 1087-1090):**
   - All modifications happen in a single PL/pgSQL function call
   - PL/pgSQL provides implicit transaction handling
   - RAISE EXCEPTION causes automatic transaction rollback
   - Job remains in IN_PROGRESS state on exception - requires recovery process (transitions to RETRY_PENDING or FAILED)

8. **Stale Worker Protection (lines 1077-1088):**
   - Lease UPDATE checks `lease_version = p_lease_version` and `lease_status = 'ACTIVE'`
   - The lease UPDATE uses `GET DIAGNOSTICS ... ROW_COUNT` to verify exactly one row was released.
       - If the affected-row count is not exactly 1, the function raises an exception and the transaction rolls back.
   - A stale worker cannot release another worker's lease because lease ID, job ID, lease version, and ACTIVE status are validated.
   - Example UPDATE: `UPDATE worker_leases SET lease_status = 'RELEASED', ... WHERE lease_id = p_lease_id AND ... RETURNING lease_status`

**Verification for affected-row checks:**
```sql
-- Pattern: UPDATE with RETURNING for affected-row verification
UPDATE worker_leases 
    SET lease_status = 'RELEASED', released_at = NOW()
    WHERE lease_id = p_lease_id AND job_id = p_job_id AND tenant_id = p_tenant_id
      AND lease_version = p_old_version AND lease_status = 'ACTIVE'
    RETURNING lease_status;
-- Application should verify exactly 1 row returned; 0 rows = stale/expired lease
```

**Unresolved Defects (NOT FIXED - requires implementation):**
- **CRITICAL:** No file integrity verification (hash/match) before assigning BENIGN verdict
- BENIGN verdict can be assigned even if original file has been modified post-scan
- Recovery process must detect stale IN_PROGRESS jobs after lease expiry
- `commit_job_results()` has THREE `UPDATE scan_jobs` statements (lines 1174, 1183, 1191) with NO affected-row verification
- `commit_job_results()` has ONE `UPDATE worker_leases` statement (lines 1199-1206) with NO affected-row verification (note: intentionally silent per line 1208 comment)
- `claim_worker_leases()` UPDATE scan_jobs uses `IF NOT FOUND` for affected-row check ✅
- `claim_worker_leases()` INSERT worker_leases uses `RETURNING * INTO v_lease`; the unique active lease index enforces at most one ACTIVE lease per job; **NOTE:** This is a robustness recommendation only - the constraint provides correctness guard but does not independently verify that the INSERT ... RETURNING returned a row; DEFENSIVE ROBUSTNESS recommendation: add `IF v_lease IS NULL THEN RAISE EXCEPTION...` after INSERT (NOT IMPLEMENTED - requires code change)
- Expired-lease recovery process for transitioning stale IN_PROGRESS jobs to appropriate state (implementation required)
- `v_required_stages` is hardcoded to 1 in `commit_job_results()` function (configuration required)

**`claim_worker_leases()` Function (lines 928-1010):**
- Lock order: `scan_jobs` → `worker_leases` (prevents deadlocks with commit_job_results)
- Uses `tenant_id` from `scan_jobs` in composite foreign key reference

**`recover_expired_leases()` Function (lines 1128-1128+?):**
- Uses `tenant_id` from `scan_jobs` for tenant isolation
- Lock order: `FOR UPDATE OF j SKIP LOCKED` on scan_jobs, then worker_leases

**Summary:** Functions validate tenant isolation at multiple points:
1. Job belongs to correct tenant (before any INSERT)
2. Lease belongs to same job and tenant  
3. All INSERTs use validated tenant_id
4. Worker identity and lease version verified before modification
5. **MISSING:** No file-integrity verification (hash/match) before assigning BENIGN verdict; file could be modified post-scan

### 10.2 Durable Queue Source of Truth

- **PostgreSQL is the durable source of truth**
- Redis is optional for in-memory queue optimization
- **Do not duplicate queue state** across PostgreSQL and Redis without explicit consistency and recovery design
- Job state transitions always recorded in PostgreSQL first

---

## 11. Duplicate Submission and Idempotency

### 11.1 Atomic Idempotency Design

Duplicate detection must use database-enforced constraints, not application-level SELECT-then-INSERT patterns:

```sql
-- Use INSERT ... ON CONFLICT for atomic idempotency
INSERT INTO scan_jobs (job_id, tenant_id, file_hash, ...)
VALUES (%s, %s, %s, ...)
ON CONFLICT (job_id) DO NOTHING;
```

### 11.2 Result Reuse Considerations

Returning cached CLEAN or INFECTED results must consider compatibility of:
- Scanner engine version
- Signature database version
- YARA rule version
- Tenant-specific policy context
- Analysis configuration (e.g., recursion depth, timeout limits)

**Result Cache Design:**
Scan results are reused only when the `scan_results_cache` primary key (file_hash + tenant_id + scan_profile_fingerprint + scanner_engine + scanner_version + signature_version + yara_rule_version + ml_model_version + config_hash) matches perfectly. The `scan_profile_fingerprint` captures canonical scan request parameters (engine choice, policy settings, timeout limits) for proper cache compatibility. Note: `request_fingerprint` (submission-level idempotency) is separate from `scan_profile_fingerprint` (scan-cache compatibility). If any version, configuration parameter, or scan profile differs, a new scan must be performed. Separate submissions (unique `job_id`) always maintain their own audit trail but may reference shared result data.

**Status:** PROPOSAL

### 11.3 Submission vs. Job Traceability

Each submission receives a new job_id; duplicate files share scan outcomes but maintain separate job records for audit trail.

**Status:** PROPOSAL

---

## 12. Interrupted and Resumable Uploads

### 12.1 Chunked Upload Protocol

```
Client Upload → Chunked Transfer (session ID, position, checksum) → Disk-Backed Staging
```

**No Assembly Buffer:** Uploads stream directly to disk; never buffer complete file in RAM.

### 12.2 Upload Session Management

**Required Columns:**
- `session_id` (UUID) - Unique session identifier
- `tenant_id` (UUID) - Ownership
- `file_path` (TEXT) - Server-generated staging path (never client-supplied)
- `file_size` (BIGINT) - Expected total size
- `file_hash` (TEXT) - SHA-256 for integrity verification
- `created_at` (TIMESTAMP) - Session start
- `expires_at` (TIMESTAMP) - Expiration deadline
- `state` (TEXT) - UPLOADING, COMPLETE, STALE

### 12.3 Chunk Protocol

- Client provides: session_id, chunk_position (0-based), chunk_checksum (SHA-256 of chunk)
- Server validates chunk against expected file hash incrementally
- Missing chunks detected via position gap analysis
- No complete-file RAM buffering

### 12.4 Completion and Verification

```python
computed_hash = hashlib.sha256()
for chunk in upload_stream:
    computed_hash.update(chunk.data)
    write_to_staging(chunk.data)

# Finalize when all chunks received
if computed_hash.hexdigest() == expected_hash:
    mark_upload_complete()
    transition_to_accepted()
else:
    raise IntegrityError("Hash mismatch")
```

### 12.5 Upload Recovery State

| State | Condition | Action |
|-------|-----------|--------|
| UPLOADING | Session active, not expired | Accept new chunks |
| COMPLETE | All chunks received, hash verified | Transition to ACCEPTED |
| STALE | No activity for timeout period | Abort, cleanup staging file |

**Key Distinction:** Upload completion (COMPLETE) is separate from scan acceptance (ACCEPTED). Files can have complete upload but fail validation before queuing.

**Status:** APPROVED

---

## 13. Resource Management and Scan Scheduling

### 13.1 Resource Monitoring

The Resource Management Layer continuously monitors:

| Metric | Windows Source | Cloud Source | Purpose |
|--------|----------------|--------------|---------|
| Available RAM | `GlobalMemoryStatusEx` | `/proc/meminfo` | Prevent memory exhaustion |
| CPU Utilization | `GetSystemTimes` | `/proc/stat` | Throttle when overloaded |
| Available Disk Space | `GetDiskFreeSpaceEx` | Filesystem stats | Prevent staging failures |
| Active Scan Jobs | Database query | Database query | Concurrency control |
| Worker Memory Usage | Per-worker metrics | Per-worker metrics | Detect leaks, enforce limits |
| Scanner Timeouts | Configurable | Configurable | Prevent runaway scans |
| Upload Bandwidth | Network interface counters | Network interface counters | Rate limiting |
| Queue Depth | Database count queries | Database count queries | Backpressure |
| Queue Latency | Timestamp analysis | Timestamp analysis | Progress monitoring |

**Status:** PROPOSAL - Monitoring adapters needed for platform-specific sources

### 13.2 Bounded Worker Concurrency

Worker pools enforce configurable concurrency limits:

```python
MAX_WORKERS = 4  # PROVISIONAL - calibrate via benchmarks
worker_semaphore = asyncio.Semaphore(MAX_WORKERS)

async def scan_worker(job):
    async with worker_semaphore:
        result = await execute_scan(job)
        return result
```

Per-tenant quotas prevent resource monopolization:
- Maximum concurrent jobs per tenant is configurable based on deployment resources
- Shared pool with fair queuing

**Status:** PROVISIONAL - Requires benchmark validation in production environment

---

### 13.3 Per-Scanner Resource Limits

Resource limits are deployment-specific and must be validated against actual performance:

| Scanner | CPU Limit | Memory Limit | Timeout | Status |
|---------|-----------|--------------|---------|--------|
| ClamAV | Provisional | Provisional | Provisional | PROVISIONAL |
| YARA | Provisional | Provisional | Provisional | PROVISIONAL |
| ML Inference | Provisional | Provisional | Provisional | PROVISIONAL |

**Important:** Fixed resource budgets are not architectural commitments. Scanner resource limits are operational configuration values and must be validated against actual performance.

Limits must be:

- Tuned using representative benchmark evidence on the target hardware.
- Configurable independently for each scanner and deployment environment.
- Appropriate for available CPU, memory, storage and concurrency.
- Enforced so that one scanner cannot consume unlimited resources or destabilize other scanning workloads.
- Reviewed and adjusted when hardware, scanner versions, workloads or deployment configurations change.

Provisional values must not be treated as approved production limits until benchmark validation is complete.

### 13.4 Queue Management and Backpressure

**Queue Structure:**
- PostgreSQL priority queue for durability
- Optional Redis cache for in-memory speed
- Per-tenant queue isolation

**Backpressure Mechanism:**
- Queue depth monitoring triggers scaling alerts
- Operational quotas (configurable) provide backpressure
- Never silently discard accepted jobs
- Reject new submissions with HTTP 429 only when explicit resource policies require it

**Operational Quotas:** Configurable limits that protect the system from resource exhaustion without hardcoded thresholds.

### 13.5 Worker Recovery

Workers detect failures through:

1. **Lease expiration**: Worker leases expire when the required heartbeat is not received before the lease deadline.
2. **Process crash**: OS-level detection (systemd/supervisor)
3. **Health check failure**: `/healthz` endpoint returns unhealthy

**Recovery process:**

- The recovery process detects expired worker leases and evaluates the job's remaining retry allowance through `recover_expired_leases()`.
- If retries remain, the job transitions to `RETRY_PENDING` and `retry_count` is incremented.
- If retries are exhausted, the job transitions to `FAILED` with `PARTIAL` completeness and `UNKNOWN` verdict.
- Jobs in `RETRY_PENDING` become eligible for a subsequent worker claim.
- Alerts for exhausted retries are a proposed operational behavior; alerting implementation and delivery are not established by this recovery workflow.

**Status:** APPROVED

---

## 14. Streaming and Storage Architecture

### 14.1 Streaming-First Design

File processing follows a streaming pattern to minimize memory usage:

```
Client Upload → Chunked Transfer → Fixed-Size Buffers → Increment SHA-256 → Stage File → Scan
```

**Memory Complexity:**
- Memory is bounded by configured buffer sizes, worker overhead, and active concurrency
- Hash computation uses O(1) memory
- Processing time is proportional to file size
- Total read/hash/scan time depends on file size and scanner performance

### 14.2 Buffer Management

```python
BUFFER_SIZE = 64 * 1024  # 64 KB chunks
hash_obj = hashlib.sha256()

async def process_chunk(chunk):
    hash_obj.update(chunk)
    await write_to_staging(chunk)
```

### 14.3 Disk-Backed Staging

Files staged to disk before scanning:

```
Upload Directory → Staging Area → Scanner → Cleanup
```

- Temporary staging uses isolated, quota-limited directory
- Disk usage tracked per tenant
- Cleanup on completion or failure

### 14.4 Integrity Verification

SHA-256 computed incrementally, verified after staging:

```python
# During upload
hash_obj = hashlib.sha256()
for chunk in upload_stream:
    hash_obj.update(chunk)
    staging_file.write(chunk)

# Verification after upload
computed_hash = hash_obj.hexdigest()
if computed_hash != expected_hash:
    raise IntegrityError("Hash mismatch")
```

### 14.5 Crash Recovery

System state recovery after crashes:

1. Jobs with lifecycle_state IN_PROGRESS and expired lease → RETRY_PENDING
2. Partially uploaded files → cleaned up after timeout
3. Staging files → cleaned up, file re-queued
4. Workers restart, resume from database state

---

## 15. Scanner Limitations

### 15.1 ClamAV Limitations

- INSTREAM protocol has implementation-defined maximum (typically 100 MB)
- Memory usage depends on stream buffering implementation
- Some scan engines cannot process compressed archives exceeding their limits
- Staged-file alternatives available for larger files
- Scanner-specific unsupported formats must never produce CLEAN result

### 15.2 YARA Limitations

- Rule matching may have file size limits
- Complex rules may cause performance degradation
- Memory usage varies with rule complexity

### 15.3 Error Handling Principle

CRITICAL: Scanner errors NEVER produce a CLEAN result.

SCAN_ERROR: Represents scanner or infrastructure failures. A successfully recorded scanner-stage failure contributes to the job-level outcome calculation through commit_job_results(). It does not independently schedule a job-level retry.

RETRY_PENDING: A job-level lifecycle state entered through recover_expired_leases() when a worker lease expires and retry allowance remains. It is not a scanner-stage result.

INCOMPLETE: Represents partial scan results where the required scan work has not been successfully completed. Partial results must never be treated as CLEAN.

The documented job-level retry mechanism is initiated by expired worker lease recovery. Scanner-stage retry behavior is not independently defined by the current architecture.

---

## 16. Windows USN Journal Integration

The USN (Update Sequence Number) Journal provides efficient change detection:

- Tracks file modifications without full filesystem scans
- Filter changes by volume and file characteristics
- Requires administrator privileges for change-journal operations (Microsoft documentation specifies administrative rights, not FILE_READ_DATA/FILE_EXECUTE access)

**Important:** USN Journal ID is unsigned 64-bit; USN values are signed 64-bit. Journal deletion/recreation invalidates all stored cursor positions.

Use case: Monitor watched directories for new files requiring scanning.

**Reference:** Windows SDK Documentation

---

## 17. Monitoring and Health

### 17.1 Health Check Pattern

Services implement three-tier health:
1. **Liveness**: Is process running?
2. **Readiness**: Is service accepting requests?
3. **Startup**: Is initialization complete?

**Deadline Enforcement:**
```python
deadline = time.monotonic() + HEALTH_CHECK_TIMEOUT

# Multiple validation steps
if time.monotonic() >= deadline:
    return False, "timeout"

response = fetch_from_dependency()
if time.monotonic() >= deadline:
    return False, "deadline exceeded"

if not validate_response(response):
    return False, "invalid response"
```

### 17.2 Metrics Collection

Key operational metrics:
- Queue depth per tenant
- Average wait time
- Scan duration percentiles
- Worker utilization
- Resource exhaustion events

---

## 18. Deployment Architecture

### 18.1 Phase 1 (Current)

**Local Development:**
- All services on developer laptop
- Docker Compose orchestration
- PostgreSQL local
- Qwen3 through Ollama

### 18.2 Phase 3 (Future) - Full Cloud

- All central services cloud-hosted
- GPU-accelerated Qwen3
- Managed PostgreSQL 16 with RLS
- Container orchestration (Kubernetes) - ONLY when scale/operational requirements justify

**Cloud Migration Principle:** Build Wryaith locally, deploy the complete central intelligence platform to the cloud for production.

---

## 19. Security Controls

### 19.1 File Isolation

Uploaded samples treated as untrusted:
- Isolated scanning containers
- Resource limits (CPU, memory, disk)
- Network isolation (no external access)
- Timeout enforcement
- Safe cleanup on completion

### 19.2 AI Security Controls

- Tools output treated as untrusted data
- Prompt injection defense through input sanitization
- Tool argument validation before execution
- Authorization enforced outside model
- No unrestricted shell/filesystem access
- Destructive actions require explicit approval

---

## 20. Testing and Validation Plan

### 20.1 Load Testing Scenarios

These are **target test cases**, NOT performance claims or capacity guarantees. 10,000 files is an **optional load-testing scenario**, not a target workload:

| Scenario | Target | Purpose |
|----------|--------|---------|
| 100 files | Mixed sizes (1 KB - 10 MB) | Baseline functionality |
| 1,000 files | Mixed sizes with duplicates | Queue throughput |
| 10,000 files | Optional load test | Stress testing (not required V1 capacity) |
| Larger workloads | When resources permit | Future scaling verification |
| Mixed file sizes | 1 KB to 100 MB | Size boundary testing |
| Worker crashes | Simulate during scan | Recovery testing |
| Restarts | System-wide restart | State persistence |
| Interrupted uploads | Cancel mid-transfer | Error handling |
| Disk exhaustion | Fill staging area | Resource exhaustion handling |
| Scanner failures | Force timeout/error | Retry mechanism |
| Duplicate submissions | Same hash multiple times | Deduplication |

**Status:** DEFERRED - Test implementation occurs during development phase

---

## 21. Technical References

1. **ClamAV INSTREAM Protocol**  
   https://docs.clamav.net/manual/Usage/ClamdProtocol.html

2. **CreateFile, FILE_FLAG_OPEN_REPARSE_POINT**  
   https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew

3. **FILE_ID_INFO Structure**  
   https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_id_info

4. **PostgreSQL Row-Level Security**  
   https://www.postgresql.org/docs/current/ddl-rowsecurity.html

5. **USN Journal**  
   https://learn.microsoft.com/en-us/windows/win32/deviceshadow/using-the-usn-journal

---

## 21. JWT-Based Quarantine Authorization

Files that have been identified as infected are moved to `QUARANTINED` status in the `staging_files` table. Direct filesystem access to restore these files must be protected by tenant-authorized tokens to prevent unauthorized access to potentially malicious content.

### 21.1 Quarantine Restoration Overview

When a file receives an `INFECTED` verdict, the system:
1. Updates `staging_files.status = 'QUARANTINED'`
2. Optionally moves the file to an isolated quarantine storage area
3. Preserves the `file_hash`, `tenant_id`, `storage_path`, and `staging_id` for audit and potential restoration
4. Blocks further processing until explicitly restored or permanently deleted

### 21.2 JWT Authorization Flow

```
+-------------------+     1. Request Quarantine Restoration
|  Tenant Admin App |
+-------------------+
         |
         v
+-------------------+     2. App Requests JWT from Auth Service
|  Auth Service     |-----> Verify tenant membership via OIDC/SAML
|  (Identity Provider) |
+-------------------+
         |
         v
+-------------------+     3. Issue JWT with Quarantine Claims
|  Auth Service     |
+-------------------+
         |
         v
+-------------------+     4. App Presents JWT to Quarantine Restore API
|  Quarantine API   |-----> Verify JWT signature, expiry, issuer, audience
+-------------------+
         |
         v
+-------------------+     5. Validate staging_id Ownership (RLS)
|  Database         |<---- Ensure tenant_id matches JWT claims
+-------------------+
         |
         v
+-------------------+     6. Update status & Optionally Move File
|  Filesystem/API   |
+-------------------+
```

### 21.3 JWT Claim Structure

**Status: PROPOSAL** — JWT-based quarantine authorization is proposed, not validated for production use.

Quarantine restoration tokens use a structured JWT payload containing essential claims for authorization and audit.

| Claim | Type | Required | Description |
|-------|------|----------|-------------|
| `iss` | string | YES | Issuer - Must match configured auth service issuer (e.g., `https://auth.wryaith.example`) |
| `sub` | string | YES | Subject - Unique user ID or service account making the request |
| `aud` | string/array | YES | Audience - Must match the quarantine API audience (e.g., `quarantine.wryaith`) |
| `exp` | number | YES | Expiration - Unix timestamp; tokens should be short-lived (5-15 minutes) |
| `iat` | number | RECOMMENDED | Issued At - Unix timestamp for token age validation |
| `jti` | string | RECOMMENDED | JWT ID - Unique identifier for token replay protection |
| `act` | string (UUID) | YES | **Actor Identity** - User/service ID performing the action (authenticated principal) |
| `tenant_id` | string (UUID) | YES | **Tenant Identity** - The tenant context for RLS enforcement |
| `staging_id` | string (UUID) | YES | Target file identifier to restore |
| `action` | string | YES | Must be `restore_quarantine` for restore operations |
| `reason` | string | OPTIONAL | Human-readable reason for restoration |

**Actor Identity vs Tenant Identity Separation:**
- `act` (actor identity): Who is making the request - the authenticated user or service
- `tenant_id` (tenant identity): Which tenant's data is being accessed
- These may differ: a super-admin (act = admin-user) restoring files from another tenant (tenant_id = tenant-uuid)
- RLS enforcement uses `tenant_id` to filter visible rows
- Audit logging records both `act` (who) and `tenant_id` (what they accessed)

### 21.4 JWT Validation Requirements

The quarantine restoration endpoint validates JWT claims before processing:

```python
def validate_quarantine_jwt(token: str, staging_id: UUID) -> Claims:
    """Validate JWT and extract claims for quarantine restoration.
    
    Raises:
        HTTPException: 401 if token invalid, 403 if authorization fails
    """
    # Step 1: Verify signature and standard claims
    payload = jwt.decode(
        token,
        PUBLIC_KEY,
        algorithms=['RS256', 'ES256'],
        issuer=AUTH_ISSUER,
        audience=QUARANTINE_AUDIENCE,
        options={
            'verify_exp': True,
            'verify_iat': True,
            'require': ['exp', 'iat', 'sub', 'aud', 'iss']
        }
    )
    
    # Step 2: Validate action claim
    if payload.get('action') != 'restore_quarantine':
        raise HTTPException(403, 'Invalid action specified')
    
    # Step 3: Verify staging_id matches claim
    if UUID(payload['staging_id']) != staging_id:
        raise HTTPException(403, 'staging_id mismatch in token')
    
    # Step 4: Verify tenant_id matches staging_files.tenant_id via RLS
    tenant_id = UUID(payload['tenant_id'])
    # Database query with RLS active will verify tenant ownership
    # SELECT tenant_id FROM staging_files WHERE staging_id = staging_id
    # RLS policy ensures returning row only if tenant_id = current_tenant
    
    return Claims(**payload)
```

### 21.5 Database Authorization (RLS Enforcement)

RLS policies ensure that even within the restore process, tenant isolation is enforced:

```sql
-- Validate tenant ownership of staging file before restoration
SET LOCAL app.current_tenant = 'tenantuuid-from-jwt';

SELECT staging_id, status, tenant_id 
FROM staging_files 
WHERE staging_id = 'stagingid-from-jwt'
  AND status = 'QUARANTINED';

-- Only returns row if tenant_id matches current_tenant
-- PostgreSQL RLS automatically blocks access to other tenants' files
```

### 21.6 Restoration Authorization Flow

After JWT validation passes, the system performs the restoration:

```sql
-- Within tenant-scoped transaction (SET LOCAL app.current_tenant already set)
BEGIN;

-- Verify file is in QUARANTINED state
SELECT staging_id, storage_path, file_hash, tenant_id 
FROM staging_files 
WHERE staging_id = :staging_id 
  AND status = 'QUARANTINED'
FOR UPDATE;

-- Validate integrity before restoration (optional but recommended)
-- Re-compute hash if file was modified during quarantine period
-- Compare against stored file_hash

-- Update status to indicate restoration
UPDATE staging_files 
SET status = 'RESTORED',
    last_accessed_at = NOW(),
    cleanup_reason = 'Restored by tenant admin: ' || :reason
WHERE staging_id = :staging_id;

-- Optionally move file from quarantine storage to restored path
-- This step is filesystem-dependent and should be idempotent

COMMIT;
```

### 21.7 Security Considerations

**Token Lifetime:** Quarantine restoration tokens should have short expirations (5-15 minutes) to limit the window for misuse.

**Audit Logging:** All restoration attempts must be logged:
- Successful restorations: `staging_id`, `tenant_id`, `user_id`, `timestamp`, `ip_address`, `user_agent`
- Failed attempts: Include failure reason and attempted `staging_id`

**Idempotency:** The restore operation must be idempotent - calling it multiple times with a valid JWT should not cause errors or data corruption.

**Revocation:** Consider maintaining a token denylist for emergency revocation of issued tokens (JWT ID `jti` claim):
```sql
CREATE TABLE jwt_revoked_tokens (
    jti TEXT PRIMARY KEY,
    revoked_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    reason TEXT
);

-- Check during validation:
SELECT 1 FROM jwt_revoked_tokens WHERE jti = :jti;
```

**Rate Limiting:** Implement rate limiting on the quarantine restore endpoint to prevent abuse:
- Per-tenant rate limits (e.g., 10 restorations per hour)
- Per-user rate limits (e.g., 1 restoration per minute)

### 21.8 API Endpoint Specification

**POST** `/api/v1/staging/{staging_id}/quarantine/restore`

**Headers:**
- `Authorization: Bearer <jwt-token>`

**Request Body:** (Optional)
```json
{
    "reason": "Requested restoration for business review"
}
```

**Response:**
```json
{
    "staging_id": "550e8400-e29b-41d4-a716-446655440000",
    "status": "RESTORED",
    "restored_at": "2024-01-15T10:30:00Z",
    "original_status": "QUARANTINED"
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired JWT
- `403 Forbidden`: Tenant mismatch, invalid action, or file not quarantined
- `404 Not Found`: staging_id does not exist
- `409 Conflict`: File already restored or deleted

### 21.9 Staging File Status Lifecycle for Quarantined Files

| State | Description | Allowed Transitions |
|-------|-------------|---------------------|
| `QUARANTINED` | File identified as infected, quarantined | `RESTORED`, `DELETED`, `EXPIRED` |
| `RESTORED` | File restored to normal processing | `DELETED` |
| `DELETED` | File permanently removed from system | Terminal |
| `EXPIRED` | Quarantine period elapsed, file auto-deleted | (auto-transition to DELETED) |
| `CLEANED` | File sanitized (if cleanup process exists) | `DELETED` |

After a configurable quarantine period (e.g., 90 days), files in `QUARANTINED` status may be auto-moved to `DELETED` state.

### 21.10 Integration with Scan Profile Configuration

The quarantine restoration process should integrate with tenant's scan profile configuration:

```yaml
# Example scan profile configuration
scan_profile:
  name: "enterprise_default"
  verdict_policy:
    infected_threshold: ["HIGH", "CRITICAL"]
    quarantine_enabled: true
    quarantine_duration_days: 90
    auto_delete_quarantined: false
```

The `quarantine_duration_days` parameter defines how long files remain in `QUARANTINED` status before auto-deletion.

---

## 22. Decision Status and Unresolved Questions

### 22.1 Approved Decisions

| Decision | Section | Status |
|----------|---------|--------|
| PostgreSQL 16 with RLS | 5.1 | APPROVED |
| ClamAV INSTREAM protocol | 4.1 | APPROVED |
| Windows USN Journal integration | 16 | APPROVED |
| Handle retention for TOCTOU | 6.1 | APPROVED |
| 100 MB V1 file size limit | 7.1 | APPROVED |
| 128-bit FILE_ID_INFO structure | 6.4 | APPROVED |
| Streaming-first architecture | 14.1 | APPROVED |
| Scanner limitations independent of Wryaith limits | 15 | APPROVED |
| Three-orthogonal-dimension verdict model | 9.1, 9.1.1, 9.1.2 | PROPOSAL |
| Verdict independence from severity | 1145-1154 | PROPOSAL |
| JWT-based quarantine authorization | 21.0 | PROPOSAL |
| Actor identity vs tenant identity claim separation for JWT | 21.3 | PROPOSAL |
| MALICIOUS verdict for incomplete scans | 9.1.2, 21.9 | PROPOSAL |
| Actor identity claim (`act`) vs tenant identity claim (`tenant_id`) | 21.3 | PROPOSAL |

### 22.2 Provisional & Proposal Decisions

| Item | Section | Status |
|------|---------|--------|
| Resource limits (MAX_WORKERS=4, quotas, scanner budgets) | 13 | PROVISIONAL |
| Duplicate handling (atomic INSERT...ON CONFLICT) | 11 | PROPOSAL |
| Cache-key strategy | 11.2 | PROPOSAL |
| Redis caching | 3, 10 | PROPOSAL |
| Windows monitoring adapters (GlobalMemoryStatusEx, GetSystemTimes, etc.) | 13.1 | PROPOSAL |
| NtCreateFile with RootDirectory parameter for safe path traversal | 6.3 | PROPOSAL |
| OBJ_DONT_REPARSE consideration | 6.3 | PROPOSAL |

### 22.3 Deferred

| Item | Section | Status |
|------|---------|--------|
| Wryaith Web application | 1.1 | DEFERRED |
| Cloud relay | 1.1 | DEFERRED |
| Load testing | 20.1 | DEFERRED |

### 22.4 Unverified Claims Requiring Verification

| Item | Section | Required Action |
|------|---------|-----------------|
| NtCreateFile RootDirectory approach for safe path traversal | 6.3 | Windows SDK verification |
| OBJ_DONT_REPARSE behavior | 6.3 | Windows SDK verification |
| Buildx digest extraction jq template | N/A | Verify `{{range .manifests}}` syntax |
| USN Journal identifier storage as BIGINT | 5.4 | Verify unsigned 64-bit handling in PostgreSQL |
| Redis queue depth rejection thresholds | 13.4 | Verify no hardcoded thresholds, use configurable limits |

---

## Appendix B: Detailed Corrections Summary

This section documents all corrections made to the PostgreSQL database schema documentation.

### B.1 Schema Corrections Summary

| Table | Change | Status |
|-------|--------|--------|
| `findings` | Added `tenant_id UUID NOT NULL` column with composite FK `(tenant_id, job_id)`; Replaced `is_false_positive BOOLEAN` with `disposition JSONB` for structured audit disposition; Added `staging_id UUID` FK reference to `staging_files(staging_id)` for file-level finding correlation | CORRECTED |
| `scanner_stage_results` | Added `tenant_id UUID NOT NULL` column with composite FK `(tenant_id, job_id)`; Added `staging_id UUID` FK reference to `staging_files(staging_id)` with `ON DELETE SET NULL` for stage-result persistence | CORRECTED |
| `upload_chunks` | Added `tenant_id UUID NOT NULL` column with composite FK `(tenant_id, session_id)` | CORRECTED |
| `upload_sessions` | Added `unique_tenant_session` UNIQUE constraint | CORRECTED |
| `staging_files` | Removed duplicate `valid_staging_lifetime` constraint; Changed PRIMARY KEY to composite (tenant_id, staging_id) for tenant isolation via FK; Added `unique_storage_path` UNIQUE constraint for path deduplication | CORRECTED |
| `scan_jobs` | Added three orthogonal dimension columns: `lifecycle_state`, `completeness`, `verdict`; Changed `status` CHECK to support new lifecycle states; Added `staging_id UUID` FK reference for verdict assignment | CORRECTED |
| `scan_results_cache` | Changed `outcome` to `verdict` with values `BENIGN`, `MALICIOUS`, `SUSPICIOUS`, `UNKNOWN` (no CLEAN/INFECTED) | CORRECTED |

### B.1.1 Staging ID Reference in scanner_stage_results and findings

**File Identity and Stage-Result Persistence Design Rationale:**

Both `scanner_stage_results` and `findings` tables include `staging_id UUID` references to establish direct linkage between security artifacts and their source files:

**`scanner_stage_results.staging_id`:**
- Links each scanner stage result to its source file in `staging_files`
- Nullable with `ON DELETE SET NULL` to ensure historical scan results persist even after the staging file is deleted or cleaned up
- Enables:
  - Correlating scan results with specific file versions during quarantine reviews
  - Auditing which files were scanned by which scanner engine at what stage
  - Post-restoration analysis of previously quarantined files

**`findings.staging_id`:**
- Optional link to source file for individual findings (NULLABLE for aggregated findings)
- Allows findings to be correlated with specific files when file_offset is meaningful
- Enables forensic analysis of which file segments triggered detection

**Stage-Result Persistence Rules:**
- Results in `COMPLETED` state persist indefinitely (no automatic cleanup)
- Results in `FAILED` state persist for 30 days, then move to `CLEANED` status  
- Results linked to `QUARANTINED` files retain `staging_id` to enable post-restoration audit
- File hash (`file_hash`) is stored in `staging_files` for integrity verification during quarantine restoration

**Query Pattern - Stage to File Correlation (with Tenant Isolation):**
```sql
SELECT sr.*, sf.storage_path, sf.file_hash, sf.original_filename
FROM scanner_stage_results sr
JOIN staging_files sf ON sr.tenant_id = sf.tenant_id AND sr.staging_id = sf.staging_id
WHERE sr.job_id = :job_id AND sr.tenant_id = :tenant_id;
```

**Query Pattern - Findings to File Correlation (with Tenant Isolation):**
```sql
SELECT f.*, sf.file_hash, sf.storage_path
FROM findings f
LEFT JOIN staging_files sf ON f.tenant_id = sf.tenant_id AND f.staging_id = sf.staging_id
WHERE f.job_id = :job_id AND f.tenant_id = :tenant_id;
```

**Critical:** The composite FK `(tenant_id, staging_id)` ensures tenant isolation at the database level. Without matching tenant_id in the join, access to other tenants' staging files is blocked by the FK constraint.

### B.2 Function Corrections

| Function | Change | Status |
|----------|--------|--------|
| `claim_worker_leases()` | Fixed INSERT to use explicit column list (omitting lease_id with DEFAULT); Added RETURNING clause | CORRECTED |
| `commit_job_results()` | **Fixed FOUND control flow:** Moved tenant isolation check before staging_id resolution; **Updated to use orthogonal dimensions:** `status`, `lifecycle_state`, `completeness`, `verdict`; Changed status transitions from CLEAN/INFECTED to `lifecycle_state='COMPLETED'` + `verdict`; Added BENIGN requires completeness check | CORRECTED |
| `recover_expired_leases()` | Fixed lock ordering (`FOR UPDATE OF j SKIP LOCKED`); Fixed retry semantics (`v_retry_count + 1` only if retry allowed) | CORRECTED |

### B.3 Retry Semantics Corrections

- **CORRECTED:** `retry_count = number of retries consumed` (starts at 0)
- **CORRECTED:** `max_retries = maximum retries allowed, excluding initial attempt`
- **CORRECTED:** `attempt_number = retry_count + 1`
- **CORRECTED:** Recovery function correctly handles retry exhaustion: when `retry_count >= LEAST(p_max_retries, job.max_retries)`, transition to FAILED; otherwise increment retry_count and go to RETRY_PENDING

### B.4 Connection Pooling Tenant Context Requirement

**Critical Security Fix:** Connection pooling requires transaction-scoped tenant context to prevent cross-tenant data access. Setting tenant context at connection-level causes queries on borrowed connections to access wrong tenant data.

**Required Transaction Pattern:**
```sql
-- MUST be executed at the START of every transaction that accesses tenant data
-- Use either SET LOCAL or set_config() with local=True:

-- Option 1: SET LOCAL (recommended for transaction-scoped changes)
SET LOCAL app.current_tenant = 'tenantuuid';

-- Option 2: set_config() function
SELECT set_config('app.current_tenant', 'tenantuuid', true); -- true = local to transaction

-- Option 3: Explicit transaction block
BEGIN;
    SET LOCAL app.current_tenant = 'tenantuuid';
    -- All queries in this transaction are tenant-isolated
    SELECT * FROM scan_jobs WHERE job_id = '...';
COMMIT;
```

**Why Transaction-Scoped:**
- Connection pools (pgBouncer, PgPool-II) reuse connections across tenants
- Connection-level `SET app.current_tenant` persists across multiple client transactions
- Transaction-scoped `SET LOCAL` or `set_config(..., true)` only applies to the current transaction
- This ensures clean tenant isolation even when connections are reused

**Connection Pool Configuration:**
- Configure pool to reset `app.current_tenant` between transactions
- Use `SET LOCAL` or `set_config(..., true)` in application code, not connection initialization
- Document that tenant context MUST be set before any tenant data access

### B.5 RLS Policies - WITH CHECK Clauses Required

**Critical Security Fix:** All tenant isolation policies must include both `USING` and `WITH CHECK` clauses to protect INSERT and UPDATE operations from tenant bypass.

**PostgreSQL 16 `FOR ALL` Syntax:**
- `FOR ALL` is valid PostgreSQL 16+ syntax covering SELECT, INSERT, UPDATE, DELETE in a single policy
- Use `FOR ALL` with both `USING` and `WITH CHECK` for complete tenant isolation in one statement
- Alternative: separate policies for each operation type (`FOR SELECT`, `FOR INSERT`, etc.)

```sql
-- For scan_jobs table (single policy using FOR ALL with USING and WITH CHECK)
-- FOR ALL covers SELECT, INSERT, UPDATE, DELETE in one policy
-- Note: NULLIF handles empty string edge case where some clients may send '' instead of NULL
CREATE POLICY tenant_isolation ON scan_jobs
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- For findings table
CREATE POLICY tenant_isolation ON findings
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- For scanner_stage_results table
CREATE POLICY tenant_isolation ON scanner_stage_results
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- For upload_sessions table
CREATE POLICY tenant_isolation ON upload_sessions
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- For upload_chunks table
CREATE POLICY tenant_isolation ON upload_chunks
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- For staging_files table
CREATE POLICY tenant_isolation ON staging_files
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- For worker_leases table
CREATE POLICY tenant_isolation ON worker_leases
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- For scan_results_cache table
CREATE POLICY tenant_isolation ON scan_results_cache
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
```

**Note:** Uses `current_setting('app.current_tenant', true)` with the second parameter `true` to return NULL (which fails the comparison) if the GUC is not set, rather than throwing an error. For production use, wrap in `NULLIF()` to safely handle empty string cases: `tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid`

**Alternative Separate Policies (if granular control needed):**
```sql
-- SELECT only
CREATE POLICY tenant_isolation_select ON scan_jobs
    FOR SELECT
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- INSERT validation
CREATE POLICY tenant_isolation_insert ON scan_jobs
    FOR INSERT
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- UPDATE validation
CREATE POLICY tenant_isolation_update ON scan_jobs
    FOR UPDATE
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- DELETE validation
CREATE POLICY tenant_isolation_delete ON scan_jobs
    FOR DELETE
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
```

**CRITICAL: PostgreSQL Permissive-Policy OR Behavior**

PostgreSQL RLS uses permissive policies with OR logic: if multiple policies exist on a table, a row is visible if ANY policy permits access. This has important security implications:

- A single `tenant_isolation` policy with `FOR ALL` and tenant check provides complete tenant isolation protection
- Adding additional policies requires careful audit: an attacker could exploit any permissive policy to access data across tenants
- The risk is that a separate permissive policy (e.g., `USING (true)` for a specific role) could allow unauthorized tenant data access
- **SECURITY PRINCIPLE:** A permissive policy with a more restrictive tenant-checking policy does NOT combine them — OR logic means ANY policy allowing access grants full row visibility

**PostgreSQL 16 `FOR ALL` Syntax:**
- `FOR ALL` in `CREATE POLICY` is valid PostgreSQL 16 syntax that covers SELECT, INSERT, UPDATE, DELETE in a single statement
- Separate verbs (`FOR SELECT`, `FOR INSERT`, etc.) are also valid but require multiple policies
- `FOR INSERT, UPDATE, DELETE` syntax (comma-separated verbs) is **INVALID** in PostgreSQL — each verb must be specified separately or use `FOR ALL`

**Policy Composition Best Practices:**

**FOR ALL with USING only:**
- If `FOR ALL` is specified WITHOUT `WITH CHECK`, PostgreSQL uses the `USING` expression as the `WITH CHECK` expression for new-row validation
- **For SELECT:** PostgreSQL checks `USING` for visibility
- **For UPDATE:** PostgreSQL checks `USING` for old row visibility, then uses `USING` as `WITH CHECK` to validate new row values
- **For INSERT:** PostgreSQL uses the `USING` expression (via fallback) as the `WITH CHECK` expression to validate the new row
- **For DELETE:** PostgreSQL uses `USING` for visibility check (no new-row validation needed)
- **IMPORTANT:** A standalone `FOR INSERT` policy CANNOT use `USING` — only `WITH CHECK` is evaluated for INSERT row validation. With `FOR ALL`, the USING expression provides fallback validation for INSERT when WITH CHECK is omitted.
- Explicit WITH CHECK is still recommended for clarity and to allow different expressions for visibility vs. validation

**FOR ALL with both USING and WITH CHECK (CORRECT and PREFERRED):**
- `USING` expression: Validates row visibility for SELECT, UPDATE (old row), DELETE
- `WITH CHECK` expression: Validates new row values for INSERT and UPDATE
- When WITH CHECK is omitted in FOR ALL or FOR UPDATE policies, PostgreSQL uses the USING expression as the WITH CHECK expression for new-row validation
- This is the PREFERRED pattern for tenant isolation

**Example of INCOMPLETE policy:** `CREATE POLICY p ON t FOR SELECT USING (tenant_id = current_setting(...))` — this policy only provides SELECT filtering; INSERT and UPDATE are NOT restricted.

**Example of PROBLEMATIC policy:** `CREATE POLICY p ON t FOR ALL USING (tenant_id = current_setting(...)) WITH CHECK (false)` — this policy REJECTS all applicable INSERT and UPDATE new-row checks through its WITH CHECK clause. However, if another applicable permissive policy exists for the same operation, OR logic means the operation may still succeed (security depends on complete policy coverage, not just this policy alone).

**Example of CRITICAL OVERSIGHT policy:** `CREATE POLICY permissive_override ON t FOR SELECT USING (true)` combined with a tenant isolation policy allows unauthorized access because OR logic means `USING (true)` grants full row visibility regardless of tenant. A single permissive policy undermines tenant isolation.

**Example of CORRECT policy:** `CREATE POLICY p ON t FOR ALL USING (tenant_id = current_setting(...)) WITH CHECK (tenant_id = current_setting(...))` — this policy provides complete tenant isolation. However, verify that:
- No additional permissive policies exist that could bypass this
- The executing role is NOT superuser or BYPASSRLS
- The role has the required table privileges (verified via `has_table_privilege(CURRENT_USER, ...)`)

**Policy Combination Analysis Required:**
- **Permissive policies** (e.g., `USING (tenant_id = ...)`) combine with **OR logic**: if multiple policies exist, ANY policy permitting access grants full row visibility
- **Restrictive policies** (e.g., `WITH CHECK (false)`) combine with **AND logic**: ALL applicable restrictive policies must allow the operation
- Policy applicability depends on the command (SELECT, INSERT, UPDATE, DELETE) and the executing role
- **CRITICAL:** A permissive `SELECT USING (tenant_id = ...)` policy does NOT grant INSERT visibility to other tenants - each operation type has independent policy evaluation
- **CRITICAL:** A permissive `SELECT USING (true)` policy combined with tenant isolation allows cross-tenant access - OR logic means the `USING (true)` grants full row visibility
- INSERT and SELECT are evaluated independently: an INSERT policy does not grant SELECT visibility to other tenants
- Table privileges and RLS policy checks are separate requirements - both must pass for authorization
- Superusers and roles with `BYPASSRLS` attribute bypass all RLS enforcement regardless of policies
- **VERIFY PRIVILEGE FIRST:** Use `has_table_privilege(CURRENT_USER, 'table', 'privilege')` to confirm effective privileges before attributing RLS failures to policy misconfiguration

### B.5.1 CREATE POLICY Inventory

This section catalogs all CREATE POLICY occurrences in this document with their classification and intended execution path.

**Authoritative Fresh Schema Policies (Lines 1301-1340):**
| Table | Line | Policy Name | Classification | Intended Execution |
|-------|------|-------------|----------------|-------------------|
| scan_jobs | 1302 | tenant_isolation | AUTHORITATIVE FRESH SCHEMA | Execute on fresh database |
| findings | 1307 | tenant_isolation | AUTHORITATIVE FRESH SCHEMA | Execute on fresh database |
| scanner_stage_results | 1312 | tenant_isolation | AUTHORITATIVE FRESH SCHEMA | Execute on fresh database |
| upload_sessions | 1317 | tenant_isolation | AUTHORITATIVE FRESH SCHEMA | Execute on fresh database |
| upload_chunks | 1322 | tenant_isolation | AUTHORITATIVE FRESH SCHEMA | Execute on fresh database |
| staging_files | 1327 | tenant_isolation | AUTHORITATIVE FRESH SCHEMA | Execute on fresh database |
| worker_leases | 1332 | tenant_isolation | AUTHORITATIVE FRESH SCHEMA | Execute on fresh database |
| scan_results_cache | 1337 | tenant_isolation | AUTHORITATIVE FRESH SCHEMA | Execute on fresh database |

**Versioned Migration Path (Lines 1231-1600+):**
| Section | Tables Affected | Path Type |
|---------|-----------------|-----------|
| A.1 scan_jobs | scan_jobs | Migration SQL |
| A.2 findings | findings | Migration SQL |
| A.3 scanner_stage_results | scanner_stage_results | Migration SQL |
| A.4 upload_chunks | upload_chunks | Migration SQL |
| A.5 upload_sessions | upload_sessions | Migration SQL |
| A.6 staging_files | staging_files, scan_results_cache | Migration SQL |
| A.7 worker_leases | worker_leases | Migration SQL |

**Migration SQL CREATE POLICY Statements:**
| Line | Table | Classification | Intended Execution |
|------|-------|----------------|-------------------|
| 1433 | findings | VERSIONED MIGRATION | Execute as part of A.2 migration |
| 1483 | scanner_stage_results | VERSIONED MIGRATION | Execute as part of A.3 migration |
| 1533 | upload_chunks | VERSIONED MIGRATION | Execute as part of A.4 migration |
| 1570 | scan_results_cache | VERSIONED MIGRATION | Execute as part of A.6 migration |
| 1593 | scan_jobs | VERSIONED MIGRATION | Execute as part of A.1 migration |
| 1598 | staging_files | VERSIONED MIGRATION | Execute as part of A.6 migration |
| 1603 | worker_leases | VERSIONED MIGRATION | Execute as part of A.7 migration |

**Documentation-Only Alternative Policies (Lines 2682-2700):**
| Line | Table | Policy Name | Classification | Intended Execution |
|------|-------|-------------|----------------|-------------------|
| 2682 | scan_jobs | tenant_isolation_select | DOCUMENTATION EXAMPLE | **DO NOT EXECUTE** - shown as alternative pattern only |
| 2687 | scan_jobs | tenant_isolation_insert | DOCUMENTATION EXAMPLE | **DO NOT EXECUTE** - shown as alternative pattern only |
| 2692 | scan_jobs | tenant_isolation_update | DOCUMENTATION EXAMPLE | **DO NOT EXECUTE** - shown as alternative pattern only |
| 2698 | scan_jobs | tenant_isolation_delete | DOCUMENTATION EXAMPLE | **DO NOT EXECUTE** - shown as alternative pattern only |

**Illustrative Example Policies (Lines 166-180):**
| Line | Table | Policy Name | Classification | Intended Execution |
|------|-------|-------------|----------------|-------------------|
| 166 | file_analyses | tenant_isolation_select | ILLUSTRATIVE EXAMPLE | **DO NOT EXECUTE** - demonstration only |
| 171 | file_analyses | tenant_isolation_insert | ILLUSTRATIVE EXAMPLE | **DO NOT EXECUTE** - demonstration only |
| 175 | file_analyses | tenant_isolation_update | ILLUSTRATIVE EXAMPLE | **DO NOT EXECUTE** - demonstration only |
| 180 | file_analyses | tenant_isolation_delete | ILLUSTRATIVE EXAMPLE | **DO NOT EXECUTE** - demonstration only |

**PostgreSQL 16 FOR ALL Policies (Lines 2659-2675):**
| Line | Table | Classification | Intended Execution |
|------|-------|---------------|-------------------|
| 2659 | scan_jobs | ALTERNATIVE FRESH SCHEMA | Execute only if not using authoritative path above |
| 2663 | findings | ALTERNATIVE FRESH SCHEMA | Execute only if not using authoritative path above |
| 2667 | scanner_stage_results | ALTERNATIVE FRESH SCHEMA | Execute only if not using authoritative path above |
| 2671 | upload_sessions | ALTERNATIVE FRESH SCHEMA | Execute only if not using authoritative path above |
| 2675 | upload_chunks | ALTERNATIVE FRESH SCHEMA | Execute only if not using authoritative path above |
| 2679 | staging_files | ALTERNATIVE FRESH SCHEMA | Execute only if not using authoritative path above |
| 2683 | worker_leases | ALTERNATIVE FRESH SCHEMA | Execute only if not using authoritative path above |
| 2687 | scan_results_cache | ALTERNATIVE FRESH SCHEMA | Execute only if not using authoritative path above |

**Authoritative Fresh Schema Path:**
- Lines 1301-1340 provide the complete policy set for all 8 tenant-isolated tables
- These are the primary recommended policies for new databases

**Versioned Migration Path:**
- Lines 1231-1600+ contain migration SQL with ALTER TABLE and CREATE POLICY statements
- Each section (A.1 through A.7) handles one table's migration
- These are the recommended path for existing databases

**Important: PostgreSQL does not allow duplicate policy names on the same table. Each policy name must be unique per table.**

### B.6 FORCE ROW LEVEL SECURITY Requirements

**Important Clarification:** `FORCE ROW LEVEL SECURITY` does NOT prevent superuser bypass. PostgreSQL's RLS implementation has immutable bypass mechanisms:
- Superusers can always bypass RLS regardless of `FORCE RLS` setting
- Roles with `BYPASSRLS` attribute can always bypass RLS

**What `FORCE ROW LEVEL SECURITY` DOES:**
- Forces RLS enforcement on table owners
- Prevents table owner from bypassing policies via normal queries
- Requires explicit session-level RLS handling for bypass within non-superuser sessions

**What `FORCE ROW LEVEL SECURITY` does NOT do:**
- Superusers retain full bypass capability
- BYPASSRLS roles retain full bypass capability

**Recommended Application Role Model:**
```sql
-- Step 1: Create a group role for application permissions (NOLOGIN - not directly connectable)
CREATE ROLE wryaith_app NOLOGIN;

-- Step 2: Grant application privileges to the group role
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO wryaith_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO wryaith_app;

-- Step 3: Create a login role for application connections
CREATE ROLE wryaith_app_user LOGIN PASSWORD 'secure_password_here';

-- Step 4: Member-of relationship: login role inherits from group role
GRANT wryaith_app TO wryaith_app_user;

-- Step 5: Create dedicated maintenance role (NOT a member of wryaith_app)
-- Note: BYPASSRLS is a ROLE ATTRIBUTE, not a privilege. Role attributes are NOT inherited via membership.
-- Must use ALTER ROLE or CREATE ROLE ... WITH BYPASSRLS to set the attribute.
CREATE ROLE wryaith_maint NOLOGIN WITH BYPASSRLS;  -- Allow RLS bypass for maintenance
GRANT CONNECT ON DATABASE wryaith TO wryaith_maint;

-- Step 6: Create login role for maintenance operations
-- Option A: Grant BYPASSRLS directly to the login role (simpler but single role handles both)
-- CREATE ROLE wryaith_maint_user LOGIN PASSWORD 'secret-maintenance-password' WITH BYPASSRLS;

-- Option B: Use role-switch pattern with NOLOGIN role containing BYPASSRLS (recommended)
CREATE ROLE wryaith_maint_user LOGIN PASSWORD 'secret-maintenance-password';

-- Step 7: Grant membership to maintenance group role
GRANT wryaith_maint TO wryaith_maint_user;

-- Step 8: Grant CONNECT privilege to login role
GRANT CONNECT ON DATABASE wryaith TO wryaith_maint_user;
```

**Runtime Application Connection:**
- Application connects as `wryaith_app_user` (login role)
- Inherits `SELECT, INSERT, UPDATE, DELETE` from `wryaith_app` group role
- Does NOT have BYPASSRLS attribute
- IS NOT a superuser
- IS NOT a table owner
- Application must set `app.current_tenant` GUC per transaction before querying tenant data

**Maintenance Access Pattern:**
- Connect as `wryaith_maint_user` (login role) with CONNECT privilege
- Use `SET ROLE wryaith_maint;` to activate BYPASSRLS for the session
- Without `SET ROLE`, the login role has NO special RLS bypass privileges
- Can bypass RLS for authorized operations (data recovery, tenant isolation testing)
- Must be tightly controlled and authenticated separately from application access
- **CRITICAL:** Role membership alone does NOT grant BYPASSRLS - explicit `SET ROLE` required

**Application Requirement:** Runtime application connections must NOT be:
- Superusers (can always bypass RLS)
- Table owners (can bypass RLS when FORCE is not enabled)
- Roles with BYPASSRLS attribute (can always bypass RLS)

Only minimal-privilege application roles should access tenant data.

### B.7 RLS Implementation SQL

**Execute in order to enable tenant isolation on a PostgreSQL 16 database:**

```sql
-- 1. Enable extensions (if not already done)
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE SEQUENCE IF NOT EXISTS lease_version_seq START 1;

-- 2. Enable RLS on all tenant-related tables
ALTER TABLE scan_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE findings ENABLE ROW LEVEL SECURITY;
ALTER TABLE scanner_stage_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE upload_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE upload_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE staging_files ENABLE ROW LEVEL SECURITY;
ALTER TABLE worker_leases ENABLE ROW LEVEL SECURITY;
ALTER TABLE scan_results_cache ENABLE ROW LEVEL SECURITY;

-- 3. Apply FORCE ROW LEVEL SECURITY (forces RLS on table owners)
ALTER TABLE scan_jobs FORCE ROW LEVEL SECURITY;
ALTER TABLE findings FORCE ROW LEVEL SECURITY;
ALTER TABLE scanner_stage_results FORCE ROW LEVEL SECURITY;
ALTER TABLE upload_sessions FORCE ROW LEVEL SECURITY;
ALTER TABLE upload_chunks FORCE ROW LEVEL SECURITY;
ALTER TABLE staging_files FORCE ROW LEVEL SECURITY;
ALTER TABLE worker_leases FORCE ROW LEVEL SECURITY;
ALTER TABLE scan_results_cache FORCE ROW LEVEL SECURITY;

-- 4. Add RLS policies with FOR ALL and WITH CHECK clauses
-- Using FOR ALL with WITH CHECK provides complete tenant isolation protection
-- Note: NULLIF handles empty string edge case where some clients may send '' instead of NULL
CREATE POLICY tenant_isolation ON scan_jobs
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
CREATE POLICY tenant_isolation ON findings
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
CREATE POLICY tenant_isolation ON scanner_stage_results
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
CREATE POLICY tenant_isolation ON upload_sessions
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
CREATE POLICY tenant_isolation ON upload_chunks
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
CREATE POLICY tenant_isolation ON staging_files
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
CREATE POLICY tenant_isolation ON worker_leases
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);
CREATE POLICY tenant_isolation ON scan_results_cache
    FOR ALL
    USING (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant', true), '')::uuid);

-- 5. Add transaction-scoped tenant context pattern for connection pools
-- Execute in application transactions before any tenant data access:
-- SET LOCAL app.current_tenant = 'tenantuuid';

-- 6. Validate RLS policies with multiple tenant contexts
-- (Test in application context with SET LOCAL app.current_tenant = '...')
```

**Note:** Uses `current_setting('app.current_tenant', true)` with the second parameter `true` to return NULL (which fails the comparison) if the GUC is not set, rather than throwing an error. The policy expressions use `NULLIF()` to safely handle empty string cases where clients may send '' instead of NULL.

### B.8 Unresolved Risks

| Risk | Description | Mitigation |
|------|-------------|------------|
| GiST EXCLUDE constraint performance | `no_overlapping_ranges` uses int8range() GiST index which may have write performance impact under high throughput | Benchmark chunk upload rates; consider partitioning if needed |
| SEQUENCE gaps | `lease_version_seq` allows gaps (normal PostgreSQL behavior) | Document that gaps are acceptable for fencing tokens |
| RETRY_PENDING job re-queuing | Jobs transition through RETRY_PENDING which must be drained by workers | Ensure recovery process handles stale RETRY_PENDING jobs |
| Tenant isolation through RLS | RLS policies rely on `app.current_tenant` GUC being set correctly | Add middleware validation; use transaction-scoped SET LOCAL |
| FORCE ROW LEVEL SECURITY - superuser bypass | Superusers bypass RLS regardless of FORCE RLS setting | Dedicated roles without superuser/BYPASSRLS required |
| BYPASSRLS role access | Roles with BYPASSRLS attribute can bypass RLS policies | Application roles must NOT have BYPASSRLS attribute |

### B.9 Migration Path Recommendations

**Database Migration Sequence:**
1. Add nullable `tenant_id` column(s) to tenant-isolated tables
2. Backfill tenant IDs using verified relationships from existing data
3. Check for NULLs, orphaned records, and tenant mismatches; resolve before proceeding
4. Add/validate unique constraints and composite foreign keys `(tenant_id, job_id)` or `(tenant_id, session_id)`
5. Apply NOT NULL constraints on `tenant_id` columns where required
6. Create `no_overlapping_ranges` EXCLUDE constraint on overlapping_ranges
7. Enable ROW LEVEL SECURITY and create tenant-isolation policies
8. Test using the intended application role (non-superuser, no BYPASSRLS)

**Important:** This is a GENERAL migration sequence. Adapt to actual legacy schema structure. Do not create duplicate constraints, indexes, or policies.

**Application Deployment:**
- Deploy application code updates that set tenant context BEFORE any tenant data access
- Application must use `SET LOCAL app.current_tenant = '...'` at transaction start
- Verify application can handle tenant context not set (returns NULL, RLS blocks all rows)

**Testing Checklist:**
- [ ] Execute B.7 RLS Implementation SQL on isolated test database
- [ ] Run A.8 tenant isolation tests with multiple tenants
- [ ] Verify application connection pool properly sets tenant context
- [ ] Verify BYPASSRLS roles require explicit `SET ROLE` to activate

### B.10 Validation Requirements

**File State Definitions (Orthogonal Dimensions):**
- See Section 9.1 for complete state definitions
- See Section 9.1.1 for completeness states
- See Section 9.1.2 for verdict values
- See Section 9.2 for operational state transition diagram

**Orthogonal Dimension Model:**
- **Lifecycle State**: SUBMITTED → UPLOADING → ACCEPTED → QUEUED → IN_PROGRESS → COMPLETED/FAILED/CANCELLED
- **Completeness**: UNKNOWN → (COMPLETE or PARTIAL or NOT_APPLICABLE)
- **Verdict**: UNKNOWN → BENIGN/MALICIOUS/SUSPICIOUS

**BENIGN Verification Requirements:**
- `lifecycle_state = 'COMPLETED'`
- `completeness = 'COMPLETE'`
- `verdict = 'BENIGN'`
- File integrity verification: `file_hash` matches streaming SHA-256 computed from staged content

**MALICIOUS Verdict (can be incomplete):**
- `verdict = 'MALICIOUS'` can be set regardless of `completeness`
- Completeness is recorded independently for audit visibility
- HIGH/CRITICAL severity findings may trigger MALICIOUS verdict based on configurable policy

**Terminal Outcomes:**
- `lifecycle_state = 'COMPLETED'` AND `verdict = 'BENIGN'` AND `completeness = 'COMPLETE'` → File is clean
- `verdict = 'MALICIOUS'` → File quarantined (even if incomplete)
- `verdict = 'SUSPICIOUS'` → Requires manual review before action
- `lifecycle_state = 'FAILED'` → Scan infrastructure failure after retry exhaustion
- `lifecycle_state = 'CANCELLED'` → User/system cancelled

---

**Document Status: PROPOSAL — DOCUMENTATION-ONLY — NOT VALIDATED**

This document represents architectural proposals and corrections that have not been validated for implementation. All proposed changes, including:
- Three orthogonal dimension verdict model (lifecycle_state, completeness, verdict)
- JWT quarantine authorization with actor/tenant claim separation
- Tenant isolation improvements via composite FKs

Are documented as **PROPOSAL** status in Section 22. These designs require implementation, testing, and security review before production use.

---

*This architecture document reflects design proposals as of November 2026. Implementation should proceed through proper software development lifecycle with security review, tenant isolation verification, and operational testing.*