# Wryaith — Critical Architecture Gaps Identified in Stage 7C

**Date:** 29 November 2026  
**Status:** **PROPOSED** additions to close before/during implementation (no `architecture.md` edits made).

| Gap ID | Affected Decision | Gap Description | Impact if Unaddressed | Recommended Fix (`PROPOSED`) |
|---|---|---|---|---|
| **GAP-7C-01** | `DEC-2B` / `DEC-XGB` | Stage 7B does not distinguish **`OPTIONAL` (invoked on every V1 scan, degrades gracefully)** from **`DISABLED` (skipped)**. | Implementer could skip XGBoost inference in V1 under Profile B, contradicting Stage 7A V1 integration approval. | Explicitly define `OPTIONAL` = *"enabled and invoked by default in V1; failure/timeout does not block `COMPLETE`/`BENIGN`"*. |
| **GAP-7C-02** | `DEC-GAP01` / `DEC-2A` | `recover_expired_leases()` transitions `scan_jobs` to `RETRY_PENDING`, but Stage 7B omitted closing the abandoned `scan_attempts` row. | Unfinalized `scan_attempts` rows remain `IN_PROGRESS` forever after worker crashes. | `recover_expired_leases()` must set abandoned `scan_attempts.status = 'ABANDONED'`, `ended_at = v_current_time`. |
| **GAP-7C-03** | `DEC-GAP01` / `DEC-2A` | `record_stage_result()` & `finalize_job_attempt()` need explicit `p_attempt_id = worker_leases.attempt_id` check, `scan_jobs` → `scan_attempts` → `worker_leases` lock order, and fresh `evidence_id` per attempt. | Potential deadlock or `23505` PK collision on `findings.finding_id` during retries. | Enforce `p_attempt_id = worker_leases.attempt_id`, 3-table lock order, and per-attempt `evidence_id` UUID generation. |
| **GAP-7C-04** | `DEC-2C` | `cancel_scan_job()` during `SUBMITTED`/`UPLOADING` has no `worker_leases` row yet; Stage 7B did not specify locking/cancelling `upload_sessions`. | Cancelled uploads could continue accepting chunks into `upload_chunks`. | In `cancel_scan_job()`, lock `scan_jobs` → `upload_sessions` (if `SUBMITTED`/`UPLOADING`) and set `upload_sessions.status = 'CANCELLED'`. |
| **GAP-7C-05** | `DEC-2D` | `pyYARA` scanning of 100 MiB staged files: `match(filepath=...)` reopens path (TOCTOU if not read-only/FD-locked), while `match(data=...)` buffers 100 MiB in RAM per worker. | Either RAM spikes (`MAX_WORKERS * 100 MiB`) or path-reopen gap. | Use `pyYARA` `match(data=...)` bounded by worker memory budget, or OS file-descriptor/read-only handle verification (`NEEDS IMPLEMENTATION DETAIL`). |
| **GAP-7C-06** | `DEC-WIN` | Open `ReadDirectoryChangesW` directory handle blocks Windows users from renaming/deleting a watched root folder. | Poor UX or locked-folder errors when user removes/moves a watched folder. | Handle directory-removal/ACL-revocation errors cleanly and provide an explicit "Stop watching / Remove folder" IPC command that calls `CancelIoEx` + `CloseHandle`. |

