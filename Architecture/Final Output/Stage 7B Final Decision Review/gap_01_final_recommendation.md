# Wryaith — Stage 7B Final Recommendation: `DEC-GAP01`

- **Decision ID:** `DEC-GAP01`
- **Current Status:** `PROPOSED` (`NOT IMPLEMENTED`, `NOT EXECUTED`)
- **Original Problem:** Multi-engine scanning (ClamAV, YARA, XGBoost) requires atomic persistence of stage results, findings, completeness, verdict, and lease release without prematurely failing multi-stage jobs.
- **Verified Technical Facts:**
  - In `Previous architecture files.md` (lines 1099–1489), `commit_job_results()` accepts a single `p_scanner_engine`, immediately checks `v_completed_stages < v_required_stages` (line 1439), transitions `scan_jobs` to `'FAILED'`/`'PARTIAL'`, and releases `worker_leases` (`'RELEASED'`, line 1469).
  - When `v_required_stages > 1`, Stage 1 prematurely terminates the job and releases the lease, causing Stage 2 to fail `lifecycle_state = 'IN_PROGRESS'` (`invalid_state`).
- **Available Options:**
  - **Option 1:** Single batched multi-stage `commit_job_results()` accepting an array of all Structure A envelopes for the attempt and releasing the lease once at the end.
  - **Option 2:** Separate `record_stage_result()` (persists one stage + its findings while keeping `IN_PROGRESS` and `ACTIVE` lease) and `finalize_job_attempt()` (evaluates completeness/verdict, sets `completed_at`, and releases lease with `ROW_COUNT = 1`).
- **Advantages and Disadvantages:**
  - *Option 1:* (+) Simpler 1-function transaction; (-) Stage 1 `MALICIOUS` findings sit in worker memory and are lost if worker crashes during Stage 2.
  - *Option 2:* (+) Immediately persists Stage 1 `MALICIOUS` evidence before Stage 2 runs; (+) natural fit for sequential/streaming 100 MiB scans; (-) 2 SQL functions instead of 1.
- **Security Implications:** Option 2 prevents loss of confirmed `MALICIOUS` findings on mid-pipeline worker crashes. Both options enforce `lease_id` + `lease_version` + `worker_id` fencing and `ROW_COUNT = 1` lease release.
- **Operational Implications:** Both enforce idempotency via `UNIQUE (attempt_id, scanner_engine, stage_order)` so duplicate stage submissions cannot inflate `v_completed_stages`.
- **Dependencies:** Depends on `DEC-2A` (`attempt_id`) and `DEC-2B` (`stage_policy`).
- **Recommended Decision:** **Option 2 (`record_stage_result()` + `finalize_job_attempt()`)**.
- **Exact Proposed Architectural Behavior:**
  1. Worker claims job (`claim_worker_leases()`) → `scan_jobs.lifecycle_state = 'IN_PROGRESS'`, `scan_attempts` row created, `worker_leases` `ACTIVE`.
  2. After each engine finishes, worker calls `record_stage_result(...)`: validates `IN_PROGRESS`, `p_tenant_id`, `ACTIVE` lease + `lease_version` + `worker_id` + `lease_expiry`, validates Structure A/B + `emitted_at` TZ + engine allowlist, inserts stage row + findings tagged with `attempt_id` (`ON CONFLICT` idempotent), **does not** release lease or finalize `scan_jobs`.
  3. After all stages finish (or fail), worker calls `finalize_job_attempt(...)`: locks `scan_jobs` → `worker_leases`, evaluates `MALICIOUS` across **all** attempts for `job_id`, evaluates `completeness` over **current** `attempt_id` against `stage_policy` + `input_hash` integrity (`DEC-2D`), updates `scan_jobs` (`COMPLETED`/`FAILED`, `completed_at`), and releases lease (`ROW_COUNT = 1`).
- **Remaining Uncertainties:** None in design; `PG-01` runtime test is `NOT EXECUTED`.
- **Explicit User Approval Required:** **YES** (approve Option 2 or Option 1).

