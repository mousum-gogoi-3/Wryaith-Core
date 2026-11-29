with open('docs/architecture.md', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. POSTGRESQL IDEMPOTENCY & DATABASE ARCHITECTURE
# Replace Section 10.1 SQL (the CREATE TABLE block)
old_sql_start = content.find('CREATE TABLE batches (')
old_sql_end_marker = content.find('```', old_sql_start)
new_core_tables = """CREATE TABLE batches (
    batch_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    name TEXT,
    total_files INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE scan_jobs (
    job_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_id UUID REFERENCES batches(batch_id),
    file_path TEXT NOT NULL,  -- server-generated staging path
    file_hash TEXT NOT NULL,
    file_size BIGINT NOT NULL,
    tenant_id UUID NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('SUBMITTED','UPLOADING','ACCEPTED','QUEUED',
        'RUNNING','RETRY_PENDING','CLEAN','INFECTED','SCAN_ERROR','INCOMPLETE',
        'REJECTED_SIZE_LIMIT','REJECTED_FORMAT','CANCELLED')),
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    submitted_at TIMESTAMP WITH TIME ZONE,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Separate results cache for atomic reuse
CREATE TABLE scan_results_cache (
    file_hash TEXT NOT NULL,
    tenant_id UUID NOT NULL,
    scanner_version TEXT NOT NULL,
    signature_version TEXT NOT NULL,
    config_version TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('CLEAN', 'INFECTED')),
    findings_summary JSONB,
    cached_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    PRIMARY KEY (file_hash, tenant_id, scanner_version, signature_version, config_version)
);

-- Required indexes for job scheduling
CREATE INDEX idx_scan_jobs_status ON scan_jobs(status);
CREATE INDEX idx_scan_jobs_batch ON scan_jobs(batch_id);
CREATE INDEX idx_scan_jobs_tenant ON scan_jobs(tenant_id);"""

content = content[:old_sql_start] + new_core_tables + content[old_sql_end_marker:]

# Update Section 11.1 INSERT syntax
old_111_sql_start = content.find('INSERT INTO scan_jobs (job_id, tenant_id, file_hash, ...)')
old_111_sql_end = content.find('```', old_111_sql_start - 20)
new_111_sql = """INSERT INTO scan_jobs (job_id, tenant_id, file_hash, ...)
VALUES (%s, %s, %s, ...)
ON CONFLICT (job_id) DO NOTHING;
```"""
content = content[:old_111_sql_start] + new_111_sql + content[old_111_sql_end:]

# 2. WINDOWS FILE-SHARING SECURITY - Update Section 6.1 note
old_61_note_marker = content.find('**Note:** `FILE_FLAG_BACKUP_SEMANTICS` allows')
old_61_end = content.find('---', old_61_note_marker)
new_61_note_sections = """**Note:** `FILE_FLAG_BACKUP_SEMANTICS` allows opening directories and enables backup/restore privileges; it does not provide reparse-point security.

**Actual Guarantees:**
- Retaining an open handle does **not** guarantee immutable content if `FILE_SHARE_WRITE` is granted.
- The combination `FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE` allows almost any concurrent modification or deletion.
- A stable content snapshot requires VSS (Volume Shadow Copy) or a restrictive share mode that excludes `FILE_SHARE_WRITE` and `FILE_SHARE_DELETE` (which may fail if other processes already have the file open).
- Object identity (FILE_ID) is stable for the duration of a handle, but the content it points to can change if sharing allows it.

**Share Mode Considerations:**
- For security-sensitive scanning, prefer `FILE_SHARE_READ` only when exclusive access is certain, or use VSS.
- Existing handles and their sharing modes determine whether a new open with specific share flags will succeed.
- Handle retention prevents certain file-replacement operations, but not in-place modification when write sharing is permitted."""

content = content[:old_61_note_marker] + new_61_note_sections + content[old_61_end:]

# 3. STATE MACHINE - Replace Section 9.2 with clean version
old_92_start = content.find('### 9.2 State Transitions')
section_10_start = content.find('## 10. Persistent Job Registration')
new_92 = """### 9.2 State Transitions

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
                    │    QUEUED   │◀───────┐
                    └──────┬──────┘         │
                           │ worker starts  │ retry
                    ┌──────▼──────┐         │ (max_retries not hit)
                    │   RUNNING   │─────────┤
                    └─┬─────┬─────┘         │
               success │     │ transient error│
                    ┌─┴─────┴────┐           │
                    │   CLEAN   │ │   ┌───▼───────────┐
                    │  or INFECTED │   │ RETRY_PENDING │
                    └──────┬──────┘   └────────┬──────┘
                           │                   │ retries exhausted
                    ┌──────▼──────┐           │
                    │ TERMINAL    │ ──────────┘
                    │ OUTCOME     │
                    └─────────────┘
```

**Additional Terminal Paths:**
- **REJECTED_SIZE_LIMIT / REJECTED_FORMAT:** Occur during `UPLOADING` or `ACCEPTED` after validation.
- **CANCELLED:** Can be triggered from `QUEUED`, `RUNNING`, or `RETRY_PENDING`.
- **INCOMPLETE:** Terminal state for scans interrupted (system shutdown, timeout) or partial results that cannot be verified.
- **SCAN_ERROR:** Infrastructure failures (scanner crash) persisting after all retries.

**Design Rules:**
- `CLEAN` reachable only after all scanners pass and integrity verified.
- `INFECTED` is a terminal finding; never mapped to generic errors.
- `SCAN_ERROR` is terminal only after retry exhaustion or unrecoverable failure.
- Retry flow: `RUNNING` error → `RETRY_PENDING` → `RUNNING` (on retry) → Terminal on success or exhaustion.

"""

content = content[:old_92_start] + new_92 + '\n---\n\n' + content[section_10_start:]

# Remove Appendix A/B redundancy
old_appendix_start = content.find('## Appendix A: File States Diagram')
if old_appendix_start != -1:
    end_appendix = content.find('---', old_appendix_start + 100)
    content = content[:old_appendix_start] + "## Appendix A: Reference Materials\n\n" + content[end_appendix:]

# 4. CLAMAV RESPONSE HANDLING - Enhanced clarification
old_clam_res = content.find('**Response Handling:**')
old_clam_res_end = content.find('**Status:** APPROVED', old_clam_res)
new_clam_res = """**Response Handling:**
- Responses must be parsed according to ClamAV protocol format; TCP recv boundaries do NOT represent protocol message boundaries.
- Define an overall response deadline using a monotonic clock (e.g., `deadline = time.monotonic() + RESPONSE_TIMEOUT`).
- Enforce a strict maximum response size to prevent memory exhaustion.
- If a response is oversized, malformed, or the deadline is exceeded: immediately close the connection and discard the data.
- Do NOT perform an unbounded response drain on a suspect connection.
- Use `select`/`poll` with timeout before each `recv` to enforce the deadline.
- Never concatenate unbounded buffer data without length checks."""

content = content[:old_clam_res] + new_clam_res + '\n\n' + content[old_clam_res_end:]

# 5. DATABASE ARCHITECTURE - Add relationship notes
old_db_notes = content.find('**Additional Required Tables')
new_db_notes = """**Logical Relationships & Design Requirements:**
- **Batches & Scan Jobs:** 1:N relationship for grouping submissions per tenant.
- **Jobs & Findings:** 1:N relationship; one job may produce multiple findings.
- **Upload Sessions & Chunks:** 1:N relationship supporting resumable uploads.
- **Chunk Idempotency:** (hash + position) ensures chunk deduplication without race conditions.
- **File Integrity:** SHA-256 computed incrementally, verified before `ACCEPTED` transition.
- **Tenant Isolation:** All tables (including findings, staging metadata) require `tenant_id` for RLS and FK safety.
- **Job Claiming:** Atomic UPDATE with RETURNING or `FOR UPDATE SKIP LOCKED` is required for distributed worker lease.
- **Lease Recovery:** Background process must detect expired `worker_leases` and transition jobs appropriately.
- **Staging Files:** Filesystem paths are server-generated and tracked in `staging_files` with cleanup state.

**Note:** Listing these tables defines architectural requirements; the complete physical schema requires separate security and performance review.

"""

content = content[:old_db_notes] + new_db_notes

# 6. RESOURCE MANAGEMENT - Ensure all limits are PROVISIONAL
content = content.replace('MAX_WORKERS = 4  # Provisional example', 'MAX_WORKERS = 4  # PROVISIONAL - calibrate via benchmarks')
content = content.replace('100 MB is a V1 operational policy', '100 MB is a V1 operational policy (PROVISIONAL)')
content = content.replace('StreamMaxLength configuration', 'StreamMaxLength configuration (PROVISIONAL - tune per environment)')

# 7. CONSISTENCY CHECK - Scrub problematic phrases
content = content.replace('Assembly Buffer', 'Disk-Backed Staging (No RAM Buffer)')
content = content.replace('10,000 files is an **optional load-testing scenario**', '10,000 files is a PROVISIONAL stress-test scenario')
content = content.replace('Memory usage is O(chunk_size), not O(file_size)', 'Memory usage is bounded by buffer size, concurrency, and system overhead')
content = content.replace('Memory usage depends on stream buffering implementation', 'Memory usage is bounded by configured buffer limits (PROVISIONAL)')

with open('docs/architecture.md', 'w', encoding='utf-8') as f:
    f.write(content)

print('Successfully audited and corrected architecture.md!')