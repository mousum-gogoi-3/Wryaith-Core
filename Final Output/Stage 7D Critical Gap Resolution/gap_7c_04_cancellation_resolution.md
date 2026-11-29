# Wryaith — `GAP-7C-04` Resolution: Transactional Upload & Scan Cancellation

**Date:** 29 November 2026  
**Status:** **`PROPOSED`** (`NOT IMPLEMENTED`, `NOT EXECUTED`)

---

## State-by-State `cancel_scan_job(p_job_id, p_tenant_id, p_reason)` Behavior

Lock order: `scan_jobs` (`FOR UPDATE`) → `upload_sessions` (if `SUBMITTED`/`UPLOADING`) or `scan_attempts` → `worker_leases` (if `IN_PROGRESS`/`RETRY_PENDING`).

| Current `scan_jobs.lifecycle_state` | Action on `scan_jobs` | Action on `upload_sessions` | Action on `scan_attempts` & `worker_leases` | Resulting `completeness` & `verdict` |
|---|---|---|---|---|
| **`SUBMITTED` / `UPLOADING`** | Set `lifecycle_state = 'CANCELLED'`, `completed_at = v_current_time` | Lock & set `status = 'CANCELLED'`, `completed_at = v_current_time` (blocks late chunk writes) | None (no attempt/lease yet) | `NOT_APPLICABLE` / `UNKNOWN` |
| **`ACCEPTED` / `QUEUED`** | Set `lifecycle_state = 'CANCELLED'`, `completed_at = v_current_time` | Already `COMPLETED` (no-op) | None | `NOT_APPLICABLE` / `UNKNOWN` |
| **`IN_PROGRESS` / `RETRY_PENDING`** | Set `lifecycle_state = 'CANCELLED'`, `completed_at = v_current_time` | Already `COMPLETED` | Set active `scan_attempts.status = 'CANCELLED'`, `ended_at = v_current_time`; set active `worker_leases.lease_status = 'RECLAIMED'` | `PARTIAL` / **`MALICIOUS`** if confirmed findings exist in `findings`, else `UNKNOWN` |
| **`COMPLETED` / `FAILED` / `CANCELLED`** | No change (`409 Conflict` or idempotent no-op if already `CANCELLED`) | No change | No change | Unchanged (`completed_at` never overwritten) |

**Stale Upload Workers & Staging Cleanup:** Upload chunk handlers must verify `upload_sessions.status = 'ACTIVE'` inside a transaction; `MALICIOUS` staging files are quarantined (never deleted on cancel), and non-malicious staging files are queued for TTL/post-lease-revocation cleanup.

